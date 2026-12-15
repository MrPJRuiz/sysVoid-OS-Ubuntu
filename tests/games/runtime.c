#include <windows.h>

typedef void *(__cdecl *Copy)(void *, const void *, SIZE_T);
typedef unsigned int (__cdecl *ThreadId)(void);
typedef long (__cdecl *Parse)(const char *, char **, int);
typedef BOOL (WINAPI *CheckVersion)(UINT, UINT);

// Distinguish DLLs supplied by Wine from the Microsoft redistributable.
static int builtin(HMODULE module) {
    const char *tag = (const char *)module + 64;
    const char *marker = "Wine builtin DLL";
    for (int i=0; marker[i]; i++) if (tag[i]!=marker[i]) return 0;
    return 1;
}

void start(void) {
    HMODULE vc = LoadLibraryA("vcruntime140.dll");
    HMODULE cpp = LoadLibraryA("msvcp140.dll");
    HMODULE dx = LoadLibraryA("d3dx9_43.dll");
    HMODULE crt = LoadLibraryA("ucrtbase.dll");
    Copy copy = (Copy)GetProcAddress(vc,"memcpy");
    ThreadId tid = (ThreadId)GetProcAddress(cpp,"_Thrd_id");
    CheckVersion check = (CheckVersion)GetProcAddress(dx,"D3DXCheckVersion");
    Parse parse = (Parse)GetProcAddress(crt,"strtol");
    if (!vc || !copy) ExitProcess(1);
    if (!cpp || !tid) ExitProcess(2);
    if (!dx || !check) ExitProcess(3);
    if (!crt || !parse) ExitProcess(4);
    char digits[5];
    if (copy(digits,"1200",5)!=digits || digits[3]!='0' || digits[4]) ExitProcess(5);
    if (tid()!=GetCurrentThreadId()) ExitProcess(6);
    if (!check(32,43) || check(0,0)) ExitProcess(7);
    if (parse(digits,NULL,10)!=1200) ExitProcess(8);
    int fallback = builtin(vc) | (builtin(cpp)<<1) | (builtin(dx)<<2);
    ExitProcess(fallback ? 16 + fallback : 0);
}
