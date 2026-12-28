#define _GNU_SOURCE
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/input.h>
#include <pty.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

static const uint8_t font8x8[95][8] = {
    {0x00,0x00,0x00,0x00,0x00,0x00,0x00,0x00},{0x18,0x3c,0x3c,0x18,0x18,0x00,0x18,0x00},
    {0x36,0x36,0x00,0x00,0x00,0x00,0x00,0x00},{0x36,0x36,0x7f,0x36,0x7f,0x36,0x36,0x00},
    {0x0c,0x3e,0x03,0x1e,0x30,0x1f,0x0c,0x00},{0x00,0x63,0x33,0x18,0x0c,0x66,0x63,0x00},
    {0x1c,0x36,0x1c,0x6e,0x3b,0x33,0x6e,0x00},{0x06,0x06,0x03,0x00,0x00,0x00,0x00,0x00},
    {0x18,0x0c,0x06,0x06,0x06,0x0c,0x18,0x00},{0x06,0x0c,0x18,0x18,0x18,0x0c,0x06,0x00},
    {0x00,0x66,0x3c,0xff,0x3c,0x66,0x00,0x00},{0x00,0x0c,0x0c,0x3f,0x0c,0x0c,0x00,0x00},
    {0x00,0x00,0x00,0x00,0x00,0x0c,0x0c,0x06},{0x00,0x00,0x00,0x3f,0x00,0x00,0x00,0x00},
    {0x00,0x00,0x00,0x00,0x00,0x0c,0x0c,0x00},{0x60,0x30,0x18,0x0c,0x06,0x03,0x01,0x00},
    {0x3e,0x63,0x73,0x7b,0x6f,0x67,0x3e,0x00},{0x0c,0x0e,0x0c,0x0c,0x0c,0x0c,0x3f,0x00},
    {0x1e,0x33,0x30,0x1c,0x06,0x33,0x3f,0x00},{0x1e,0x33,0x30,0x1c,0x30,0x33,0x1e,0x00},
    {0x38,0x3c,0x36,0x33,0x7f,0x30,0x78,0x00},{0x3f,0x03,0x1f,0x30,0x30,0x33,0x1e,0x00},
    {0x1c,0x06,0x03,0x1f,0x33,0x33,0x1e,0x00},{0x3f,0x33,0x30,0x18,0x0c,0x0c,0x0c,0x00},
    {0x1e,0x33,0x33,0x1e,0x33,0x33,0x1e,0x00},{0x1e,0x33,0x33,0x3e,0x30,0x18,0x0e,0x00},
    {0x00,0x0c,0x0c,0x00,0x0c,0x0c,0x00,0x00},{0x00,0x0c,0x0c,0x00,0x0c,0x0c,0x06,0x00},
    {0x18,0x0c,0x06,0x03,0x06,0x0c,0x18,0x00},{0x00,0x00,0x3f,0x00,0x3f,0x00,0x00,0x00},
    {0x06,0x0c,0x18,0x30,0x18,0x0c,0x06,0x00},{0x1e,0x33,0x30,0x18,0x0c,0x00,0x0c,0x00},
    {0x3e,0x63,0x7b,0x7b,0x7b,0x03,0x1e,0x00},{0x0c,0x1e,0x33,0x33,0x3f,0x33,0x33,0x00},
    {0x3f,0x66,0x66,0x3e,0x66,0x66,0x3f,0x00},{0x3c,0x66,0x03,0x03,0x03,0x66,0x3c,0x00},
    {0x1f,0x36,0x66,0x66,0x66,0x36,0x1f,0x00},{0x7f,0x46,0x16,0x1e,0x16,0x46,0x7f,0x00},
    {0x7f,0x46,0x16,0x1e,0x16,0x06,0x0f,0x00},{0x3c,0x66,0x03,0x03,0x73,0x66,0x7c,0x00},
    {0x33,0x33,0x33,0x3f,0x33,0x33,0x33,0x00},{0x1e,0x0c,0x0c,0x0c,0x0c,0x0c,0x1e,0x00},
    {0x78,0x30,0x30,0x30,0x33,0x33,0x1e,0x00},{0x67,0x66,0x36,0x1e,0x36,0x66,0x67,0x00},
    {0x0f,0x06,0x06,0x06,0x46,0x66,0x7f,0x00},{0x63,0x77,0x7f,0x6b,0x63,0x63,0x63,0x00},
    {0x63,0x67,0x6f,0x7b,0x73,0x63,0x63,0x00},{0x1c,0x36,0x63,0x63,0x63,0x36,0x1c,0x00},
    {0x3f,0x66,0x66,0x3e,0x06,0x06,0x0f,0x00},{0x1e,0x33,0x33,0x33,0x3b,0x1e,0x38,0x00},
    {0x3f,0x66,0x66,0x3e,0x36,0x66,0x67,0x00},{0x1e,0x33,0x07,0x0e,0x38,0x33,0x1e,0x00},
    {0x3f,0x2d,0x0c,0x0c,0x0c,0x0c,0x1e,0x00},{0x33,0x33,0x33,0x33,0x33,0x33,0x3f,0x00},
    {0x33,0x33,0x33,0x33,0x33,0x1e,0x0c,0x00},{0x63,0x63,0x63,0x6b,0x7f,0x77,0x63,0x00},
    {0x63,0x63,0x36,0x1c,0x36,0x63,0x63,0x00},{0x33,0x33,0x33,0x1e,0x0c,0x0c,0x1e,0x00},
    {0x7f,0x63,0x31,0x18,0x4c,0x66,0x7f,0x00},{0x1e,0x06,0x06,0x06,0x06,0x06,0x1e,0x00},
    {0x03,0x06,0x0c,0x18,0x30,0x60,0x40,0x00},{0x1e,0x18,0x18,0x18,0x18,0x18,0x1e,0x00},
    {0x08,0x1c,0x36,0x63,0x00,0x00,0x00,0x00},{0x00,0x00,0x00,0x00,0x00,0x00,0xff,0x00},
    {0x0c,0x0c,0x18,0x00,0x00,0x00,0x00,0x00},{0x00,0x00,0x1e,0x30,0x3e,0x33,0x6e,0x00},
    {0x07,0x06,0x06,0x3e,0x66,0x66,0x3b,0x00},{0x00,0x00,0x1e,0x33,0x03,0x33,0x1e,0x00},
    {0x38,0x30,0x30,0x3e,0x33,0x33,0x6e,0x00},{0x00,0x00,0x1e,0x33,0x3f,0x03,0x1e,0x00},
    {0x1c,0x36,0x06,0x0f,0x06,0x06,0x0f,0x00},{0x00,0x00,0x6e,0x33,0x33,0x3e,0x30,0x1f},
    {0x07,0x06,0x36,0x6e,0x66,0x66,0x67,0x00},{0x0c,0x00,0x0e,0x0c,0x0c,0x0c,0x1e,0x00},
    {0x30,0x00,0x30,0x30,0x30,0x33,0x33,0x1e},{0x07,0x06,0x66,0x36,0x1e,0x36,0x67,0x00},
    {0x0e,0x0c,0x0c,0x0c,0x0c,0x0c,0x1e,0x00},{0x00,0x00,0x33,0x7f,0x7f,0x6b,0x63,0x00},
    {0x00,0x00,0x1f,0x33,0x33,0x33,0x33,0x00},{0x00,0x00,0x1e,0x33,0x33,0x33,0x1e,0x00},
    {0x00,0x00,0x3b,0x66,0x66,0x3e,0x06,0x0f},{0x00,0x00,0x6e,0x33,0x33,0x3e,0x30,0x78},
    {0x00,0x00,0x3b,0x6e,0x66,0x06,0x0f,0x00},{0x00,0x00,0x3e,0x03,0x1e,0x30,0x1f,0x00},
    {0x08,0x0c,0x3e,0x0c,0x0c,0x2c,0x18,0x00},{0x00,0x00,0x33,0x33,0x33,0x33,0x6e,0x00},
    {0x00,0x00,0x33,0x33,0x33,0x1e,0x0c,0x00},{0x00,0x00,0x63,0x6b,0x7f,0x7f,0x36,0x00},
    {0x00,0x00,0x63,0x36,0x1c,0x36,0x63,0x00},{0x00,0x00,0x33,0x33,0x33,0x3e,0x30,0x1f},
    {0x00,0x00,0x3f,0x19,0x0c,0x26,0x3f,0x00},{0x38,0x0c,0x0c,0x07,0x0c,0x0c,0x38,0x00},
    {0x18,0x18,0x18,0x00,0x18,0x18,0x18,0x00},{0x07,0x0c,0x0c,0x38,0x0c,0x0c,0x07,0x00},
    {0x6e,0x3b,0x00,0x00,0x00,0x00,0x00,0x00}
};

