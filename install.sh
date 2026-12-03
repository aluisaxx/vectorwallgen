#!/usr/bin/env bash
set -euo pipefail

APP_ID="vectorwallgen"
APP_NAME="VectorWallGen"
APP_VERSION="17.1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

INSTALL_DIR="$HOME/.local/share/$APP_ID"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/scalable/apps"
MAN_DIR="$HOME/.local/share/man/man1"
BASH_COMP_DIR="$HOME/.local/share/bash-completion/completions"
ZSH_COMP_DIR="$HOME/.local/share/zsh/site-functions"
SYSTEMD_USER_DIR="$HOME/.config/systemd/user"
WALL_DIR="$HOME/.Pictures/Wallpapers"
CONFIG_DIR="$HOME/.config/$APP_ID"
LEGACY_APP_ID="ultimatum-studio"

detect_and_install_deps() {
    echo "[1/6] Detecting Linux distribution and installing dependencies..."
    local distro_id="unknown"
    local distro_like=""
    if [[ -f /etc/os-release ]]; then
        # shellcheck disable=SC1091
        source /etc/os-release
        distro_id="${ID:-unknown}"
        distro_like="${ID_LIKE:-}"
    fi
    echo "      Detected: ${PRETTY_NAME:-$distro_id}"

    local install_cmd=""
    if command -v pacman >/dev/null 2>&1 || [[ "$distro_id" == "arch" || "$distro_like" == *"arch"* ]]; then
        install_cmd="sudo pacman -S --needed --noconfirm python tk librsvg python-numpy python-pillow"
    elif command -v apt-get >/dev/null 2>&1 || [[ "$distro_id" == "debian" || "$distro_id" == "ubuntu" || "$distro_like" == *"debian"* || "$distro_like" == *"ubuntu"* ]]; then
        install_cmd="sudo apt-get update && sudo apt-get install -y python3 python3-tk librsvg2-bin python3-numpy python3-pil python3-pil.imagetk"
    elif command -v dnf >/dev/null 2>&1 || [[ "$distro_id" == "fedora" || "$distro_like" == *"fedora"* ]]; then
        install_cmd="sudo dnf install -y python3 python3-tkinter librsvg2-tools python3-numpy python3-pillow"
    elif command -v zypper >/dev/null 2>&1 || [[ "$distro_id" == *"suse"* ]]; then
        install_cmd="sudo zypper install -y python3 python3-tk rsvg-convert python3-numpy python3-Pillow"
    elif command -v xbps-install >/dev/null 2>&1 || [[ "$distro_id" == "void" ]]; then
        install_cmd="sudo xbps-install -Sy python3 python3-tkinter librsvg python3-numpy python3-Pillow"
    elif command -v apk >/dev/null 2>&1 || [[ "$distro_id" == "alpine" ]]; then
        install_cmd="sudo apk add --no-cache python3 py3-tkinter librsvg py3-numpy py3-pillow"
    fi

    if [[ -n "$install_cmd" ]]; then
        echo "      Install command for your distro:"
        echo "      $install_cmd"
        read -r -p "      Install required + optional libraries now? [Y/n]: " ans
        if [[ -z "$ans" || "${ans,,}" == "t" || "${ans,,}" == "tak" || "${ans,,}" == "y" || "${ans,,}" == "yes" ]]; then
            eval "$install_cmd" || echo "[WARN] Some packages failed to install - the app will fall back to stdlib."
        else
            echo "      Skipping system package install."
        fi
    else
        echo "[WARN] Unknown package manager. Ensure you have: python3, python3-tk, rsvg-convert."
    fi
}

refresh_desktop_db() {
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
    fi
    if command -v mandb >/dev/null 2>&1; then
        mandb -q "$HOME/.local/share/man" >/dev/null 2>&1 || true
    fi
}

