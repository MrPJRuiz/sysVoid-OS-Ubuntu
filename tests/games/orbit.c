#define COBJMACROS
#include <windows.h>
#include <d3d9.h>
#include <xinput.h>

static IDirect3DDevice9 *gpu;
static D3DPRESENT_PARAMETERS params;
static int bricks[30];

static void box(int x, int y, int w, int h, DWORD color) {
    D3DRECT r = {x,y,x+w,y+h};
    IDirect3DDevice9_Clear(gpu,1,&r,D3DCLEAR_TARGET,color,0,0);
}

void start(void) {
    HWND window = CreateWindowA("STATIC","sysVoid Orbit | Arrows to move | Esc to quit",
        WS_VISIBLE|WS_CAPTION|WS_SYSMENU,100,100,720,460,NULL,NULL,NULL,NULL);
    IDirect3D9 *api = Direct3DCreate9(D3D_SDK_VERSION);
    params.Windowed = TRUE;
    params.SwapEffect = D3DSWAPEFFECT_DISCARD;
    params.BackBufferWidth = 720;
    params.BackBufferHeight = 420;
    params.PresentationInterval = D3DPRESENT_INTERVAL_IMMEDIATE;
    if (!api || FAILED(IDirect3D9_CreateDevice(api,0,D3DDEVTYPE_HAL,window,
        D3DCREATE_HARDWARE_VERTEXPROCESSING,&params,&gpu))) ExitProcess(9);
    int pad=300, x=360, y=200, dx=3, dy=3, left=0;
    MSG msg;
    while (IsWindow(window) && !(GetAsyncKeyState(VK_ESCAPE)&0x8000)) {
        while (PeekMessageA(&msg,NULL,0,0,PM_REMOVE)) DispatchMessageA(&msg);
        if (!left || y>=410) {
            for(int i=0;i<30;i++) bricks[i]=1;
            left=30; x=360; y=200; dy=3;
        }
        XINPUT_STATE state = {0};
        int connected = XInputGetState(0, &state) == ERROR_SUCCESS;
        int stick = connected ? state.Gamepad.sThumbLX : 0;
        int buttons = connected ? state.Gamepad.wButtons : 0;
        if (((GetAsyncKeyState(VK_LEFT)&0x8000) || stick < -9000 || (buttons & XINPUT_GAMEPAD_DPAD_LEFT)) && pad>0) pad-=10;
        if (((GetAsyncKeyState(VK_RIGHT)&0x8000) || stick > 9000 || (buttons & XINPUT_GAMEPAD_DPAD_RIGHT)) && pad<600) pad+=10;
        x+=dx; y+=dy;
        if (x<=3 || x>=708) dx=-dx;
        if (y<=3 || (dy>0 && y>=380 && y<384 && x+10>=pad && x<pad+120)) dy=-dy;
        box(0,0,720,420,0xff100d20);
        for(int i=0;i<30;i++) {
            int a=12+70*(i%10), b=85+28*(i/10);
            if (!bricks[i]) continue;
            if (x+10>a && x<a+64 && y+10>b && y<b+22) {
                bricks[i]=0; left--; dy=-dy; continue;
            }
            box(a,b,64,22,i<10?0xffbdff30:i<20?0xffc055ff:0xff7953ee);
        }
        if (connected) box(12,12,32,8,0xffbdff30);
        box(pad,390,120,10,0xffbdff30);
        box(x,y,10,10,0xffffffff);
        if (FAILED(IDirect3DDevice9_Present(gpu,NULL,NULL,NULL,NULL))) ExitProcess(8);
        Sleep(15);
    }
    ExitProcess(0);
}
