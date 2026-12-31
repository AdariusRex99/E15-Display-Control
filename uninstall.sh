#!/usr/bin/env bash
set -eu
app="$HOME/.local/share/e15-control"
[[ -f "$app/.fresh-152" && "$(cat "$app/.fresh-152")" == "$(id -un)" ]] || { echo 'No matching installation found.'; exit 1; }
exec 9>"$app/lock"
flock -n 9 || { echo 'Close E15 Display Control first.'; exit 1; }
sudo systemctl disable --now e15-sleep.service msi-e15.service
sudo rm -f /etc/systemd/system/{msi-e15,e15-sleep}.service /etc/udev/rules.d/72-e15-display.rules
sudo systemctl daemon-reload
sudo udevadm control --reload-rules
rm -f "$HOME/.local/share/applications/e15-control.desktop"
save=$(mktemp -d "$HOME/e15-backup-XXXXXXXX")
mv "$app" "$save/"
echo "Backup including videos: $save. USB permissions will reset on reboot."