static int fb_fd = -1;
static uint32_t *fbp = NULL;
static struct fb_var_screeninfo vinfo;
static int W = 720, H = 1600, STRIDE = 720;

static void rect(int x, int y, int w, int h, uint32_t col) {
    if (x < 0) { w += x; x = 0; }
    if (y < 0) { h += y; y = 0; }
    if (x + w > W) w = W - x;
    if (y + h > H) h = H - y;
    for (int r = 0; r < h; r++) {
        uint32_t *row = fbp + (y + r) * STRIDE + x;
        for (int c = 0; c < w; c++) row[c] = col;
    }
}

static void draw_text(int x, int y, const char *s, uint32_t fg, uint32_t bg, int sc) {
    while (*s && x + 8 * sc <= W) {
        unsigned char ch = (unsigned char)*s++;
        if (ch < 32 || ch > 126) ch = ' ';
        const uint8_t *g = font8x8[ch - 32];
        for (int r = 0; r < 8; r++) {
            for (int c = 0; c < 8; c++) {
                if (g[r] & (1 << c)) rect(x + c * sc, y + r * sc, sc, sc, fg);
                else if (bg != 0) rect(x + c * sc, y + r * sc, sc, sc, bg);
            }
        }
        x += 8 * sc;
    }
}

static void flush_fb(void) {
    vinfo.yoffset = 0;
    ioctl(fb_fd, FBIOBLANK, 0);
    ioctl(fb_fd, FBIOPAN_DISPLAY, &vinfo);
}

