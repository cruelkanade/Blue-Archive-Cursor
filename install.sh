#!/usr/bin/env bash
set -euo pipefail
src="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
app="$HOME/Apps/KuroCursor"
[[ "$EUID" != 0 ]] || { echo 'Run as your normal desktop user, not sudo.'; exit 1; }
PYTHON=/usr/bin/python3
if ! "$PYTHON" -c 'import tkinter; from PIL import Image; assert hasattr(Image,"Resampling") or hasattr(Image,"NEAREST")' 2>/dev/null; then
  echo 'Missing Ubuntu packages: python3-tk and/or python3-pil.'
  read -r -p 'Install only these dependencies with apt? [y/N] ' ans
  if [[ "$ans" == [yY] || "$ans" == [yY][eE][sS] ]]; then
    sudo apt update
    sudo apt install -y python3-tk python3-pil
  else
    echo 'Nothing installed. Re-run install.sh after installing dependencies.'; exit 1
  fi
fi
command -v gsettings >/dev/null || { echo 'GNOME gsettings is required.'; exit 1; }
gsettings list-keys org.gnome.desktop.interface | grep -Fxq cursor-theme || { echo 'GNOME desktop schema is missing.'; exit 1; }
mkdir -p "$HOME/Apps" "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.icons"
if [[ "$src" != "$app" ]]; then
  if [[ -e "$app" && ! -f "$app/.kurocursor-app" ]]; then echo "Refusing to overwrite unmanaged directory: $app"; exit 1; fi
  mkdir -p "$app"
  cp -a "$src/app.py" "$src/ui.py" "$src/cursor_formats.py" "$src/theme_store.py" "$src/install.sh" "$src/uninstall.sh" "$src/README.md" "$src/test_kurocursor.py" "$src/test_gui.py" "$src/test_popups.py" "$src/test_fixtures.py" "$src/snap_bridge.py" "$src/kurocursor" "$src/README.zh-CN.md" "$src/NOTICE.md" "$src/CHANGELOG.md" "$app/"
  if [[ -d "$src/examples" ]]; then cp -a "$src/examples" "$app/"; fi
  if [[ -d "$src/docs" ]]; then cp -a "$src/docs" "$app/"; fi
fi
touch "$app/.kurocursor-app"
for theme in "$app"/examples/themes/*; do
  [[ -d "$theme/cursors" ]] || continue
  name="$(basename -- "$theme")"
  if [[ ! -e "$HOME/.icons/$name" && ! -e "${XDG_DATA_HOME:-$HOME/.local/share}/icons/$name" && ! -e "/usr/share/icons/$name" ]]; then
    cp -a "$theme" "$HOME/.icons/$name"
  fi
done
# The same launcher works from the source tree and after installation.
install -m 755 "$app/kurocursor" "$HOME/.local/bin/kurocursor"
cat > "$HOME/.local/share/applications/kurocursor.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=KuroCursor
Comment=Customize individual mouse cursors
Exec="$HOME/.local/bin/kurocursor"
Icon=preferences-desktop-mouse
Terminal=false
Categories=Settings;DesktopSettings;
StartupNotify=true
EOF
chmod 644 "$HOME/.local/share/applications/kurocursor.desktop"
echo "Installed: $app"
echo 'Open KuroCursor from the application menu, or run:'
echo '  kurocursor'
if ! command -v kurocursor >/dev/null; then
  echo 'If this terminal has not loaded ~/.local/bin, run:'
  echo '  export PATH="$HOME/.local/bin:$PATH"'
  echo 'Or run ~/.local/bin/kurocursor directly.'
fi
if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" && "${1:-}" != --no-launch ]]; then
  nohup "$HOME/.local/bin/kurocursor" >"${TMPDIR:-/tmp}/kurocursor-${UID}.log" 2>&1 &
fi
