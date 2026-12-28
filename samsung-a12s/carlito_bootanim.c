#include <fcntl.h>
#include <linux/fb.h>
#include <stdint.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

static inline uint32_t rgba(uint8_t r, uint8_t g, uint8_t b) {
    return (0xFFu << 24) | ((uint32_t)b << 16) | ((uint32_t)g << 8) | (uint32_t)r;
}

int main(void) {
    int fb = open("/dev/graphics/fb0", O_RDWR);
    if (fb < 0) fb = open("/dev/fb0", O_RDWR);
    if (fb < 0) return 1;

    struct fb_var_screeninfo vi;
    if (ioctl(fb, FBIOGET_VSCREENINFO, &vi) != 0) return 1;
    ioctl(fb, FBIOBLANK, 0);

    int w = (int)vi.xres;
    int h = (int)vi.yres;
    size_t bytes = (size_t)w * (size_t)h * 4;
    uint32_t *fbp = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_SHARED, fb, 0);
    if (fbp == MAP_FAILED) return 1;

    int cx = w / 2;
    int cy = h / 2 - 40;
    uint32_t bg = rgba(5, 8, 17);

    int frame = 0;
    while (1) {
        for (int i = 0; i < w * h; i++) fbp[i] = bg;

        int pulse = (frame * 6) % 180;
        for (int ring = 0; ring < 3; ring++) {
            int rad = 75 + ((pulse + ring * 60) % 180);
            int fade = 255 - ((rad - 75) * 240 / 180);
            if (fade < 15) fade = 15;
            uint32_t col = rgba((56 * fade) / 255, (189 * fade) / 255, (248 * fade) / 255);
            for (int y = cy - rad - 3; y <= cy + rad + 3; y++) {
                if (y < 0 || y >= h) continue;
                for (int x = cx - rad - 3; x <= cx + rad + 3; x++) {
                    if (x < 0 || x >= w) continue;
                    int dx = x - cx, dy = y - cy;
                    int d2 = dx * dx + dy * dy;
                    if (d2 >= (rad - 2) * (rad - 2) && d2 <= (rad + 2) * (rad + 2)) {
                        fbp[y * w + x] = col;
                    }
                }
            }
        }

        uint32_t c_col = rgba(56, 189, 248);
        for (int y = cy - 64; y <= cy + 64; y++) {
            for (int x = cx - 64; x <= cx + 64; x++) {
                int dx = x - cx, dy = y - cy;
                int d2 = dx * dx + dy * dy;
                if (d2 >= 36 * 36 && d2 <= 58 * 58) {
                    if (!(dx > 16 && dy > -26 && dy < 26)) {
                        fbp[y * w + x] = c_col;
                    }
                }
            }
        }

        int bw = 360, bh = 12;
        int bx = cx - bw / 2, by = cy + 210;
        uint32_t track = rgba(30, 41, 59);
        uint32_t fill = rgba(56, 189, 248);
        int prog = ((frame * 10) % (bw + 100));
        for (int y = by; y < by + bh; y++) {
            for (int x = bx; x < bx + bw; x++) {
                int rx = x - bx;
                int in_seg = (rx >= prog - 100 && rx <= prog);
                fbp[y * w + x] = in_seg ? fill : track;
            }
        }

        vi.yoffset = 0;
        ioctl(fb, FBIOPAN_DISPLAY, &vi);
        usleep(33000);
        frame++;
    }
    return 0;
}
