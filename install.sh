#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
user=$(id -un)
app="$HOME/.local/share/e15-control"
units=/etc/systemd/system
rule=/etc/udev/rules.d/72-e15-display.rules
desktop="$HOME/.local/share/applications/e15-control.desktop"
[[ $EUID != 0 && $user =~ ^[a-zA-Z_][a-zA-Z0-9_-]*$ && $HOME == "/home/$user" ]] || { echo 'Run as a regular user with a home directory under /home.'; exit 1; }
for f in "$app" "$desktop" "$rule" "$units"/{msi-e15,e15-sleep}.service{,.d}; do
    if [[ -e $f || -L $f ]]; then echo "Already exists: $f. No changes made."; exit 1; fi
done
sudo pacman -S --needed python tk python-pyusb libusb python-pillow python-cryptography python-yaml ffmpeg curl usbutils
lsusb -d 33c3:0e02 || { echo 'E15 (33c3:0e02) not detected. Check the USB connection.'; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL --proto '=https' https://raw.githubusercontent.com/hevnsnt/artinchip-linux/f483d9a71a8eea152aa601062acf078516940342/tinyscreen.py -o "$tmp/tinyscreen.py"
echo "f57193835283413064ad9e7f1c70546bd7b6f5215dcaa756a4d05ffeae20abcc  $tmp/tinyscreen.py" | sha256sum -c -
python -B -c "import control,light,usb.core,cryptography,yaml,PIL"
python "$tmp/tinyscreen.py" --help >/dev/null
sed "s|@APP@|$app|g;s|@USER@|$user|g" msi-e15.service.in > "$tmp/msi-e15.service"
echo "SUBSYSTEM==\"usb\", ENV{DEVTYPE}==\"usb_device\", ATTR{idVendor}==\"33c3\", ATTR{idProduct}==\"0e02\", OWNER=\"$user\", MODE=\"0600\"" > "$tmp/rule"
mkdir -p "$app/videos/active"
install -m644 control.py player.py light.py "$tmp/tinyscreen.py" "$app/"
python -B -c 'import control;control.install()'
echo "$user" > "$app/.fresh-152"
sudo install -m644 "$tmp/rule" "$rule"
sudo install -m644 "$tmp/msi-e15.service" e15-sleep.service "$units/"
sudo udevadm control --reload-rules
sudo udevadm trigger --action=add --subsystem-match=usb --attr-match=idVendor=33c3 --attr-match=idProduct=0e02
sudo udevadm settle
sudo systemctl daemon-reload
sudo systemctl enable msi-e15.service e15-sleep.service
echo 'Open E15 Display Control from the applications menu and select a video.'
