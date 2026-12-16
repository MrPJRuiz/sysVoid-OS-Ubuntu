// Self-contained D3D12 draw, copy, readback and DXGI presentation test.
#define COBJMACROS
#define WIDL_C_INLINE_WRAPPERS
#include <windows.h>
#include <initguid.h>
#include <d3d12.h>
#include <d3dcompiler.h>
#include <dxgi1_4.h>

#define CHECK(n, call) do { if (FAILED(call)) ExitProcess(n); } while (0)
enum { W = 640, H = 360, PITCH = W * 4 };
static D3D12_GRAPHICS_PIPELINE_STATE_DESC pipeline;
static DXGI_SWAP_CHAIN_DESC chain;
static D3D12_RESOURCE_DESC buffer;
static D3D12_TEXTURE_COPY_LOCATION src, dst;
static D3D12_RESOURCE_BARRIER barrier;
static const char shader[] =
    "float4 vs(uint id:SV_VertexID):SV_Position {"
    " float x = id == 1 ? 3.0 : -1.0;"
    " float y = id == 2 ? 3.0 : -1.0;"
    " return float4(x,y,0,1); }"
    "float4 ps(float4 pos:SV_Position):SV_Target {"
    " float2 p = pos.xy - float2(320,180);"
    " float r = length(p);"
    " float4 lime = float4(0,1,0,1);"
    " float4 violet = float4(0.52,0.15,0.95,1);"
    " if (r < 12) return lime;"
    " if (abs(p.x)>300) return float4(0,0,0,1);"
    " float a = abs(p.x) + abs(p.y);"
    " if (abs(a-98)<3 || abs(r-140)<2) return violet;"
    " if (abs(a-65)<5 || (abs(p.y)<2 && abs(p.x)>165)) return float4(0.72,1,0.16,1);"
    " float grid = step(0.965,frac(pos.x/32))+step(0.965,frac(pos.y/32));"
    " return float4(0.045,0.023,0.09,1) + violet*(0.09*grid+0.25*saturate(1-r/160)); }";

static D3D12_SHADER_BYTECODE compile(const char *entry, const char *model, int error) {
    ID3DBlob *blob;
    CHECK(error, D3DCompile(shader,sizeof(shader)-1,NULL,NULL,NULL,entry,model,0,0,&blob,NULL));
    D3D12_SHADER_BYTECODE code = {ID3D10Blob_GetBufferPointer(blob),ID3D10Blob_GetBufferSize(blob)};
    return code;
}

// Match the rendering device, which need not be DXGI adapter zero.
static void report_adapter(ID3D12Device *device, D3D_FEATURE_LEVEL level) {
    IDXGIFactory1 *factory;
    IDXGIAdapter1 *adapter;
    DXGI_ADAPTER_DESC1 desc;
    LUID id = ID3D12Device_GetAdapterLuid(device);
    if (FAILED(CreateDXGIFactory1(&IID_IDXGIFactory1,(void **)&factory))) return;
    for (UINT i=0; IDXGIFactory1_EnumAdapters1(factory,i,&adapter)==S_OK; ++i) {
        HRESULT hr = IDXGIAdapter1_GetDesc1(adapter,&desc);
        IDXGIAdapter1_Release(adapter);
        if (FAILED(hr) || id.LowPart!=desc.AdapterLuid.LowPart || id.HighPart!=desc.AdapterLuid.HighPart)
            continue;
        char name[512], line[640];
        DWORD written;
        if (!WideCharToMultiByte(CP_UTF8,0,desc.Description,-1,name,sizeof(name),NULL,NULL)) break;
        int len = wsprintfA(line,"SVGPU %u.%u %u %s\n",level>>12,(level>>8)&15,
                            !!(desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE),name);
        WriteFile(GetStdHandle(STD_OUTPUT_HANDLE),line,len,&written,NULL);
        break;
    }
    IDXGIFactory1_Release(factory);
}