uninstall_app() {
    echo "========================================================================"
    echo "  Uninstall: $APP_NAME"
    echo "========================================================================"
    if command -v systemctl >/dev/null 2>&1; then
        systemctl --user disable --now "$APP_ID-auto.timer" >/dev/null 2>&1 || true
    fi
    rm -f "$SYSTEMD_USER_DIR/$APP_ID-auto.service" "$SYSTEMD_USER_DIR/$APP_ID-auto.timer"
    rm -rf "$INSTALL_DIR" "$CONFIG_DIR"
    rm -f "$BIN_DIR/$APP_ID" "$BIN_DIR/$APP_ID-cli"
    rm -rf "$HOME/.local/share/$LEGACY_APP_ID" "$HOME/.config/$LEGACY_APP_ID"
    rm -f "$BIN_DIR/$LEGACY_APP_ID" "$BIN_DIR/ultimatum-cli" "$APPS_DIR/$LEGACY_APP_ID.desktop" "$ICON_DIR/$LEGACY_APP_ID.svg"
    rm -f "$APPS_DIR/$APP_ID.desktop" "$ICON_DIR/$APP_ID.svg"
    rm -f "$MAN_DIR/$APP_ID.1" "$BASH_COMP_DIR/$APP_ID" "$ZSH_COMP_DIR/_$APP_ID"
    refresh_desktop_db
    echo "[OK] Removed application, systemd units, completions, manpage, icon, and menu entry."
    if [[ -d "$WALL_DIR" ]]; then
        read -r -p "Also delete generated wallpapers from $WALL_DIR? [y/N]: " del_walls
        if [[ "${del_walls,,}" == "t" || "${del_walls,,}" == "tak" || "${del_walls,,}" == "y" || "${del_walls,,}" == "yes" ]]; then
            rm -rf "$WALL_DIR"
            echo "[OK] Removed wallpaper directory: $WALL_DIR"
        else
            echo "[INFO] Kept wallpaper directory: $WALL_DIR"
        fi
    fi
    echo "========================================================================"
    echo "  Uninstall complete."
    echo "========================================================================"
}

install_app() {
    echo "========================================================================"
    echo "  Install: $APP_NAME v$APP_VERSION"
    echo "========================================================================"

    if [[ ! -f "$SCRIPT_DIR/ultimatum_studio.py" ]]; then
        echo "[ERROR] Could not find 'ultimatum_studio.py' next to install.sh"
        echo "        Expected: $SCRIPT_DIR/ultimatum_studio.py"
        exit 1
    fi

    detect_and_install_deps

    echo "[2/6] Copying application to $INSTALL_DIR..."
    mkdir -p "$INSTALL_DIR" "$BIN_DIR" "$APPS_DIR" "$ICON_DIR" "$MAN_DIR" "$BASH_COMP_DIR" "$ZSH_COMP_DIR"
    mkdir -p "$WALL_DIR/html" "$WALL_DIR/png" "$WALL_DIR/svg"
        # 0. Wykrywanie istniejacej instalacji i usuwanie duplikatow .desktop
    INSTALLED_VER=""
    if [[ -f "$INSTALL_DIR/vwg/__init__.py" ]]; then
        INSTALLED_VER=$(grep -E '^APP_VERSION' "$INSTALL_DIR/vwg/__init__.py" | cut -d'"' -f2 || true)
    elif [[ -f "$INSTALL_DIR/ultimatum_studio.py" ]]; then
        INSTALLED_VER=$(grep -E 'APP_VERSION|STUDIO v' "$INSTALL_DIR/ultimatum_studio.py" | head -n1 | grep -oE '[0-9]+\.[0-9]+' || echo "legacy")
    fi

    if [[ -n "$INSTALLED_VER" ]]; then
        echo "[INFO] Wykryto istniejącą instalację VectorWallGen (v$INSTALLED_VER) -> aktualizacja do v$APP_VERSION..."
    else
        echo "[INFO] Brak poprzedniej instalacji -> czysta instalacja VectorWallGen v$APP_VERSION..."
    fi

    # Usun ewentualne stare/duplikujace sie pliki .desktop po poprzednich nazwach projektu
    for old_desk in \
        "$HOME/.local/share/applications/sol-luna-studio.desktop" \
        "$HOME/.local/share/applications/ultimatum-studio.desktop" \
        "$HOME/.local/share/applications/ultimatum_studio.desktop" \
        "$HOME/.local/share/applications/VectorWallGen.desktop"; do
        if [[ -f "$old_desk" ]]; then
            rm -f "$old_desk"
        fi
    done

    cp "$SCRIPT_DIR/ultimatum_studio.py" "$INSTALL_DIR/ultimatum_studio.py"
    rm -rf "$INSTALL_DIR/vwg"
    if [[ -d "$SCRIPT_DIR/vwg" ]]; then
        cp -r "$SCRIPT_DIR/vwg" "$INSTALL_DIR/vwg"
    fi
    chmod +x "$INSTALL_DIR/ultimatum_studio.py"

    echo "[3/6] Creating terminal commands in $BIN_DIR..."
    cat > "$BIN_DIR/$APP_ID" <<EOF
#!/usr/bin/env bash
exec python3 "$INSTALL_DIR/ultimatum_studio.py" "\$@"
EOF
    chmod +x "$BIN_DIR/$APP_ID"

    cat > "$BIN_DIR/$APP_ID-cli" <<EOF
#!/usr/bin/env bash
exec python3 "$INSTALL_DIR/ultimatum_studio.py" --cli "\$@"
EOF
    chmod +x "$BIN_DIR/$APP_ID-cli"

    echo "[4/6] Installing Bash/Zsh completions and manpage..."
    cat > "$BASH_COMP_DIR/$APP_ID" <<'COMPEOF'
_vectorwallgen_complete() {
    local cur prev opts engines palettes syms moods langs
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    opts="--cli --auto-wallpaper --type --mode --symmetry --mood --width --height --seed --out --gpx --split --signature --monitors --pair --pair-stop --no-svg --no-html --live --timelapse --live-play --live-stop --live-seconds --live-fps --live-audio --sim-look --scene --weather --palette-from --lang --check --version --help"
    engines="map city world astro circuit abyss orbital quantum mycelium gravity chrono seismo cybernet biolume cymatics topo_classic vortex attractor penrose reaction voronoi flowfield boids lsystem bauhaus ukiyoe opart stained maze spirograph plasma ridge phyllotaxis origami caustics diffraction lorenz3d klein3d iso3d dla lenia escher pulsar girih hilbert lensing engraving julia metatron turbine brutalism magnetosphere sonar feynman kepler_orrery lissajous spiro_guilloche moire hyperbolic torus_knot mobius icosahedron celtic_knot astrolabe_pro cyber_circuit smith_chart physarum fluid galaxy aurora truchet circle_pack dunes field_lines ripple retrowave erosion crystal magnetic ants lightning growth canopy"
    palettes="auto all curated all-24 sol midsol midluna luna eclipse blueprint phosphor mars cyberpunk amber arctic volcanic sakura monochrome parchment noir nordic terracotta bauhaus sumie biolume solarized lavender emerald"
    syms="none mirror-x mirror-y quad kaleido-6 kaleido-8 tile-2x2"
    moods="neutral golden nocturne aurora blueprint"
    langs="pl en"

    case "$prev" in
        --type) COMPREPLY=( $(compgen -W "$engines" -- "$cur") ); return 0 ;;
        --mode) COMPREPLY=( $(compgen -W "$palettes" -- "$cur") ); return 0 ;;
        --symmetry) COMPREPLY=( $(compgen -W "$syms" -- "$cur") ); return 0 ;;
        --mood) COMPREPLY=( $(compgen -W "$moods" -- "$cur") ); return 0 ;;
        --lang) COMPREPLY=( $(compgen -W "$langs" -- "$cur") ); return 0 ;;
        --split) COMPREPLY=( $(compgen -W "1 2 3" -- "$cur") ); return 0 ;;
        --timelapse) COMPREPLY=( $(compgen -W "mp4 gif" -- "$cur") ); return 0 ;;
        --sim-look) COMPREPLY=( $(compgen -W "auto pattern hybrid simulation" -- "$cur") ); return 0 ;;
        --out|--gpx|--live-play|--palette-from) COMPREPLY=( $(compgen -f -- "$cur") ); return 0 ;;
    esac
    COMPREPLY=( $(compgen -W "$opts" -- "$cur") )
}
complete -F _vectorwallgen_complete vectorwallgen vectorwallgen-cli
COMPEOF

    cat > "$ZSH_COMP_DIR/_$APP_ID" <<'ZSHEOF'
