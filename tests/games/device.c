#define COBJMACROS
#include <windows.h>
#include <d3d11.h>
#include <d3d12.h>

// Short-lived, freestanding probes. The process exits on the first failed stage.
#define CHECK(code, call) do { if (FAILED(call)) ExitProcess(code); } while (0)

void start(void) {
#ifdef TEST12
    static const GUID iid = {0x189819f1,0x1db6,0x4b57,{0xbe,0x54,0x18,0x21,0x33,0x9b,0x85,0xf7}};
    static const GUID qid = {0x0ec870a6,0x5d7e,0x4c22,{0x8c,0xfc,0x5b,0xaa,0xe0,0x76,0x16,0xed}};
    static const GUID fid = {0x0a753dcf,0xc4d8,0x4b91,{0xad,0xf6,0xbe,0x5a,0x60,0xd9,0x5a,0x76}};
    ID3D12Device *device;
    ID3D12CommandQueue *queue;
    ID3D12Fence *fence;
    D3D12_COMMAND_QUEUE_DESC desc = {0};
    CHECK(1, D3D12CreateDevice(NULL,D3D_FEATURE_LEVEL_11_0,&iid,(void **)&device));
    CHECK(2, ID3D12Device_CreateCommandQueue(device,&desc,&qid,(void **)&queue));
    CHECK(3, ID3D12Device_CreateFence(device,0,D3D12_FENCE_FLAG_NONE,&fid,(void **)&fence));
    CHECK(4, ID3D12CommandQueue_Signal(queue,fence,42));
    HANDLE event = CreateEventA(NULL,FALSE,FALSE,NULL);
    if (!event) ExitProcess(5);
    CHECK(6, ID3D12Fence_SetEventOnCompletion(fence,42,event));
    if (WaitForSingleObject(event,10000) != WAIT_OBJECT_0 ||
        ID3D12Fence_GetCompletedValue(fence) != 42) ExitProcess(7);
#else
    ID3D11Device *device;
    ID3D11DeviceContext *ctx;
    ID3D11Texture2D *target, *staging;
    ID3D11RenderTargetView *view;
    D3D11_MAPPED_SUBRESOURCE map;
    D3D11_TEXTURE2D_DESC desc = {16,16,1,1,DXGI_FORMAT_R8G8B8A8_UNORM,
        {1,0},D3D11_USAGE_DEFAULT,D3D11_BIND_RENDER_TARGET,0,0};
    const FLOAT green[] = {0,1,0,1};
    CHECK(1, D3D11CreateDevice(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,NULL,0,
        D3D11_SDK_VERSION,&device,NULL,&ctx));
    CHECK(2, ID3D11Device_CreateTexture2D(device,&desc,NULL,&target));
    CHECK(3, ID3D11Device_CreateRenderTargetView(device,(ID3D11Resource *)target,NULL,&view));
    desc.Usage = D3D11_USAGE_STAGING;
    desc.BindFlags = 0;
    desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    CHECK(4, ID3D11Device_CreateTexture2D(device,&desc,NULL,&staging));
    ID3D11DeviceContext_ClearRenderTargetView(ctx,view,green);
    ID3D11DeviceContext_CopyResource(ctx,(ID3D11Resource *)staging,(ID3D11Resource *)target);
    CHECK(5, ID3D11DeviceContext_Map(ctx,(ID3D11Resource *)staging,0,D3D11_MAP_READ,0,&map));
    for (int y=0;y<16;y++) {
        DWORD *row = (DWORD *)((BYTE *)map.pData + y*map.RowPitch);
        for (int x=0;x<16;x++) if (row[x] != 0xff00ff00) ExitProcess(6);
    }
    ID3D11DeviceContext_Unmap(ctx,(ID3D11Resource *)staging,0);
#endif
    ExitProcess(0);
}