typedef struct { int x, y, w, h; const char *label; uint32_t bg; } Btn;
static void draw_btn(Btn b) {
    rect(b.x, b.y, b.w, b.h, b.bg);
    rect(b.x, b.y, b.w, 2, 0xFF38BDF8);
    rect(b.x, b.y + b.h - 2, b.w, 2, 0xFF38BDF8);
    int len = (int)strlen(b.label);
    int tx = b.x + (b.w - len * 16) / 2;
    int ty = b.y + (b.h - 16) / 2;
    draw_text(tx, ty, b.label, 0xFFFFFFFF, 0, 2);
}
static int hit(Btn b, int px, int py) {
    return px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h;
}

static int touch_fd = -1, tmax_x = 719, tmax_y = 1599;
static void init_touch(void) {
    char p[64];
    for (int i = 0; i < 12; i++) {
        snprintf(p, sizeof(p), "/dev/input/event%d", i);
        int fd = open(p, O_RDONLY | O_NONBLOCK);
        if (fd < 0) continue;
        struct input_absinfo ax, ay;
        if (ioctl(fd, EVIOCGABS(ABS_MT_POSITION_X), &ax) == 0 && ax.maximum > 0) {
            ioctl(fd, EVIOCGABS(ABS_MT_POSITION_Y), &ay);
            touch_fd = fd;
            tmax_x = ax.maximum;
            tmax_y = ay.maximum > 0 ? ay.maximum : 1599;
            return;
        }
        close(fd);
    }
}