#compdef vectorwallgen vectorwallgen-cli
_arguments \
  '--cli[Run interactive text-mode CLI]' \
  '--auto-wallpaper[Generate and set desktop wallpaper]' \
  '--type[Generative engine]:engine:(map city world astro circuit abyss orbital quantum mycelium gravity chrono seismo cybernet biolume cymatics topo_classic vortex attractor penrose reaction voronoi flowfield boids lsystem bauhaus ukiyoe opart stained maze spirograph plasma ridge phyllotaxis origami caustics diffraction lorenz3d klein3d iso3d dla lenia escher pulsar girih hilbert lensing engraving julia metatron turbine brutalism magnetosphere sonar feynman kepler_orrery lissajous spiro_guilloche moire hyperbolic torus_knot mobius icosahedron celtic_knot astrolabe_pro cyber_circuit smith_chart physarum fluid galaxy aurora truchet circle_pack dunes field_lines ripple retrowave erosion crystal magnetic ants lightning growth canopy)' \
  '--mode[Color palette]:palette:(auto all curated all-24 sol midsol midluna luna eclipse blueprint phosphor mars cyberpunk amber arctic volcanic sakura monochrome parchment noir nordic terracotta bauhaus sumie biolume solarized lavender emerald)' \
  '--symmetry[Symmetry mode]:symmetry:(none mirror-x mirror-y quad kaleido-6 kaleido-8 tile-2x2)' \
  '--mood[Atmospheric mood]:mood:(neutral golden nocturne aurora blueprint)' \
  '--width[Image width]:width:' \
  '--height[Image height]:height:' \
  '--seed[Random seed]:seed:' \
  '--out[Output directory]:dir:_files -/' \
  '--gpx[Optional GPX track]:file:_files -g "*.gpx"' \
  '--split[Multi-monitor split columns]:cols:(1 2 3)' \
  '--signature[Custom HUD footer signature]:text:' \
  '--monitors[Detect the monitor layout and render one continuous span]' \
  '--pair[Render a light and a dark version that follow the system theme]' \
  '--pair-stop[Stop following the system theme]' \
  '--no-svg[Delete source SVG file]' \
  '--no-html[Skip HTML5 live wallpaper]' \
  '--live[Render a seamless video loop and play it as the wallpaper]' \
  '--timelapse[Also export a time-lapse of the simulation drive]:format:(mp4 gif)' \
  '--live-play[Play a loop video as the wallpaper]:video:_files -g "*.(mp4|gif)"' \
  '--live-stop[Stop the live wallpaper]' \
  '--live-seconds[Loop length in seconds]:seconds:' \
  '--live-fps[Loop frame rate]:fps:' \
  '--live-audio[The live wallpaper reacts to music]' \
  '--sim-look[How the simulation moves the picture]:look:(auto pattern hybrid simulation)' \
  '--scene[Pick engine, palette and mood from the time, season and weather]' \
  '--weather[Location for --scene weather]:lat,lon:' \
  '--palette-from[Build the palette from a photo]:image:_files -g "*.(png|jpg|jpeg|webp)"' \
  '--lang[Language]:lang:(pl en)' \
  '--check[Check environment dependencies]' \
  '--version[Show version]' \
  '--help[Show help]'