void start(void) {
    ID3D12Device *device;
    ID3D12CommandQueue *queue;
    ID3D12CommandAllocator *allocator;
    ID3D12GraphicsCommandList *list;
    ID3D12Fence *fence;
    ID3D12DescriptorHeap *heap;
    ID3D12Resource *target, *readback;
    ID3D12PipelineState *state;
    ID3DBlob *signature;
    IDXGIFactory *factory;
    IDXGISwapChain *swap;
    D3D12_COMMAND_QUEUE_DESC q = {0};
    D3D12_DESCRIPTOR_HEAP_DESC hd = {D3D12_DESCRIPTOR_HEAP_TYPE_RTV,1,0,0};
    D3D12_HEAP_PROPERTIES hp = {D3D12_HEAP_TYPE_READBACK,0,0,1,1};
    D3D12_ROOT_SIGNATURE_DESC root = {0};
    const DXGI_FORMAT format = DXGI_FORMAT_R8G8B8A8_UNORM;
    HWND window = CreateWindowA("STATIC","sysVoid OS  |  Direct3D 12  |  Preparing shaders",
        WS_VISIBLE|WS_CAPTION|WS_SYSMENU,180,130,W+16,H+40,NULL,NULL,NULL,NULL);
    if (!window) ExitProcess(10);
    // Use the D3D12 API even when the adapter only exposes an 11.x feature level.
    D3D_FEATURE_LEVEL levels[] = {D3D_FEATURE_LEVEL_12_2, D3D_FEATURE_LEVEL_12_1,
        D3D_FEATURE_LEVEL_12_0, D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0};
    // Optional host baseline. The Wine checks normally let VKD3D select the device.
    IDXGIAdapter1 *selected = NULL;
    char index[4];
    DWORD length = GetEnvironmentVariableA("SYSVOID_PROBE_DXGI_INDEX", index, sizeof(index));
    if (length) {
        if (length >= sizeof(index)) ExitProcess(34);
        UINT number = 0;
        for (DWORD i=0; i<length; ++i) {
            if (index[i]<'0' || index[i]>'9') ExitProcess(34);
            number = number*10 + (index[i]-'0');
        }
        IDXGIFactory1 *adapters;
        CHECK(35, CreateDXGIFactory1(&IID_IDXGIFactory1,(void **)&adapters));
        CHECK(36, IDXGIFactory1_EnumAdapters1(adapters,number,&selected));
        IDXGIFactory1_Release(adapters);
    }
    CHECK(11, D3D12CreateDevice((IUnknown *)selected,D3D_FEATURE_LEVEL_11_0,&IID_ID3D12Device,(void **)&device));
    if (selected) IDXGIAdapter1_Release(selected);
    D3D12_FEATURE_DATA_FEATURE_LEVELS caps = {5,levels,0};
    CHECK(33, ID3D12Device_CheckFeatureSupport(device,D3D12_FEATURE_FEATURE_LEVELS,&caps,sizeof(caps)));
    CHECK(12, ID3D12Device_CreateCommandQueue(device,&q,&IID_ID3D12CommandQueue,(void **)&queue));
    CHECK(13, CreateDXGIFactory1(&IID_IDXGIFactory,(void **)&factory));
    chain.BufferDesc.Width = W;
    chain.BufferDesc.Height = H;
    chain.BufferDesc.Format = format;
    chain.SampleDesc.Count = 1;
    chain.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    chain.BufferCount = 2;
    chain.OutputWindow = window;
    chain.Windowed = TRUE;
    chain.SwapEffect = DXGI_SWAP_EFFECT_FLIP_DISCARD;
    CHECK(14, IDXGIFactory_CreateSwapChain(factory,(IUnknown *)queue,&chain,&swap));
    CHECK(15, IDXGISwapChain_GetBuffer(swap,0,&IID_ID3D12Resource,(void **)&target));
    CHECK(16, ID3D12Device_CreateDescriptorHeap(device,&hd,&IID_ID3D12DescriptorHeap,(void **)&heap));
    D3D12_CPU_DESCRIPTOR_HANDLE rtv = ID3D12DescriptorHeap_GetCPUDescriptorHandleForHeapStart(heap);
    ID3D12Device_CreateRenderTargetView(device,target,NULL,rtv);

    CHECK(17, D3D12SerializeRootSignature(&root,D3D_ROOT_SIGNATURE_VERSION_1,&signature,NULL));
    CHECK(18, ID3D12Device_CreateRootSignature(device,0,ID3D10Blob_GetBufferPointer(signature),
        ID3D10Blob_GetBufferSize(signature),&IID_ID3D12RootSignature,(void **)&pipeline.pRootSignature));
    pipeline.VS = compile("vs","vs_5_0",19);
    pipeline.PS = compile("ps","ps_5_0",20);
    pipeline.SampleMask = ~0u;
    pipeline.RasterizerState.FillMode = D3D12_FILL_MODE_SOLID;
    pipeline.RasterizerState.CullMode = D3D12_CULL_MODE_NONE;
    pipeline.RasterizerState.DepthClipEnable = TRUE;
    pipeline.BlendState.RenderTarget[0].RenderTargetWriteMask = D3D12_COLOR_WRITE_ENABLE_ALL;
    pipeline.PrimitiveTopologyType = D3D12_PRIMITIVE_TOPOLOGY_TYPE_TRIANGLE;
    pipeline.NumRenderTargets = 1;
    pipeline.RTVFormats[0] = format;
    pipeline.SampleDesc.Count = 1;
    CHECK(21, ID3D12Device_CreateGraphicsPipelineState(device,&pipeline,&IID_ID3D12PipelineState,(void **)&state));
    CHECK(22, ID3D12Device_CreateCommandAllocator(device,D3D12_COMMAND_LIST_TYPE_DIRECT,
        &IID_ID3D12CommandAllocator,(void **)&allocator));
    CHECK(23, ID3D12Device_CreateCommandList(device,0,D3D12_COMMAND_LIST_TYPE_DIRECT,allocator,state,
        &IID_ID3D12GraphicsCommandList,(void **)&list));
    buffer.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER;
    buffer.Width = PITCH * H;
    buffer.Height = buffer.DepthOrArraySize = buffer.MipLevels = buffer.SampleDesc.Count = 1;
    buffer.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
    CHECK(24, ID3D12Device_CreateCommittedResource(device,&hp,0,&buffer,D3D12_RESOURCE_STATE_COPY_DEST,
        NULL,&IID_ID3D12Resource,(void **)&readback));
    barrier.Transition.pResource = target;
    barrier.Transition.StateBefore = D3D12_RESOURCE_STATE_PRESENT;
    barrier.Transition.StateAfter = D3D12_RESOURCE_STATE_RENDER_TARGET;
    ID3D12GraphicsCommandList_ResourceBarrier(list,1,&barrier);
    D3D12_VIEWPORT viewport = {0,0,W,H,0,1};
    D3D12_RECT rect = {0,0,W,H};
    ID3D12GraphicsCommandList_SetGraphicsRootSignature(list,pipeline.pRootSignature);
    ID3D12GraphicsCommandList_RSSetViewports(list,1,&viewport);
    ID3D12GraphicsCommandList_RSSetScissorRects(list,1,&rect);
    ID3D12GraphicsCommandList_OMSetRenderTargets(list,1,&rtv,FALSE,NULL);
    ID3D12GraphicsCommandList_IASetPrimitiveTopology(list,D3D_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    ID3D12GraphicsCommandList_DrawInstanced(list,3,1,0,0);
    barrier.Transition.StateBefore = D3D12_RESOURCE_STATE_RENDER_TARGET;
    barrier.Transition.StateAfter = D3D12_RESOURCE_STATE_COPY_SOURCE;
    ID3D12GraphicsCommandList_ResourceBarrier(list,1,&barrier);
    src.pResource = target;
    src.Type = D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
    dst.pResource = readback;
    dst.Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;
    dst.PlacedFootprint.Footprint = (D3D12_SUBRESOURCE_FOOTPRINT){format,W,H,1,PITCH};
    ID3D12GraphicsCommandList_CopyTextureRegion(list,&dst,0,0,0,&src,NULL);
    barrier.Transition.StateBefore = D3D12_RESOURCE_STATE_COPY_SOURCE;
    barrier.Transition.StateAfter = D3D12_RESOURCE_STATE_PRESENT;
    ID3D12GraphicsCommandList_ResourceBarrier(list,1,&barrier);
    CHECK(25, ID3D12GraphicsCommandList_Close(list));
    ID3D12CommandList *commands[] = {(ID3D12CommandList *)list};
    ID3D12CommandQueue_ExecuteCommandLists(queue,1,commands);
    CHECK(26, ID3D12Device_CreateFence(device,0,0,&IID_ID3D12Fence,(void **)&fence));
    CHECK(27, ID3D12CommandQueue_Signal(queue,fence,1));
    HANDLE done = CreateEventA(NULL,FALSE,FALSE,NULL);
    CHECK(28, ID3D12Fence_SetEventOnCompletion(fence,1,done));
    if (WaitForSingleObject(done,15000) != WAIT_OBJECT_0 || ID3D12Fence_GetCompletedValue(fence)!=1)
        ExitProcess(29);
    DWORD *pixels;
    CHECK(30, ID3D12Resource_Map(readback,0,NULL,(void **)&pixels));
    if (pixels[H/2*W+W/2] != 0xff00ff00 || pixels[0] != 0xff000000) ExitProcess(31);
    ID3D12Resource_Unmap(readback,0,NULL);
    CHECK(32, IDXGISwapChain_Present(swap,1,0));
    report_adapter(device,caps.MaxSupportedFeatureLevel);
    char title[120];
    wsprintfA(title,"sysVoid OS  |  Direct3D 12  |  Feature level %u.%u  |  Shader readback passed",
              caps.MaxSupportedFeatureLevel >> 12, (caps.MaxSupportedFeatureLevel >> 8) & 15);
    SetWindowTextA(window,title);
    MSG msg;
    DWORD startTime = GetTickCount();
    while (GetTickCount()-startTime < 4000 && IsWindow(window)) {
        while (PeekMessageA(&msg,NULL,0,0,PM_REMOVE)) DispatchMessageA(&msg);
        Sleep(15);
    }
    if (caps.MaxSupportedFeatureLevel < D3D_FEATURE_LEVEL_12_0)
        ExitProcess(caps.MaxSupportedFeatureLevel == D3D_FEATURE_LEVEL_11_1 ? 41 : 40);
    ExitProcess(0);
}