static int poll_tap(int *out_x, int *out_y) {
    if (touch_fd < 0) return 0;
    static int cur_x = 0, cur_y = 0, down = 0;
    struct input_event ev;
    while (read(touch_fd, &ev, sizeof(ev)) == sizeof(ev)) {
        if (ev.type == EV_ABS) {
            if (ev.code == ABS_MT_POSITION_X || ev.code == ABS_X) cur_x = ev.value * W / (tmax_x + 1);
            if (ev.code == ABS_MT_POSITION_Y || ev.code == ABS_Y) cur_y = ev.value * H / (tmax_y + 1);
            if (ev.code == ABS_MT_TRACKING_ID) {
                if (ev.value >= 0) down = 1;
                else if (down) { down = 0; *out_x = cur_x; *out_y = cur_y; return 1; }
            }
        } else if (ev.type == EV_KEY && ev.code == BTN_TOUCH) {
            if (ev.value == 1) down = 1;
            else if (ev.value == 0 && down) { down = 0; *out_x = cur_x; *out_y = cur_y; return 1; }
        }
    }
    return 0;
}

static char zips[12][256];
static int n_zips = 0;
static void scan_dir(const char *dir) {
    DIR *d = opendir(dir);
    if (!d) return;
    struct dirent *de;
    while ((de = readdir(d)) && n_zips < 12) {
        size_t l = strlen(de->d_name);
        if (l > 4 && strcasecmp(de->d_name + l - 4, ".zip") == 0) {
            snprintf(zips[n_zips], sizeof(zips[0]), "%s/%s", dir, de->d_name);
            n_zips++;
        }
    }
    closedir(d);
}
static void scan_zips(void) {
    n_zips = 0;
    scan_dir("/sdcard");
    scan_dir("/data/media/0");
    scan_dir("/data/home/carlito");
    scan_dir("/tmp");
}

static char logs[32][64];
static int n_logs = 0;
static void add_log(const char *s) {
    if (n_logs < 32) {
        snprintf(logs[n_logs++], 64, "%.42s", s);
    } else {
        memmove(logs[0], logs[1], 31 * 64);
        snprintf(logs[31], 64, "%.42s", s);
    }
}

static void draw_header(const char *sub) {
    rect(0, 0, W, H, 0xFF0B1220);
    rect(0, 0, W, 148, 0xFF111C33);
    draw_text(24, 68, "CARLITO OS RECOVERY", 0xFF38BDF8, 0, 3);
    draw_text(24, 108, sub, 0xFFE2E8F0, 0, 2);
}

static void draw_install_screen(int done) {
    draw_header("Installing ZIP Package...");
    rect(20, 162, W - 40, 1090, 0xFF050811);
    int y = 178;
    for (int i = 0; i < n_logs; i++) {
        uint32_t col = 0xFFD1D5DB;
        if (strstr(logs[i], "WELCOME")) col = 0xFF38BDF8;
        else if (strstr(logs[i], "COMPLETE") || strstr(logs[i], "[SKIP]")) col = 0xFF4ADE80;
        else if (strstr(logs[i], "ERROR")) col = 0xFFF87171;
        draw_text(34, y, logs[i], col, 0, 2);
        y += 28;
    }
    if (done) {
        Btn b_reb = {40, 1290, W - 80, 110, "Reboot System", 0xFF0369A1};
        Btn b_bak = {40, 1430, W - 80, 110, "Back to Menu", 0xFF1E293B};
        draw_btn(b_reb);
        draw_btn(b_bak);
    }
    flush_fb();
}