ZSHEOF

    cat > "$MAN_DIR/$APP_ID.1" <<EOF
.TH VECTORWALLGEN 1 "December 2026" "VectorWallGen v$APP_VERSION" "User Commands"
.SH NAME
vectorwallgen \- 5K procedural vector and live HTML5 wallpaper generator for Linux
.SH SYNOPSIS
.B vectorwallgen
[\fIOPTIONS\fR]
.SH DESCRIPTION
VectorWallGen renders high-resolution 5K/8K vector scenes across 82 scientific and generative art engines, 24 curated palettes, multi-monitor splits, and interactive HTML5 live wallpapers.
.SH OPTIONS
.TP
.BR \-\-cli
Run in interactive terminal mode.
.TP
.BR \-\-auto\-wallpaper
Render headless and apply wallpaper to GNOME, KDE Plasma, Sway, Hyprland, or X11.
.TP
.BR \-\-type " " \fIENGINE\fR
Select one of 48 simulation or art engines (default: map).
.TP
.BR \-\-mode " " \fIPALETTE\fR
Select palette name, \fIauto\fR, \fIall\fR, \fIcurated\fR, or \fIall-24\fR.
.TP
.BR \-\-split " " \fI1|2|3\fR
Split panoramic output into 1, 2, or 3 monitor crops.
.TP
.BR \-\-monitors
Detect the monitor layout, render one continuous panorama at its size and give every monitor its own slice.
.TP
.BR \-\-pair
With \-\-auto\-wallpaper: render a light and a dark version and switch between them with the system colour scheme.
.TP
.BR \-\-pair\-stop
Stop following the colour scheme.
.TP
.BR \-\-live
With \-\-auto\-wallpaper: render a seamless video loop and play it as an animated wallpaper (mpvpaper, swww or xwinwrap + mpv).
.TP
.BR \-\-timelapse " " \fImp4|gif\fR
With \-\-auto\-wallpaper: also export the simulation drive flowing from 0 to its value.
.TP
.BR \-\-live\-play " " \fIVIDEO\fR
Play an existing loop video as the wallpaper.
.TP
.BR \-\-live\-stop
Stop the animated wallpaper.
.TP
.BR \-\-live\-audio
With \-\-live or \-\-live\-play: the loop reacts to the music the computer plays (mpvpaper or xwinwrap + mpv, and parec or pw\-record).
.TP
.BR \-\-sim\-look " " \fIauto|pattern|hybrid|simulation\fR
How the simulation moves the picture: pattern keeps the engine's design as drawn, hybrid carries every shape as a whole (lines stay straight), simulation bends the shapes. auto (default) uses hybrid for the geometric engines.
.TP
.BR \-\-scene
With \-\-auto\-wallpaper: pick the engine, palette and mood from the time of day, the season and the weather.
.TP
.BR \-\-weather " " \fILAT,LON\fR
Location for \-\-scene weather. Only these coordinates are sent to Open\-Meteo.
.TP
.BR \-\-palette\-from " " \fIIMAGE\fR
Build the palette from a photo.
.TP
.BR \-\-check
Verify installed Python libraries, rsvg-convert, and desktop wallpaper backends.
EOF

    echo "[5/6] Generating vector icon and desktop menu entry..."
    cat > "$ICON_DIR/$APP_ID.svg" <<'SVGEOF'
