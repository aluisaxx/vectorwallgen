# VectorWallGen

Procedural 5K/8K vector and live HTML5 wallpaper studio for Linux. Generates crisp, resolution-independent scientific simulations, cartographic maps, mathematical fractals, and animated browser wallpapers across **66 generative engines** and **24 curated color palettes** (plus custom 4-HEX palettes).

## Features

- **66 Generative Engines across 4 Categories (`SCI`, `ART`, `3D/Life`, `PRO`):**
  - **SCI:** Alpine hydrological erosion (with optional `.gpx` track overlay), classic NW 315° relief cartography (`topo_classic`), A*-routed urban masterplans, Coriolis tectonic world atlases, Keplerian ephemerides with H-R diagrams, 2nm VLSI silicon dies, hadal bathymetry, O'Neill orbital rings, particle collider bubble chambers, Runions morphogenesis, bioluminescent neural & mycelium networks (`biolume`), Chladni acoustic resonance with FFT harmonics (`cymatics`), RK4 N-body choreographies, involute tourbillon horology, P/S-wave seismology, global subsea/LEO fiber networks, and additional scientific/engineering simulations.
  - **ART:** 2D Biot-Savart vortex dynamics, Clifford/De Jong strange attractors, Penrose P3 quasicrystals, Gray-Scott Turing reaction-diffusion, Lloyd Voronoi tessellations, curl-noise flow fields, Reynolds boids, stochastic L-systems, Bauhaus grids, Ukiyo-e woodblock waves, Vasarely Op-Art, Gothic stained-glass roses, Wilson mazes with BFS solver, multi-pendulum harmonographs, MHD coronal loops, alpine FBM ridges, Vogel phyllotaxis, Miura-ori origami, Snell optical caustics, Huygens-Fresnel diffraction, and additional generative art engines.
  - **3D / Artificial Life:** 3D Lorenz attractors, non-orientable Klein bottles, isometric geological cross-sections, diffusion-limited aggregation (DLA), Lenia continuous cellular automata, and additional 3D/life generators.
  - **PRO:** Escher isometric architecture, PSR B1919+21 stacked radio pulsar spectra, Islamic Girih star tessellations, order-6 Hilbert space-filling curves, Einstein gravitational lensing, banknote guilloche engraving, Julia set lemniscates, Metatron's Cube, axial turbofan compressors, Zürich 1968 typographic brutalism, dense BGA PCB layout (`cyber_circuit`), Smith impedance charts, planispheric astrolabes, and Celtic knots.
- **24 Curated Palettes + Custom 4-HEX Builder:** Includes diurnal themes (`SOL`, `MIDSOL`, `MIDLUNA`, `LUNA`), technical styles (`BLUEPRINT`, `PHOSPHOR`, `ECLIPSE`, `CYBERPUNK`), artistic paper stocks (`PARCHMENT`, `SUMI-E`, `NOIR`, `NORDIC`), live palette search filtering, smart engine-to-palette pairing, and a harmonic RGB color generator.
- **Static 5K/8K PNGs, Source SVGs & Interactive HTML5 Live Wallpapers:**
  - Export clean vector `.svg` files, high-DPI `.png` renders (up to 5K/8K and 9:16 mobile packs), or self-contained animated `.html` scenes.
  - Live HTML5 wallpapers include an ambient astronomical clock, automatic solar day/night color grading, animation speed control, fullscreen toggle (`[F]`), HUD visibility toggle, and one-click SVG snapshot download (`[S]`).
- **Composition & Post-Processing Tools:**
  - **Symmetry & tessellation modes:** `none`, `mirror-x`, `mirror-y`, `quad`, `kaleido-6`, `kaleido-8`, `kaleido-12`, `spiral-4`, `radial-echo`, and `tile-2x2` arranged in a responsive 4-column grid.
  - **Atmospheric lighting moods:** `neutral`, `golden`, `nocturne`, `aurora`, `blueprint`, `cyber-bloom`, `solar-flare`, and `crt-amber`.
  - **Optical & composition filters:** neon/CRT glow, analog film grain, chromatic aberration (RGB), CRT scanline grid, cinematic vignette, clean no-HUD canvas mode, vector stroke scaling, and custom HUD footer signatures.