static void run_zip_install(const char *zip_path) {
    n_logs = 0;
    add_log("Opening ZIP package...");
    draw_install_screen(0);

    int r1 = system("rm -rf /tmp/_zip_run && mkdir -p /tmp/_zip_run"); (void)r1;
    char cmd[512];
    snprintf(cmd, sizeof(cmd), "unzip -o \"%s\" META-INF/com/google/android/update-binary -d /tmp/_zip_run >/dev/null 2>&1", zip_path);
    if (system(cmd) != 0) {
        add_log("ERROR: No update-binary in ZIP!");
        draw_install_screen(1);
        return;
    }
    chmod("/tmp/_zip_run/META-INF/com/google/android/update-binary", 0755);

    int pfd[2];
    if (pipe(pfd) != 0) return;
    pid_t pid = fork();
    if (pid == 0) {
        close(pfd[0]);
        char fdstr[16];
        snprintf(fdstr, sizeof(fdstr), "%d", pfd[1]);
        execl("/bin/sh", "sh", "/tmp/_zip_run/META-INF/com/google/android/update-binary", "3", fdstr, zip_path, NULL);
        _exit(127);
    }
    close(pfd[1]);
    FILE *fp = fdopen(pfd[0], "r");
    char line[256];
    while (fp && fgets(line, sizeof(line), fp)) {
        size_t l = strlen(line);
        while (l > 0 && (line[l-1] == '\n' || line[l-1] == '\r')) line[--l] = 0;
        if (strncmp(line, "ui_print ", 9) == 0 && line[9]) {
            add_log(line + 9);
            draw_install_screen(0);
        }
    }
    if (fp) fclose(fp);
    int st = 0;
    waitpid(pid, &st, 0);
    if (WIFEXITED(st) && WEXITSTATUS(st) != 0) add_log("ERROR: Installer exited with error");
    draw_install_screen(1);
}

