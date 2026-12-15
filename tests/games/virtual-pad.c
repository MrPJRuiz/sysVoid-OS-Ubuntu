// Run only inside a disposable Linux guest with /dev/uinput access.
// Emits gamepad events for one minute. No keyboard or mouse capabilities.
#include <fcntl.h>
#include <linux/uinput.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int pad;
static void check(int result) {
    if (result < 0) { perror("virtual pad"); exit(1); }
}
static void emit(int type, int code, int value) {
    struct input_event event = {.type=type, .code=code, .value=value};
    check(write(pad, &event, sizeof(event)));
}
int main(void) {
    pad = open("/dev/uinput", O_WRONLY | O_NONBLOCK);
    check(pad);
    check(ioctl(pad, UI_SET_EVBIT, EV_KEY));
    int keys[] = {BTN_A,BTN_B,BTN_X,BTN_Y,BTN_TL,BTN_TR,BTN_SELECT,BTN_START,
                  BTN_MODE,BTN_THUMBL,BTN_THUMBR};
    for (unsigned i=0; i<sizeof(keys)/sizeof(*keys); i++)
        check(ioctl(pad, UI_SET_KEYBIT, keys[i]));
    check(ioctl(pad, UI_SET_EVBIT, EV_ABS));
    int axes[] = {ABS_X,ABS_Y,ABS_RX,ABS_RY,ABS_Z,ABS_RZ,ABS_HAT0X,ABS_HAT0Y};
    for (int i=0; i<8; i++) {
        struct uinput_abs_setup axis = {.code=axes[i]};
        axis.absinfo.minimum = i<4 ? -32768 : i<6 ? 0 : -1;
        axis.absinfo.maximum = i<4 ? 32767 : i<6 ? 255 : 1;
        check(ioctl(pad, UI_SET_ABSBIT, axes[i]));
        check(ioctl(pad, UI_ABS_SETUP, &axis));
    }
    struct uinput_setup dev = {.name="sysVoid Virtual Gamepad",
        .id={.bustype=BUS_USB,.vendor=0x045e,.product=0x028e,.version=0x114}};
    check(ioctl(pad, UI_DEV_SETUP, &dev));
    check(ioctl(pad, UI_DEV_CREATE));
    for (int i=0; i<60; i++) {
        emit(EV_ABS, ABS_X, i%2 ? 24000 : -24000);
        emit(EV_SYN, SYN_REPORT, 0);
        sleep(1);
    }
    check(ioctl(pad, UI_DEV_DESTROY));
    close(pad);
    return 0;
}