- **Modernized GUI & Productivity Improvements:**
  - Instant search bars with placeholders for both engines (`Ctrl+F` focus shortcut) and color palettes, DPI-aware UI scaling, session history strip, HD live preview (`Ctrl+D`), A/B split comparison, and JSON preset import/export.
- **Multi-Monitor Span & Linux Desktop Integration:**
  - Automatically slice panoramic renders into 2× or 3× seamless monitor wallpapers.
  - Native wallpaper application for **GNOME**, **KDE Plasma** (X11 & Wayland), **Hyprland** (`swww` / `hyprpaper`), **Sway** (`swww` / `swaybg`), and **X11** (`feh`).
  - Optional `systemd --user` hourly timer to automatically rotate wallpapers through the solar cycle (`SOL` → `MIDSOL` → `MIDLUNA` → `LUNA`).
- **Bilingual Interface (PL / EN):** Instant live language switcher in the GUI and `--lang pl|en` CLI flag, plus Bash/Zsh tab completions and a `man` page.

## Requirements

- Linux with Python 3.8+
- `tkinter` (`python3-tk` / `tk`) for the desktop GUI
- `rsvg-convert` (`librsvg2-bin` / `librsvg`) for rasterizing SVG to PNG
- **Optional acceleration:** `numpy` and `Pillow` (automatically used when available for faster PDE/grid math and Lanczos preview scaling; falls back cleanly to the Python standard library)

## Project Structure

VectorWallGen v14.0 is organized into a modular Python package (`vwg/`) with a lightweight entry point (`ultimatum_studio.py`), making it straightforward to add new generative engines, palettes, or desktop integrations:

```text
vectorwallgen/
├── ultimatum_studio.py       # Lightweight CLI & GUI entry point
├── install.sh                # Distribution-aware Linux installer, upgrade sync & XDG/KDE cache refresh (v14.0)
├── LICENSE                   # GNU General Public License v3.0
├── README.md                 # Project documentation
└── vwg/
    ├── __init__.py           # Package metadata and version constants (v14.0)
    ├── i18n.py               # PL/EN localization dictionaries and translation helpers
    ├── palettes.py           # 24 curated palettes, custom RGB builder, and starter presets
    ├── catalog.py            # Bilingual catalog metadata for all 66 generative engines
    ├── geometry.py           # Marching squares, Catmull-Rom splines, FBM/Curl noise, GPX & HUD charts
    ├── composer.py           # UTM frame templates, CanvasComposer, and involute gear builders
    ├── postprocess.py        # Symmetries (incl. kaleido-12/spiral-4/radial-echo), moods, optical SVG filters & HTML5 export
    ├── system_io.py          # Wayland/X11 wallpaper setters, multi-monitor split & systemd timer
    ├── engines_sci.py        # Scientific, cartographic, and engineering engines (SCI)
    ├── engines_art.py        # Generative art and physics simulation engines (ART)
    ├── engines_3d_pro.py     # 3D/Artificial Life & PRO engines + unified renderer registry
    ├── engines_extra.py      # Additional SCI, ART, 3D/Life & PRO procedural engines
    ├── widgets.py            # Custom rounded vector PillButton and HoverTooltip UI widgets
    ├── gui.py                # Modern Tkinter studio GUI (v14.0) with search, DPI scaling, live preview & A/B view
    └── cli.py                # Interactive terminal CLI and headless auto-wallpaper runner
```

## Installation & Upgrade

```bash
chmod +x install.sh
./install.sh --install
vectorwallgen
```

## Wallpapers

<img width="5120" height="2880" alt="carto-astro-cyberpunk" src="https://github.com/user-attachments/assets/bad8feb2-5449-418d-b3da-fd12a393e156" />
<img width="5120" height="2880" alt="carto-map-luna" src="https://github.com/user-attachments/assets/0a40a86b-0063-4eae-aeaf-eeb21e10e611" />
<img width="5120" height="2880" alt="aetheria-ridge-sakura" src="https://github.com/user-attachments/assets/f4ee3188-ac26-4589-8229-eaf345235f08" />
<img width="5120" height="2880" alt="aetheria-lsystem-sumie" src="https://github.com/user-attachments/assets/cb0960e3-a4ca-425a-be81-2d5475ca6d69" />


## Credits

Built in collaboration with Google Gemini. tbh ai made it completely