# Samsung Galaxy Tab 3 8.0 (`SM-T310`) — Carlito Kernel & Arch Linux

Custom mainline Linux kernel and `param.bin` artwork for the **Samsung Galaxy Tab 3 8.0 (`SM-T310`, `armv7l`)**.

## Key Features
- **Kernel:** Custom mainline `7.1.1-carlito-kernel`
- **Console Theme:** Blue boot text on a red theme (`drivers/tty/vt/vt.c`) with custom Tux (`logo_linux_clut224.ppm`)
- **Boot Config:** `CONFIG_CMDLINE_FORCE=y`, `CONFIG_MAGIC_SYSRQ=y`, `/usr/lib/modules/7.1.1-carlito-kernel`
- **OS:** Arch Linux ARM (`172.16.42.1` over USB RNDIS)
- **Custom `param.bin` Screens Included:**
  - `t310_param_logo.jpg`
  - `t310_param_download.jpg`
  - `t310_param_warning.jpg`