<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
  <defs>
    <radialGradient id="bg" cx="50%" cy="45%" r="70%">
      <stop offset="0%" stop-color="#1E2430"/>
      <stop offset="100%" stop-color="#0E1117"/>
    </radialGradient>
  </defs>
  <rect x="12" y="12" width="232" height="232" rx="48" fill="url(#bg)" stroke="#2D3648" stroke-width="4"/>
  <circle cx="128" cy="128" r="84" fill="none" stroke="#38BDF8" stroke-width="2.5" stroke-dasharray="6,6" opacity="0.75"/>
  <circle cx="128" cy="128" r="58" fill="none" stroke="#E5A93B" stroke-width="3.5"/>
  <ellipse cx="128" cy="128" rx="96" ry="34" transform="rotate(-28 128 128)" fill="none" stroke="#F472B6" stroke-width="3"/>
  <circle cx="128" cy="128" r="22" fill="#E5A93B"/>
  <circle cx="186" cy="128" r="8" fill="#38BDF8"/>
  <circle cx="84" cy="92" r="6" fill="#F472B6"/>
</svg>
SVGEOF

    cat > "$APPS_DIR/$APP_ID.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=$APP_NAME
Name[pl]=$APP_NAME
GenericName=5K Procedural Wallpaper Generator
GenericName[pl]=Generator proceduralnych tapet 5K
Comment=82 scientific and artistic SVG engines, live HTML5 scenes, 24 palettes
Comment[pl]=82 silnikow SVG naukowych i artystycznych, zywe sceny HTML5, 24 palety
Exec=$BIN_DIR/$APP_ID
Icon=$APP_ID
Terminal=false
Categories=Graphics;Science;Utility;
Keywords=wallpaper;5k;generator;svg;fractal;astronomy;cartography;wayland;
StartupWMClass=Vectorwallgen
EOF
    mkdir -p "$HOME/.local/share/icons/hicolor/256x256/apps"
    if command -v rsvg-convert >/dev/null 2>&1; then
        rsvg-convert -w 256 -h 256 "$ICON_DIR/$APP_ID.svg" -o "$HOME/.local/share/icons/hicolor/256x256/apps/$APP_ID.png"
        cp "$HOME/.local/share/icons/hicolor/256x256/apps/$APP_ID.png" "$INSTALL_DIR/icon.png"
    fi
    chmod +x "$APPS_DIR/$APP_ID.desktop"
    refresh_desktop_db

    echo "[6/6] Installation complete!"
    echo "========================================================================"
    echo "  Launch:"
    echo "  - Application menu:  $APP_NAME"
    echo "  - Terminal (GUI):    $APP_ID"
    echo "  - Terminal (CLI):    $APP_ID-cli"
    echo "  - Diagnostics:       $APP_ID --check"
    echo "  - Wallpaper folder:  $WALL_DIR/{html,png,svg}"
    echo "========================================================================"
}

case "${1:-}" in
    --install|-i) install_app ;;
    --uninstall|-u|--remove) uninstall_app ;;
    *)
        echo "========================================================================"
        echo "  $APP_NAME v$APP_VERSION - Installer / Uninstaller"
        echo "========================================================================"
        echo "  [1] Install / Update application (default)"
        echo "  [2] Uninstall from system"
        echo "  [3] Exit"
        read -r -p "Choose [1-3] (Enter = 1): " choice
        case "${choice:-1}" in
            1) install_app ;;
            2) uninstall_app ;;
            3) echo "Cancelled."; exit 0 ;;
            *) echo "Invalid choice."; exit 1 ;;
        esac
        ;;
esac


    # Odswiezenie bazy .desktop oraz pamieci podrecznej ikon (KDE / GNOME / XDG)
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" >/dev/null 2>&1 || true
    fi
    rm -f "$HOME/.cache/icon-cache.kcache" >/dev/null 2>&1 || true
    if command -v kbuildsycoca6 >/dev/null 2>&1; then
        kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
    elif command -v kbuildsycoca5 >/dev/null 2>&1; then
        kbuildsycoca5 --noincremental >/dev/null 2>&1 || true
    fi
