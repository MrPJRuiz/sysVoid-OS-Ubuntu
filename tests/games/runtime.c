#include <windows.h>

// Verify both the loader and representative runtime exports in this profile.
void start(void) {
    HMODULE vc = LoadLibraryA("vcruntime140.dll");
    HMODULE cpp = LoadLibraryA("msvcp140.dll");
    HMODULE dx = LoadLibraryA("d3dx9_43.dll");
    if (!vc || !GetProcAddress(vc, "memcpy")) ExitProcess(1);
    if (!cpp || !GetProcAddress(cpp, "_Thrd_id")) ExitProcess(2);
    if (!dx || !GetProcAddress(dx, "D3DXCheckVersion")) ExitProcess(3);
    ExitProcess(0);
}