// --- Chroot Alpine Terminal Screen ---
static void run_chroot_terminal(void) {
    int r;
    r = system("mkdir -p /data/dev /data/proc /data/sys /data/dev/pts"); (void)r;
    r = system("mount --bind /dev /data/dev 2>/dev/null || true"); (void)r;
    r = system("mount -t proc proc /data/proc 2>/dev/null || true"); (void)r;
    r = system("mount -t sysfs sysfs /data/sys 2>/dev/null || true"); (void)r;
    r = system("mount -t devpts devpts /data/dev/pts 2>/dev/null || true"); (void)r;

    int master_fd = -1;
    pid_t pid = forkpty(&master_fd, NULL, NULL, NULL);
    if (pid == 0) {
        setenv("PATH", "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin", 1);
        setenv("TERM", "dumb", 1);
        setenv("HOME", "/root", 1);
        execl("/bin/busybox", "busybox", "chroot", "/data", "/bin/sh", "-l", NULL);
        _exit(127);
    }
    fcntl(master_fd, F_SETFL, O_NONBLOCK);

    char tlines[28][48];
    int nt = 0;
    char cur[128] = "";
    int cur_len = 0;
    snprintf(tlines[nt++], 48, "Chroot Alpine (/data) - Terminal Ready");

    const char *rows[4] = {
        "1234567890-",
        "qwertyuiop/",
        "asdfghjkl. ",
        "zxcvbnm"
    };

    while (1) {
        // Read PTY output
        char buf[512];
        ssize_t n;
        while ((n = read(master_fd, buf, sizeof(buf) - 1)) > 0) {
            for (ssize_t i = 0; i < n; i++) {
                char c = buf[i];
                if (c == '\r') continue;
                if (c == '\n') {
                    if (nt >= 28) { memmove(tlines[0], tlines[1], 27 * 48); nt = 27; }
                    snprintf(tlines[nt++], 48, "%.42s", cur);
                    cur_len = 0; cur[0] = 0;
                } else if (c >= 32 && c <= 126 && cur_len < 42) {
                    cur[cur_len++] = c;
                    cur[cur_len] = 0;
                }
            }
        }

        draw_header("Alpine Chroot Terminal (/data)");
        rect(16, 158, W - 32, 895, 0xFF020617);
        int y = 172;
        for (int i = 0; i < nt; i++) {
            draw_text(28, y, tlines[i], 0xFF4ADE80, 0, 2);
            y += 28;
        }
        draw_text(28, y, cur, 0xFFFFFFFF, 0, 2);

        // Draw touch keyboard
        int ky = 1070;
        for (int r_idx = 0; r_idx < 4; r_idx++) {
            int len = (int)strlen(rows[r_idx]);
            int kw = (W - 24) / (r_idx == 3 ? 10 : len);
            for (int c_idx = 0; c_idx < len; c_idx++) {
                char lbl[2] = { rows[r_idx][c_idx], 0 };
                Btn k = {12 + c_idx * kw, ky + r_idx * 95, kw - 4, 86, lbl, 0xFF1E293B};
                draw_btn(k);
            }
        }
        Btn b_sp   = {12 + 7 * ((W - 24)/10), ky + 3 * 95, 3 * ((W - 24)/10) - 4, 86, "SPC", 0xFF334155};
        Btn b_bksp = {12, ky + 4 * 95, 220, 95, "BKSP", 0xFF7F1D1D};
        Btn b_ent  = {240, ky + 4 * 95, 260, 95, "ENTER", 0xFF0369A1};
        Btn b_exit = {508, ky + 4 * 95, 200, 95, "EXIT", 0xFF334155};
        draw_btn(b_sp); draw_btn(b_bksp); draw_btn(b_ent); draw_btn(b_exit);
        flush_fb();

        int tx = 0, ty = 0, got = 0;
        for (int p = 0; p < 5; p++) {
            if (poll_tap(&tx, &ty)) { got = 1; break; }
            usleep(25000);
        }
        if (!got) continue;

        if (hit(b_exit, tx, ty)) {
            ssize_t w = write(master_fd, "exit\n", 5); (void)w;
            break;
        } else if (hit(b_ent, tx, ty)) {
            ssize_t w = write(master_fd, "\n", 1); (void)w;
        } else if (hit(b_bksp, tx, ty)) {
            ssize_t w = write(master_fd, "\x7f", 1); (void)w;
        } else if (hit(b_sp, tx, ty)) {
            ssize_t w = write(master_fd, " ", 1); (void)w;
        } else {
            for (int r_idx = 0; r_idx < 4; r_idx++) {
                int len = (int)strlen(rows[r_idx]);
                int kw = (W - 24) / (r_idx == 3 ? 10 : len);
                for (int c_idx = 0; c_idx < len; c_idx++) {
                    Btn k = {12 + c_idx * kw, ky + r_idx * 95, kw - 4, 86, "", 0};
                    if (hit(k, tx, ty)) {
                        char ch = rows[r_idx][c_idx];
                        ssize_t w = write(master_fd, &ch, 1); (void)w;
                    }
                }
            }
        }
    }
    close(master_fd);
    waitpid(pid, NULL, WNOHANG);
}

