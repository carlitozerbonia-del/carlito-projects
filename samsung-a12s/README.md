# Samsung Galaxy A12s (`SM-A127F`) — Carlito Linux / Ubuntu

Custom Linux & Ubuntu setup for the **Samsung Galaxy A12s (`SM-A127F`, `aarch64`)**.

## Key Features
- **Kernel:** `4.19.325-varifocal` (`aarch64`)
- **Landscape Display (`1600×720`):** Xorg `dummy_drv.so` (`/etc/X11/xorg.conf.d/10-dummy.conf`) paired with `/usr/local/bin/fb-rotator`
- **Touchscreen:** `systemd-udevd --daemon` for `sec_touchscreen` (`/dev/input/event3`)
- **Extra Storage:** `mmcblk0p31` (`super`, 12 GB) formatted as `ext4` and mounted at `/home/carlito/storage`
- **Custom C Tools Included:**
  - `carlito_bootanim.c`
  - `carlito_fb_wdt.c`
  - `carlito_fbcon.c`
  - `carlito_recovery.c`
  - `carlito-startup.wav`
