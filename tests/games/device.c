#include <windows.h>
#include <d3d11.h>
#include <d3d12.h>

void start(void) {
    void *device = NULL;
#ifdef TEST12
    static const GUID iid = {0x189819f1,0x1db6,0x4b57,{0xbe,0x54,0x18,0x21,0x33,0x9b,0x85,0xf7}};
    HRESULT hr = D3D12CreateDevice(NULL,D3D_FEATURE_LEVEL_11_0,&iid,&device);
#else
    HRESULT hr = D3D11CreateDevice(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,NULL,0,
        D3D11_SDK_VERSION,(ID3D11Device **)&device,NULL,NULL);
#endif
    ExitProcess(FAILED(hr) || !device);
}