int main(void) {
    const char *devs[] = {"/dev/graphics/fb0", "/dev/fb0", NULL};
    for (int w = 0; w < 50 && fb_fd < 0; w++) {
        for (int i = 0; devs[i] && fb_fd < 0; i++) fb_fd = open(devs[i], O_RDWR);
        if (fb_fd < 0) usleep(100000);
    }
    if (fb_fd < 0) return 1;
    struct fb_fix_screeninfo finfo;
    ioctl(fb_fd, FBIOGET_FSCREENINFO, &finfo);
    ioctl(fb_fd, FBIOGET_VSCREENINFO, &vinfo);
    W = vinfo.xres ? vinfo.xres : 720;
    H = vinfo.yres ? vinfo.yres : 1600;
    STRIDE = finfo.line_length ? (finfo.line_length / 4) : W;
    size_t map_sz = finfo.smem_len ? finfo.smem_len : (size_t)W * H * 4;
    fbp = mmap(0, map_sz, PROT_READ | PROT_WRITE, MAP_SHARED, fb_fd, 0);
    if (fbp == MAP_FAILED) return 1;

    init_touch();

    int screen = 0;
    Btn b_find = {40, 580, W - 80, 115, "Find & Install ZIP", 0xFF0369A1};
    Btn b_chrt = {40, 725, W - 80, 115, "Chroot Terminal (Alpine)", 0xFF0F766E};
    Btn b_rebt = {40, 870, W - 80, 105, "Reboot System", 0xFF1E293B};
    Btn b_dl   = {40, 1005, W - 80, 105, "Reboot Download Mode", 0xFF1E293B};
    Btn b_ref  = {40, 1280, W - 80, 100, "Refresh ZIP List", 0xFF0369A1};
    Btn b_back = {40, 1410, W - 80, 100, "Back", 0xFF1E293B};

    while (1) {
        if (screen == 0) {
            draw_header("Alpine Linux for A127F Edition");
            rect(30, 164, W - 60, 385, 0xFF111C33);
            draw_text(50, 186, "Welcome to the Alpine Linux", 0xFFFFFFFF, 0, 2);
            draw_text(50, 224, "for A127F Edition (Setup)", 0xFF38BDF8, 0, 2);
            draw_text(50, 286, "1. Copy .zip to phone via USB:", 0xFFD1D5DB, 0, 2);
            draw_text(50, 324, "   192.168.77.1 -> /sdcard", 0xFF94A3B8, 0, 2);
            draw_text(50, 382, "2. Tap [Find & Install ZIP]", 0xFFD1D5DB, 0, 2);
            draw_text(50, 434, "   or [Chroot Terminal]", 0xFF4ADE80, 0, 2);
            draw_btn(b_find);
            draw_btn(b_chrt);
            draw_btn(b_rebt);
            draw_btn(b_dl);
            flush_fb();
        } else if (screen == 1) {
            scan_zips();
            draw_header("Select ZIP to Install");
            if (n_zips == 0) {
                draw_text(40, 200, "No .zip found in /sdcard or /tmp", 0xFFF87171, 0, 2);
            } else {
                for (int i = 0; i < n_zips && i < 8; i++) {
                    const char *bn = strrchr(zips[i], '/');
                    bn = bn ? bn + 1 : zips[i];
                    Btn bz = {40, 168 + i * 125, W - 80, 105, bn, 0xFF1E293B};
                    draw_btn(bz);
                }
            }
            draw_btn(b_ref);
            draw_btn(b_back);
            flush_fb();
        }

        int tx = 0, ty = 0;
        while (!poll_tap(&tx, &ty)) usleep(30000);

        if (screen == 0) {
            if (hit(b_find, tx, ty)) screen = 1;
            else if (hit(b_chrt, tx, ty)) run_chroot_terminal();
            else if (hit(b_rebt, tx, ty)) { sync(); int r = system("reboot -f"); (void)r; }
            else if (hit(b_dl, tx, ty)) { sync(); int r = system("reboot download"); (void)r; }
        } else if (screen == 1) {
            if (hit(b_back, tx, ty)) screen = 0;
            else if (hit(b_ref, tx, ty)) continue;
            else {
                for (int i = 0; i < n_zips && i < 8; i++) {
                    Btn bz = {40, 168 + i * 125, W - 80, 105, "", 0};
                    if (hit(bz, tx, ty)) {
                        run_zip_install(zips[i]);
                        screen = 2;
                        break;
                    }
                }
            }
        } else if (screen == 2) {
            Btn b_reb = {40, 1290, W - 80, 110, "Reboot System", 0xFF0369A1};
            Btn b_bak = {40, 1430, W - 80, 110, "Back to Menu", 0xFF1E293B};
            if (hit(b_reb, tx, ty)) { sync(); int r = system("reboot -f"); (void)r; }
            else if (hit(b_bak, tx, ty)) screen = 0;
        }
    }
    return 0;
}
