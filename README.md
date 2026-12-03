# VectorWallGen

Procedural 5K/8K vector and live HTML5 wallpaper studio for Linux. Generates crisp, resolution-independent scientific simulations, cartographic maps, mathematical fractals, and animated browser wallpapers across **82 generative engines** and **24 curated color palettes** (plus custom 4-HEX palettes).

## Features

- **82 Generative Engines across 4 Categories (`SCI`, `ART`, `3D/Life`, `PRO`):**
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

## What's new in v16.4

- **Faster rendering.** Rasterising no longer gives every translucent shape its own offscreen layer, which made some engines up to 17 times slower than needed: at 4K, `topo_classic` went from 25.6 s to 4.3 s, `mycelium` from 12.3 s to 3.6 s and `astro` from 6.6 s to 0.9 s. `circle_pack` is 2 to 3 times faster with identical output. All 82 engines together render about a third faster.
- **Three more simulations (82 engines).** `ants`: foraging ants lay pheromones that self-organise into trails between the nest and food. `lightning`: a dielectric breakdown model grows a branching discharge from the cloud to the ground, with a flickering main channel. `growth`: differential line growth folds a closed curve into brain-coral shapes.
- **Palette from a photo.** **From photo** in the custom palette card (and `--palette-from IMAGE`) takes the background, accent, secondary and ink colours from any picture.
- **Scenes that follow the time and the weather.** The daily wallpaper can pick the engine, palette and mood for the moment: rain brings erosion and ripples, snow or frost brings crystals, a thunderstorm brings lightning, a clear night brings galaxies, and a clear day brings something of the season, with golden and rose moods around sunrise and sunset. Weather is optional: give a location (Automate page, or `--scene --weather LAT,LON`) and only those coordinates are sent to Open-Meteo. Without it, scenes follow the time of day and the season.
- **Favourites gallery.** **★** on the preview toolbar (`Ctrl+B`) saves the picture with its full recipe. The new **Gallery** page shows your favourites; click one to go back to it.
- **Live wallpaper that reacts to music.** With **Live wallpaper reacts to music** (or `--live-audio`), the loop speeds up with loudness and bass kicks brighten the picture. It listens only to what the computer plays, never the microphone. Needs `mpvpaper` or `xwinwrap` + `mpv`, and `parec` or `pw-record`.
- **Flatpak.** A manifest is in `packaging/flatpak/`. See [Flatpak](#flatpak).

## What's new in v16.3

- **Live animated wallpaper.** The new **Live** button on the stage (and `--live` on the command line) renders the current scene as a seamless video loop and plays it behind your desktop icons. See [Live animated wallpaper](#live-animated-wallpaper).
- **Live preview while you drag.** Simulation drive, stroke width, symmetry, mood and every FX toggle now re-render the picture on the stage as you change them, without the render overlay. The engine's raw design is cached, so only the simulation drive, post-processing and rasterisation run again, and changes made during a render are merged into the next one. (Colour grading was already live.)
- **Seed explorer / breeding grid.** **Explore 3×3** on the stage (`Ctrl+Shift+E`) renders the current recipe as the parent in the middle of a 3×3 grid, surrounded by four new seeds and four mutations of its look (simulation drive, mood, symmetry, stroke width, hue). Click a child to adopt its seed and settings, then explore again to breed the next generation.
- **Time-lapse export.** **Time-lapse** / **GIF** in the Simulation drive card (and `--timelapse mp4|gif`) films the simulation drive flowing from 0 to its current strength: every frame runs the engine's fluid, wave or N-body simulation for longer, so the artwork visibly flows into its final shape. Saved in `timelapse/`.
- **Real multi-monitor spans.** The new **Auto** choice next to 1×/2×/3× (and `--monitors` on the command line) detects your monitor layout (Hyprland, Sway, KDE Plasma, or RandR/xrandr on X11 and XWayland), sizes the canvas to the whole layout and cuts the panorama along the real monitor rectangles, so the picture runs continuously across screens of different sizes, rotations and offsets. **Set wallpaper** then gives every monitor its own slice (KDE per screen, swww/hyprpaper/swaybg per output, feh per screen), or uses GNOME/Cinnamon's native *spanned* mode.
- **Light/dark wallpaper pair.** **Render pair** (Automate page) and `--pair` render the same recipe with a light and a dark palette (SOL/LUNA, MIDSOL/MIDLUNA, PARCHMENT/NOIR, ...) and let the wallpaper follow the system colour scheme: natively on GNOME (`picture-uri` / `picture-uri-dark`) and KDE Plasma (a wallpaper package with `images` and `images_dark`); elsewhere a small watcher reads the XDG portal colour scheme (or the clock) and swaps the picture. `--pair-stop` stops it.
- **Three new simulations (79 engines).** `erosion` carves a mountain range with thousands of rain droplets that pick up and drop sediment, then draws the hillshade, contour lines and the river network. `crystal` grows snowflake-like dendrites with a phase-field model of freezing, with growth rings marking the stages. `magnetic` scatters iron filings around bar magnets: each filing lines up with the field and drifts toward the poles, and field lines run from north to south.
- **Fixed kaleidoscopes.** `kaleido-6/8/12` left an empty wedge near the canvas edge, because the mirrored source slice ran out of artwork before the corners. The source wedge now sits on the canvas's long axis and is scaled just enough to reach every corner, in landscape and portrait.

## What's new in v16.2

- **Sharper, faster preview.** The preview renders only the visible viewport. Zoom and pan resample on worker threads, so the window never stutters. Zoom now goes up to 400%, and deep zoom re-rasterises the SVG so lines stay crisp.
- **Live colour grading.** Exposure, contrast, saturation, hue, temperature and bloom update the preview while you drag, without a re-render.
- **The recipe travels with the picture.** Every final PNG stores its full recipe (engine, palette, seed, size and all settings) in a `tEXt` chunk named `vectorwallgen`. **Load** accepts PNGs as well as JSON presets, so any wallpaper you made can be reopened and tweaked.
- **Undo and redo** for every setting (`Ctrl+Z`, `Ctrl+Y`).

## What's new in v16.1

- **A rewritten studio interface.** Every control is now drawn anti-aliased (Pillow sprites at 3× supersampling), so buttons, chips, toggles, sliders and lists have smooth rounded edges in both SOL and LUNA.
- **New layout.** An icon rail on the left switches between Studio, Compose and Automate, and also holds the theme and language buttons. The inspector groups settings into rounded cards with a sticky Generate dock. The stage shows the preview with soft shadows, floating glass toolbars (zoom, A/B, PNG, HTML5, copy, set wallpaper, folder), toasts and a filmstrip history.
- **Smooth motion.** All animations share one 60 fps clock and only move existing items. Page changes use a soft reveal instead of sliding the whole widget tree. The render animation blurs the current picture behind a glass card with a progress ring, then cross-fades into the result.
- **Faster lists.** The engine, palette and preset lists are single canvases with gliding selection, so search and filtering update in a few milliseconds.

## What's new in v16.0

- **Every engine is driven by a simulation.** Engines that were geometric patterns now use their design only as a starting point. A physics simulation then moves every vertex: a **Navier-Stokes fluid** marbles op-art, guilloche, mazes and tilings; a **rippling water surface** (wave equation) bends Bauhaus, Penrose, Girih and the 3D wireframes; and **N-body gravity** sweeps the astronomy engines. The strength is a slider in the GUI (Composition & FX → Simulation drive) and a CLI flag (`--sim-drive 0..1.5`, default 0.6; `0` turns it off).
- **Rebuilt simulations:** `lenia` (FFT ring-kernel continuous life), `caustics` (wave equation plus a Snell-refraction photon map), `phyllotaxis` (Douady-Couder meristem, where Fibonacci spirals emerge on their own), `cymatics` (sand grains settling on a vibrating Chladni plate), `lsystem` (Runions space-colonisation trees with the pipe model) and `dunes` (Werner sand-slab model with saltation, lee shadows and avalanches).
- **SOL / LUNA themes:** a light (SOL) and a dark (LUNA) interface. Switching is live, with a fade, and the choice is remembered.
- **One coherent set of controls:** rounded chips, toggle switches and sliders replace every stock Tk radio button, checkbox, scale and button. Buttons have hover and press feedback.
- **Smoother motion:** pages slide in the direction you travel. While a render runs, the old picture melts into a blur behind an animated progress ring, and the new picture cross-fades out of the blur.
- **Smaller fixes:** the `topo_classic` hillshade is smooth instead of blocky.

## What's new in v15.0

- **10 new engines:** `physarum` (slime-mould transport network), `fluid` (Navier-Stokes stable fluids with streamlines), `galaxy` (spiral density-wave galaxy), `aurora` (aurora borealis over a lake), `truchet`, `circle_pack`, `dunes`, `field_lines` (electric field + equipotentials), `ripple` (wave interference) and `retrowave`. The `attractor` engine was rewritten: it now always finds a chaotic orbit and draws smooth density bands.
- **Colour grade & optics:** exposure, contrast, saturation, hue, temperature, HDR bloom, real RGB chromatic aberration, palette tritone, embossed paper texture and 4 new split-tone moods (`teal-orange`, `rose-dusk`, `deep-sea`, `ember`). All are also CLI flags (`--bloom 0.8 --exposure 0.2 --duotone ...`).
- **True symmetry:** mirror, quad and kaleidoscope modes now cut and reflect only the artwork, so the frame and text stay readable.
- **Smoother studio:** renders run in worker processes (the window never freezes), previews decode in the background and crossfade in, toasts, animated tabs and buttons, a render progress bar, and **Variations ×4** (`Ctrl+E`) to pick the best of four seeds.
- **Fixes:** 9 engines produced SVGs that `rsvg-convert` rejected when the palette name contained `&`; "clean canvas" mode did nothing on most engines; the window was taller than 1080p screens and hid the render buttons; the 3D/Life filter missed 3 engines; the default output folder was the hidden `~/.Pictures`.

## Requirements

- Linux with Python 3.8+
- `tkinter` (`python3-tk` / `tk`) for the desktop GUI
- `rsvg-convert` (`librsvg2-bin` / `librsvg`) for rasterizing SVG to PNG
- **Optional for live wallpapers:** `ffmpeg`, plus `mpvpaper` (wlroots Wayland), `swww` or `xwinwrap` + `mpv` (X11)
- **Optional acceleration:** `numpy` and `Pillow` (automatically used when available for faster PDE/grid math and Lanczos preview scaling; falls back cleanly to the Python standard library)

## Project Structure

VectorWallGen v16.4 is organized into a modular Python package (`vwg/`) with a lightweight entry point (`ultimatum_studio.py`), making it straightforward to add new generative engines, palettes, or desktop integrations:

```text
vectorwallgen/
├── ultimatum_studio.py       # Lightweight CLI & GUI entry point
├── install.sh                # Distribution-aware Linux installer, upgrade sync & XDG/KDE cache refresh (v16.4)
├── LICENSE                   # GNU General Public License v3.0
├── README.md                 # Project documentation
└── vwg/
    ├── __init__.py           # Package metadata and version constants (v16.4)
    ├── i18n.py               # PL/EN localization dictionaries and translation helpers
    ├── palettes.py           # 24 curated palettes, custom RGB builder, and starter presets
    ├── catalog.py            # Bilingual catalog metadata for all 82 generative engines
    ├── geometry.py           # Marching squares, Catmull-Rom splines, FBM/Curl noise, GPX & HUD charts
    ├── composer.py           # UTM frame templates, CanvasComposer, and involute gear builders
    ├── postprocess.py        # Symmetries (incl. kaleido-12/spiral-4/radial-echo), moods & optical SVG filters
    ├── live_html.py          # HTML5 live wallpaper export (animations, clock/solar HUD, shortcuts)
    ├── monitors.py           # Monitor layout detection (hyprctl/swaymsg/kscreen-doctor/xrandr) and continuous spans
    ├── themepair.py          # Light/dark wallpaper pairs following the system colour scheme
    ├── livewall.py           # Live animated desktop wallpaper: seamless video loops + mpvpaper/swww/xwinwrap players
    ├── engines_v163.py       # v16.3 simulations: hydraulic erosion, phase-field crystal growth, iron filings
    ├── engines_v164.py       # v16.4 simulations: ant colony, lightning (dielectric breakdown), differential growth
    ├── photopalette.py       # Palette from a photo (k-means in Lab)
    ├── scenes.py             # Scenes from the time of day, season and Open-Meteo weather
    ├── gallery.py            # Favourites gallery (recipe + thumbnail + preview)
    ├── audioreact.py         # Music-reactive live wallpaper (parec/pw-record -> mpv IPC)
    ├── raster.py             # SVG -> PNG: rsvg-convert, or librsvg in-process through PyGObject
    ├── sandbox.py            # Flatpak support: host tool bridge, wallpaper portal fallback, autostart paths
    ├── system_io.py          # Wayland/X11 wallpaper setters, multi-monitor split, systemd timer & PNG recipes
    ├── engines_sci.py        # Scientific, cartographic, and engineering engines (SCI)
    ├── engines_art.py        # Generative art and physics simulation engines (ART)
    ├── engines_3d_pro.py     # 3D/Artificial Life & PRO engines + unified renderer registry
    ├── engines_extra.py      # Additional SCI, ART, 3D/Life & PRO procedural engines
    ├── engines_next.py       # v15 simulations: Physarum, stable fluids, galaxy, Werner dunes, field lines ...
    ├── engines_sim.py        # v16 simulations: Lenia, caustics, phyllotaxis, cymatics, space colonisation
    ├── simdrive.py           # Simulation driver: fluid / wave / N-body transport of every pattern engine
    ├── render_worker.py      # Process-pool render jobs (generate -> simulate -> post-process -> PNG)
    ├── theme.py              # SOL (light) and LUNA (dark) interface design tokens
    ├── uikit.py              # Anti-aliased canvas UI kit: buttons, segmented, chips, toggles, sliders, lists, one animation clock
    ├── gui.py                # Tkinter studio GUI (v16.3): icon rail, card inspector, glass toolbars, viewport preview, live grading & A/B view
    └── cli.py                # Interactive terminal CLI and headless auto-wallpaper runner
```

## Installation & Upgrade

```bash
chmod +x install.sh
./install.sh --install
vectorwallgen
```

### Flatpak

The manifest is in `packaging/flatpak/`. It builds on the GNOME 49 runtime and bundles Tk, numpy, Pillow and ffmpeg (for live wallpapers and time-lapses).

```bash
flatpak install --user flathub org.gnome.Platform//49 org.gnome.Sdk//49
flatpak-builder --user --install --force-clean build-dir packaging/flatpak/io.github.aluisaxx.VectorWallGen.yml
flatpak run io.github.aluisaxx.VectorWallGen
```

To get one file you can share: `flatpak-builder --repo=repo --force-clean build-dir packaging/flatpak/io.github.aluisaxx.VectorWallGen.yml && flatpak build-bundle repo VectorWallGen.flatpak io.github.aluisaxx.VectorWallGen`.

Inside the sandbox, VectorWallGen runs the desktop's own wallpaper tools (`gsettings`, `qdbus`, `swww`, `hyprctl`, `swaybg`, `feh`, `mpvpaper`, ...) on the host through `flatpak-spawn --host`, so every desktop works as in a normal install. If you remove that permission (`org.freedesktop.Flatpak`, for example with Flatseal), the app falls back to the XDG wallpaper portal (GNOME, KDE). Wallpapers are saved in `~/Pictures`. Autostart entries and the daily timer start the app with `flatpak run`. `--check` shows the sandbox state.

## Live animated wallpaper

**Live** (on the stage toolbar) renders the current settings as a seamless 18-second loop and plays it as the desktop background. Press it again (**Stop live**) to stop. The scene moves the same way the HTML5 export does: the simulation drive keeps flowing (frame 0 is exactly the still wallpaper), dashed streams flow, nodes pulse, orbits turn, wave layers sway and contour lines breathe. Every motion completes a whole number of cycles, so the loop has no seam.

The loop is saved as `live/<name>.mp4` (plus a `.png` poster) in the output folder. Players, tried in order:

| Desktop | Player | Install |
| --- | --- | --- |
| Hyprland, Sway, river and other wlroots compositors | `mpvpaper` | `mpvpaper` package |
| Wayland compositors with `swww` | `swww` (plays an animated GIF made from the loop) | `swww`, `ffmpeg` |
| X11 (Xfce, i3, Openbox, ...) | `xwinwrap` + `mpv` | `xwinwrap`, `mpv` |
| GNOME, KDE Plasma | no built-in video wallpaper: the poster is set as a still and the video path is logged, ready for an extension such as Hidamari or Smart Video Wallpaper | |

Encoding needs `ffmpeg`. An XDG autostart entry (`~/.config/autostart/vectorwallgen-live.desktop`) resumes the loop at login; on Hyprland/Sway add `exec-once = vectorwallgen --live-play <video>` instead if your session does not run XDG autostart.

```bash
# render, encode and play a live wallpaper from the command line
python3 ultimatum_studio.py --auto-wallpaper --live --type penrose --mode luna --width 2560 --height 1440
python3 ultimatum_studio.py --live-play ~/Pictures/Wallpapers/live/aetheria-penrose-luna.mp4
python3 ultimatum_studio.py --live-stop
```

`--live-seconds` (4-60, default 18) and `--live-fps` (6-30, default 15) tune the loop. Videos are capped at 3840 px wide.

**Music reaction.** Turn on **Live wallpaper reacts to music** in the Simulation drive card, or add `--live-audio` to `--live` / `--live-play`. A small background process reads the audio your computer is playing (the monitor of the default output, through `parec` or PipeWire's `pw-record`; never the microphone) and steers mpv over its IPC socket. Loudness speeds the flow up, bass kicks brighten and saturate the picture, and in silence the loop plays at normal speed. It works with the `mpvpaper` and `xwinwrap` + `mpv` players. Nothing is recorded: each 46 ms block of sound is reduced to two numbers.

## HTML5 Live Wallpaper

Every render also writes `html/<name>.html`: a single self-contained file with the SVG inlined and animated (flowing dashes, pulsing nodes, orbiting bodies, sky rotation, swaying wave layers and a turbulence "breathing" filter on contour lines), plus a clock with day/night phase and a control bar.

Keyboard shortcuts in the viewer:

| Key | Action |
| --- | --- |
| `Space` / `P` | Pause / resume |
| `H` | Hide / show HUD |
| `F` | Fullscreen |
| `S` | Save the current frame as SVG |
| `+` / `-` (or arrows) | Faster / slower, `0` resets to 1.0x |
| `C` / `D` | Clock / day-night colour cycle |
| `L` | Low-power mode (turns off the contour wave filter) |
| `?` | Help overlay |

URL options, handy for wallpaper tools that load a local page: `file.html?speed=2&hud=0&clock=0&solar=0&lite=1&paused=1`.

Convert an existing SVG without re-rendering:

```bash
python3 ultimatum_studio.py --html-only ~/Pictures/Wallpapers/svg/carto-map-luna.svg --palette-name luna --html-speed 1.5
```

CLI renders accept `--html-speed`, `--no-solar` and `--no-clock`.

## Wallpapers

<img width="5120" height="2880" alt="carto-astro-cyberpunk" src="https://github.com/user-attachments/assets/bad8feb2-5449-418d-b3da-fd12a393e156" />
<img width="5120" height="2880" alt="carto-map-luna" src="https://github.com/user-attachments/assets/0a40a86b-0063-4eae-aeaf-eeb21e10e611" />
<img width="5120" height="2880" alt="aetheria-ridge-sakura" src="https://github.com/user-attachments/assets/f4ee3188-ac26-4589-8229-eaf345235f08" />
<img width="5120" height="2880" alt="aetheria-lsystem-sumie" src="https://github.com/user-attachments/assets/cb0960e3-a4ca-425a-be81-2d5475ca6d69" />


## Credits

no credits, its fully vibe-coded

## Contributors

- **[@aluisaxx](https://github.com/aluisaxx)**: author and maintainer
- **Claude** (Anthropic): co-developer of v15.0 to v16.4 (simulation engines and driver, colour grading, SOL/LUNA GUI rework, v16.1 interface rewrite, v16.2 preview and recipes, v16.3 live wallpaper, monitor spans and light/dark pairs, v16.4 speed-ups, Flatpak, photo palettes, scenes, gallery and music reaction, bug fixes)
