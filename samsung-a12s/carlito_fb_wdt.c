#include <fcntl.h>
#include <linux/fb.h>
#include <sys/ioctl.h>
#include <unistd.h>

int main(void) {
    int fb = open("/dev/graphics/fb0", O_RDWR);
    if (fb < 0) fb = open("/dev/fb0", O_RDWR);
    int wdt0 = open("/dev/watchdog0", O_WRONLY);
    if (wdt0 < 0) wdt0 = open("/dev/watchdog", O_WRONLY);
    int wdt1 = open("/dev/watchdog1", O_WRONLY);

    struct fb_var_screeninfo vi;
    if (fb >= 0) {
        ioctl(fb, FBIOGET_VSCREENINFO, &vi);
        ioctl(fb, FBIOBLANK, 0);
    }

    int tick = 0;
    while (1) {
        if (fb >= 0) {
            vi.yoffset = 0;
            ioctl(fb, FBIOPAN_DISPLAY, &vi);
        }
        if (tick % 60 == 0) {
            if (wdt0 >= 0) { ssize_t r = write(wdt0, "1", 1); (void)r; }
            if (wdt1 >= 0) { ssize_t r = write(wdt1, "1", 1); (void)r; }
        }
        usleep(45000);
        tick++;
    }
    return 0;
}
