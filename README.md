# Carlito Projects

Master repository containing custom OS builds, kernels, handheld drivers, and desktop utilities by **Carlito** (`carlitozerbonia-del`).

## Projects
- **[`r36s-ubuntu/`](./r36s-ubuntu/)** — **Carlito R36S Ubuntu 24.04 ARM64** (also standalone at [`carlitozerbonia-del/carlito-r36s-ubuntu`](https://github.com/carlitozerbonia-del/carlito-r36s-ubuntu)): Custom mainline `6.12.114-r36s-ubuntu` kernel, Panfrost Mali-G31 GPU, XFCE / MATE / stripped-down GNOME (`<500 MB`), `r36s-gamepad-mouse.py` analog stick & D-pad driver, USB-C OTG debug gadget (`172.16.42.1`), 1 GB ZRAM + 2 GB swapfile, and custom Carlito artwork.
- **[`samsung-a12s/`](./samsung-a12s/)** — **Samsung Galaxy A12s (`SM-A127F`)**: Custom Linux/Ubuntu `4.19.325` setup with `1600x720` landscape display (`dummy_drv.so` + `fb-rotator`), `sec_touchscreen` udev fix, `super` (12 GB) `ext4` storage mount, custom C boot/recovery/fbcon tools (`carlito_bootanim.c`, `carlito_fb_wdt.c`, `carlito_fbcon.c`, `carlito_recovery.c`), and CarlitoOS startup audio.
- **[`samsung-t310/`](./samsung-t310/)** — **Samsung Galaxy Tab 3 8.0 (`SM-T310`)**: Custom mainline `7.1.1-carlito-kernel` (blue boot text on red theme, custom Tux, `CONFIG_CMDLINE_FORCE=y`), Arch Linux ARM, and custom `param.bin` boot/download/warning screens.
- **[`carlito-pc/`](./carlito-pc/)** — **CarlitoPC**: Python remote input, keyboard bridge (`CarlitoKeyboardBridge.py`, `thinclient_kbd.py`, `s6_kbd_forwarder.py`), and screen extend utilities.
- **[`joycon-mouse/`](./joycon-mouse/)** — **JoyCon Mouse**: Launcher and utilities for using controllers as a desktop mouse.
