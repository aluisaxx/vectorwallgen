# VectorWallGen // STUDIO v12.0

Procedural 5K/8K wallpaper studio for Linux — 48 SVG engines, 24 curated palettes + custom RGB builder, multi-monitor splitting, Wayland/X11 integration, systemd diurnal automation, and interactive HTML5 live scenes.

## What's New in v12.0

- **Modern 2026 Studio UI:** Segmented navigation tabs (*Studio*, *Composition*, *Automation*), vector rounded cards, hover tooltips, starred Favorites, 12 curated starter presets, and interactive A/B split-view comparison against previous renders.
- **Wayland & X11 Wallpaper Engine:** Automatic detection and native wallpaper setting for GNOME, KDE Plasma (X11 & Wayland), Hyprland (`hyprctl hyprpaper`), Sway (`swww` / `swaybg`), and X11 (`feh`).
- **Systemd Diurnal Daemon:** One-click installation/removal of `vectorwallgen-auto.timer` (`systemd --user`) to automatically shift palettes across the day (`sol` → `midsol` → `midluna` → `luna`).
- **Multi-Monitor Span & Custom Signature:** Slice panoramic renders into 2× or 3× seamless monitor wallpapers and stamp your own studio signature into the HUD footer.
- **Dynamic Auto-Fitting HUD:** Automatic bounding-box sizing for all telemetry widgets and corner labels at any resolution.
- **CLI Diagnostics & Completions:** `--check`, `--version`, `man vectorwallgen`, and Bash/Zsh tab completion.

## Install & Quick Start

```bash
chmod +x install.sh
./install.sh
```

## Credits

Built in collaboration with Google Gemini. tbh ai made it completely
