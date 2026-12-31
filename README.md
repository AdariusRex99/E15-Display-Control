# E15 Display Control

Play local videos on the **MSI MEG CORELIQUID E15 360** display under Linux. Preview the crop, choose a frame rate and click **Apply**. Close the window and the video keeps looping.

**1.5.2 English preview** · CachyOS · KDE Plasma · USB `33c3:0e02` · 2240 × 1080

[![Download ZIP for CachyOS](download.svg)](https://github.com/AdariusRex99/E15-Display-Control/archive/refs/heads/main.zip)

## Quick install on CachyOS

**Fresh installations only.** Keep existing installations in place. The new installer and sleep integration still need testing on physical hardware.

1. Click **Download ZIP** above and save `E15-Display-Control-main.zip` in `~/Downloads`. Leave it zipped.
2. Copy the entire line below into your terminal and press Enter. It extracts the ZIP and runs [install.sh](install.sh). Review the script first. Run as your regular user and approve the package and system changes when prompted.

```bash
cd ~/Downloads && mkdir E15-Setup && python3 -m zipfile -e E15-Display-Control-main.zip E15-Setup && bash E15-Setup/E15-Display-Control-main/install.sh
```

3. Open **E15 Display Control** from the applications menu. Click **Select video**, choose a local file and click **Apply**. Approve the service restart if prompted.

The command requires Python 3 and stops if `~/Downloads/E15-Setup` already exists. If you extracted the archive yourself, open a terminal in the folder containing `install.sh` and run `bash install.sh` instead. Keep the folder for [uninstallation](#uninstall).

**Requirements** · One E15, a single-user PC with systemd, a graphical authorization agent, sudo, internet access and a standard home directory under `/home` available at boot.

## Controls

| Control | What it does |
| --- | --- |
| Crop | Top or Bottom keeps that edge visible. Center trims equally. Wider sources are centered horizontally. |
| FPS | Choose 24, 30, 45 or 60 fps. New selections default to 30. Actual playback depends on CPU, USB and video complexity. |
| Brightness | Adjust video brightness live from 1 to 100%. The last setting persists across reboots. This leaves the panel backlight unchanged. |
| Previous video | Swap the current and previous copies. Select the original again to change crop or frame rate. |

The app controls the display only. It leaves the pump, fans and firmware alone.

## How it works

FFmpeg creates an H.264 playback copy when needed. Compatible MP4 files can be copied directly. The original stays untouched. The player reads the frame rate with ffprobe and uses TinyScreen and FFmpeg for CPU playback. The brightness slider scales RGB values before JPEG compression and USB transfer. Audio is muted. Try 24 or 30 fps if playback stutters.

The installer uses pacman for Python, Tk, PyUSB, libusb, Pillow, cryptography, PyYAML, FFmpeg, curl and usbutils. It downloads [tinyscreen.py](https://github.com/hevnsnt/artinchip-linux/blob/f483d9a71a8eea152aa601062acf078516940342/tinyscreen.py) separately and verifies its SHA-256 checksum.

| Location | Contents |
| --- | --- |
| `~/.local/share/e15-control/` | App, driver and saved brightness |
| `~/.local/share/e15-control/videos/active/` | current.mp4 and, after a second selection, previous.mp4 |
| `~/.local/share/applications/e15-control.desktop` | Menu shortcut |
| `/etc/udev/rules.d/72-e15-display.rules` | USB access for the installing account |
| `/etc/systemd/system/` | msi-e15.service and e15-sleep.service |

The player runs as the installing user. The services start playback at boot, request a black frame before sleep or shutdown and restart playback on wake. Videos may be visible before login and while the screen is locked.

## Troubleshooting

After applying a video, check the USB ID and service logs.

```bash
lsusb -d 33c3:0e02
systemctl status msi-e15.service --no-pager
journalctl -u msi-e15.service -b -n 25 --no-pager
```

If USB access is denied, reboot once. Avoid running multiple TinyScreen instances. Remove personal paths and serial numbers before posting logs publicly.

## Uninstall

Close the app and run this command from the extracted project folder.

```bash
bash uninstall.sh
```

The script removes the services, USB rule and shortcut. It moves the app directory and videos to a backup in your home directory. Installed system packages remain available.

## Tested on real hardware

Version **1.5.1** played the selected video reliably on the system below. We observed no playback or display control failures during these tests.

| Component | Test system |
| --- | --- |
| Display | MSI MEG CORELIQUID E15 360 · 2240 × 1080 · USB `33c3:0e02` |
| OS | CachyOS x86_64 · Linux 7.4.0-6-cachyos |
| Desktop | KDE Plasma 6.8.4 · Wayland |
| Motherboard | ASUS ROG Crosshair X870E Hero BTF |
| CPU and memory | AMD Ryzen 7 9800X3D · 32 GB DDR5 |
| GPU | ASUS ROG Astral GeForce RTX 5090 OC BTF |

| Action | Observed behavior |
| --- | --- |
| Power on or restart the PC | The selected video started automatically without opening the app. |
| Put the PC to sleep | The display went black and stayed dark during sleep. |
| Wake the PC | Video playback resumed automatically. |
| Shut down the PC | The display went black and stayed dark. |
| Adjust brightness during playback | The image changed immediately. The setting persisted after a restart. |

The display receives a black frame before sleep and shutdown. We did not measure whether the panel powered off electrically.

**Version 1.5.2** introduces a new installer and sleep integration. The results above cover the original 1.5.1 setup. A fresh 1.5.2 installation still needs an end-to-end hardware test.

## Test without hardware

With the dependencies installed, run `python test_local.py`. The test generates a local video, checks first use, frame rates, swapping and brightness, and skips systemd and USB access.

## Credits

Independent community project, unaffiliated with MSI. Thanks to [hevnsnt/artinchip-linux](https://github.com/hevnsnt/artinchip-linux) for the display driver, and to FFmpeg and Pillow. External components retain their own licenses. No videos are bundled.
