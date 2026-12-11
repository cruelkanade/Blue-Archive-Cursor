#!/usr/bin/env bash
set -euo pipefail
app="$HOME/Apps/KuroCursor"
[[ "$EUID" != 0 ]] || exit 1
if [[ -f "$app/.kurocursor-app" ]]; then rm -rf -- "$app"; fi
rm -f -- "$HOME/.local/bin/kurocursor" "$HOME/.local/share/applications/kurocursor.desktop"
echo 'Application removed. Your themes, saved schemes, imported cursor files and GNOME settings have been preserved.'
echo 'To restore GNOME defaults:'
echo '  gsettings reset org.gnome.desktop.interface cursor-theme'
echo '  gsettings reset org.gnome.desktop.interface cursor-size'
