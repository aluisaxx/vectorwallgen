"""
VectorWallGen v14 — HTML5 live wallpaper exporter.

Restores the v10.0 animated viewer (contour turbulence, flowing dashes,
pulsing nodes, requestAnimationFrame motion, clock + solar-phase HUD,
control bar) and adds keyboard shortcuts, URL options, frame saving,
a low-power mode and safe atomic file writing.

Public API (both names are the same function):
    export_live_html5(svg_path, html_path, *args, **kwargs) -> str
    export_animated_html(svg_path, html_path, *args, **kwargs) -> str

Accepted call patterns (all of these work):
    export_animated_html(svg, html, "MAP // SOL", palette_dict)                # v10 / CLI
    export_animated_html(svg, html, "MAP // SOL", pal, speed_mult=1.5,
                         solar_cycle=True, show_clock=False)                   # v14 GUI
    export_live_html5(svg, html, pal, "Title", "Subtitle", 2.0)                # old v14
    export_live_html5(svg, html, "eclipse", "Title", 1.5)                      # palette by name,
                                                                               # number in subtitle slot
    export_live_html5(svg, html, palette="arctic", title="X", speed=0.8, foo=1)
"""

import html as _html
import json
import numbers
import os
import re
import sys
import tempfile

__all__ = ["export_live_html5", "export_animated_html", "resolve_palette", "safe_filename"]

DEFAULT_PALETTE = {
    "name": "DEFAULT",
    "bg_center": "#151922",
    "bg_edge": "#0B0D13",
    "accent": "#D99B26",
    "secondary": "#7A9BB0",
    "text": "#E2E6ED",
}

_HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_KNOWN_KWARGS = {
    "title", "subtitle", "palette", "speed", "speed_mult", "solar_cycle",
    "show_clock", "show_hud", "lang", "lite", "verbose",
}


# --------------------------------------------------------------------------- logging
def _log(level: str, msg: str) -> None:
    """Consistent, visible log line on stderr: [HTML5][WARN] ..."""
    print(f"[HTML5][{level}] {msg}", file=sys.stderr, flush=True)


# --------------------------------------------------------------------------- helpers
def safe_filename(name: str, default: str = "wallpaper", max_len: int = 120) -> str:
    """Turn any title into a safe file name (no slashes, control chars or leading dots)."""
    s = str(name or "")
    s = re.sub(r"[\x00-\x1f\x7f]", "", s)
    s = re.sub(r"[\\/:*?\"<>|]+", "-", s)
    s = re.sub(r"\s+", "-", s.strip())
    s = re.sub(r"-{2,}", "-", s).strip(".-")
    return (s[:max_len].rstrip(".-")) or default


def resolve_palette(palette) -> dict:
    """Accept a dict, a palette name (str) or None and always return a usable dict."""
    if isinstance(palette, dict):
        merged = dict(DEFAULT_PALETTE)
        merged.update({k: v for k, v in palette.items() if v is not None})
        return merged
    if isinstance(palette, str) and palette.strip():
        key = palette.strip().lower()
        try:
            from .palettes import build_unified_palettes
            table = build_unified_palettes()
        except Exception as exc:  # pragma: no cover - defensive
            _log("WARN", f"palette table unavailable ({exc}); using default colours")
            table = {}
        if key in table:
            return resolve_palette(table[key])
        _log("WARN", f"unknown palette '{palette}'; using default colours")
        return dict(DEFAULT_PALETTE)
    if palette is not None:
        _log("WARN", f"palette of type {type(palette).__name__} not supported; using default colours")
    return dict(DEFAULT_PALETTE)


def _is_palette_name(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        from .palettes import build_unified_palettes
        return value.strip().lower() in build_unified_palettes()
    except Exception:
        return False


def _colour(pal: dict, key: str, fallback: str) -> str:
    val = str(pal.get(key, "") or "")
    return val if _HEX_RE.match(val) else fallback


def _to_float(value, default: float) -> float:
    try:
        f = float(value)
        return f if f == f else default  # reject NaN
    except (TypeError, ValueError):
        return default


def _sort_args(args, kwargs):
    """Map positional args (any of the known orders) to title/palette/subtitle/speed."""
    title = kwargs.get("title")
    palette = kwargs.get("palette")
    subtitle = kwargs.get("subtitle")
    speed = kwargs.get("speed_mult", kwargs.get("speed"))
    for a in args:
        if isinstance(a, dict):
            if palette is None:
                palette = a
            else:
                _log("WARN", "second palette dict ignored")
        elif isinstance(a, bool) or a is None:
            continue
        elif isinstance(a, numbers.Number):
            if speed is None:
                speed = a
        elif isinstance(a, str):
            if palette is None and title is not None and _is_palette_name(a):
                palette = a
            elif title is None:
                # A bare palette name as first string is only a palette if a title follows.
                if palette is None and _is_palette_name(a) and any(isinstance(x, str) for x in args[args.index(a) + 1:]):
                    palette = a
                else:
                    title = a
            elif subtitle is None:
                # numeric speed passed as a string in the subtitle slot ("1.5")
                try:
                    num = float(a)
                    if speed is None:
                        speed = num
                except ValueError:
                    subtitle = a
        else:
            _log("WARN", f"ignored positional argument of type {type(a).__name__}")
    if isinstance(subtitle, numbers.Number) and not isinstance(subtitle, bool):
        if speed is None:
            speed = subtitle
        subtitle = None
    return title, palette, subtitle, speed


def _prepare_svg(svg: str) -> str:
    """Strip XML prolog, inject the live contour filter and make the SVG fill the screen."""
    svg = re.sub(r"^\s*<\?xml[^>]*\?>", "", svg)
    svg = re.sub(r"<!DOCTYPE[^>]*>", "", svg, flags=re.I)
    svg = svg.strip()

    contour_filter = (
        '<filter id="liveContourWave" x="-5%" y="-5%" width="110%" height="110%" '
        'color-interpolation-filters="sRGB">'
        '<feTurbulence id="turbWave" type="fractalNoise" baseFrequency="0.004 0.007" '
        'numOctaves="2" seed="3" result="noise"/>'
        '<feDisplacementMap in="SourceGraphic" in2="noise" scale="11" '
        'xChannelSelector="R" yChannelSelector="G"/>'
        '</filter>'
    )
    if 'id="liveContourWave"' not in svg:
        if "</defs>" in svg:
            svg = svg.replace("</defs>", f"{contour_filter}\n</defs>", 1)
        else:
            svg = re.sub(r"(<svg\b[^>]*>)", r"\1<defs>" + contour_filter + "</defs>", svg, count=1)

    svg = re.sub(r'<g id="layer-contours"(?![^>]*\bfilter=)',
                 '<g id="layer-contours" filter="url(#liveContourWave)"', svg)

    def _fix_root(m):
        tag = m.group(0)
        tag = re.sub(r'\s(id|preserveAspectRatio)="[^"]*"', "", tag)
        return tag.replace("<svg", '<svg id="scene" preserveAspectRatio="xMidYMid slice"', 1)
    svg = re.sub(r"<svg\b[^>]*>", _fix_root, svg, count=1)
    return svg


def _atomic_write(path: str, text: str) -> None:
    """Create parent dirs, write to a temp file in the same dir, then rename into place."""
    folder = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".vwg-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)  # mkstemp creates 0600; use normal file permissions
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# --------------------------------------------------------------------------- UI strings
_STRINGS = {
    "pl": {
        "speed": "Tempo", "solar": "Cykl dobowy", "pause": "Pauza", "resume": "Wznów",
        "clock": "Zegar", "full": "Pełny ekran", "save": "Zapisz SVG", "lite": "Lekki tryb",
        "help": "Pomoc", "on": "ON", "off": "OFF", "saved": "Zapisano klatkę SVG",
        "paused": "Pauza", "running": "Animacja wznowiona",
        "phase": {"day": "ZENIT DNIA", "dusk": "ZŁOTY ZMIERZCH", "night": "NOKTURN", "dawn": "ŚWIT"},
        "keys": [
            ["Spacja", "pauza / wznów"], ["H", "ukryj / pokaż HUD"], ["F", "pełny ekran"],
            ["S", "zapisz bieżącą klatkę SVG"], ["+ / −", "szybciej / wolniej"], ["0", "tempo 1.0×"],
            ["C", "zegar"], ["D", "cykl dobowy"], ["L", "lekki tryb (bez falowania warstwic)"],
            ["?", "ta pomoc"], ["Esc", "zamknij pomoc"],
        ],
    },
    "en": {
        "speed": "Speed", "solar": "Day cycle", "pause": "Pause", "resume": "Resume",
        "clock": "Clock", "full": "Fullscreen", "save": "Save SVG", "lite": "Low power",
        "help": "Help", "on": "ON", "off": "OFF", "saved": "SVG frame saved",
        "paused": "Paused", "running": "Running",
        "phase": {"day": "ZENITH DAY", "dusk": "GOLDEN DUSK", "night": "NOCTURNE", "dawn": "DAWN TWILIGHT"},
        "keys": [
            ["Space", "pause / resume"], ["H", "hide / show HUD"], ["F", "fullscreen"],
            ["S", "save current SVG frame"], ["+ / −", "faster / slower"], ["0", "reset speed to 1.0×"],
            ["C", "clock"], ["D", "day cycle"], ["L", "low-power mode (no contour wave)"],
            ["?", "this help"], ["Esc", "close help"],
        ],
    },
}


# --------------------------------------------------------------------------- template
_TEMPLATE = r"""<!DOCTYPE html>
<html lang="__LANG__">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="generator" content="VectorWallGen __VERSION__">
<title>__TITLE__ // Live Generative Wallpaper</title>
<style>
  :root { --accent: __ACCENT__; --text: __TEXT__; --bg: __BG__; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { width: 100%; height: 100%; overflow: hidden; background: var(--bg);
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }
  body.idle { cursor: none; }
  #solar-wrap { width: 100vw; height: 100vh; transition: filter 2s ease; }
  svg#scene { width: 100%; height: 100%; display: block; }

  .flow-stream { animation: dashFlow 18s linear infinite; }
  .traffic-flow { animation: dashTraffic 9s linear infinite; }
  .traffic-flow-rev { animation: dashTrafficRev 11s linear infinite; }
  .metro-pulse { animation: dashFlow 12s linear infinite, softPulse 4s ease-in-out infinite alternate; }
  .pulse-node { animation: softPulse 3.8s ease-in-out infinite alternate; }
  @keyframes dashFlow { to { stroke-dashoffset: -180; } }
  @keyframes dashTraffic { to { stroke-dashoffset: -320; } }
  @keyframes dashTrafficRev { to { stroke-dashoffset: 320; } }
  @keyframes softPulse { 0% { opacity: 0.45; } 100% { opacity: 1.0; } }
  body.paused .flow-stream, body.paused .traffic-flow, body.paused .traffic-flow-rev,
  body.paused .metro-pulse, body.paused .pulse-node { animation-play-state: paused; }

  .glass { background: rgba(14, 17, 23, 0.62); -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.13); color: #E8ECF2; }
  #ambient-clock { position: fixed; top: 22px; left: 50%; transform: translateX(-50%); z-index: 90;
    border-radius: 6px; padding: 6px 16px; font-size: 11px; letter-spacing: 1.4px;
    display: flex; gap: 14px; align-items: center; pointer-events: none; white-space: nowrap; }
  #clk-time { color: var(--accent); font-weight: 700; font-variant-numeric: tabular-nums; }
  #hud-ctrl { position: fixed; bottom: 16px; right: 16px; z-index: 99; border-radius: 8px;
    padding: 8px 14px; font-size: 11px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
    max-width: calc(100vw - 32px); opacity: 0.22; transition: opacity 0.3s ease; }
  #hud-ctrl:hover, #hud-ctrl:focus-within { opacity: 0.96; }
  #hud-ctrl .ttl { font-weight: 700; }
  #hud-ctrl .sub { opacity: 0.6; }
  #hud-ctrl button { background: transparent; border: 1px solid var(--accent); color: var(--accent);
    border-radius: 4px; padding: 3px 8px; cursor: pointer; font-family: inherit; font-size: 10px; }
  #hud-ctrl button:hover, #hud-ctrl button.on { background: var(--accent); color: #0E1117; }
  #hud-ctrl input[type=range] { width: 80px; accent-color: var(--accent); cursor: pointer; vertical-align: middle; }
  #spd-val { display: inline-block; min-width: 3.2em; font-variant-numeric: tabular-nums; }
  #toast { position: fixed; bottom: 70px; right: 16px; z-index: 120; padding: 6px 12px; border-radius: 6px;
    font-size: 11px; opacity: 0; transform: translateY(6px); transition: all 0.25s ease; pointer-events: none; }
  #toast.show { opacity: 0.95; transform: none; }
  #help { position: fixed; inset: 0; z-index: 130; display: flex; align-items: center; justify-content: center;
    background: rgba(0, 0, 0, 0.45); }
  #help .card { border-radius: 10px; padding: 18px 24px; font-size: 12px; min-width: 300px; }
  #help h2 { font-size: 13px; color: var(--accent); margin-bottom: 10px; letter-spacing: 1px; }
  #help td { padding: 3px 14px 3px 0; }
  #help kbd { border: 1px solid rgba(255,255,255,0.3); border-radius: 3px; padding: 1px 6px; font-family: inherit; }
  .hidden { display: none !important; }
</style>
</head>
<body>
  <div id="ambient-clock" class="glass">
    <span id="clk-time">00:00:00</span>
    <span id="clk-date">----</span>
    <span id="clk-solar">SOLAR PHASE</span>
  </div>
  <div id="solar-wrap">__SVG__</div>
  <div id="hud-ctrl" class="glass" role="toolbar">
    <span class="ttl">&#9672; __TITLE__</span>__SUBTITLE_HTML__
    <label><span data-t="speed"></span>: <input id="spd-slider" type="range" min="0.1" max="4.0" step="0.1" value="__SPEED__"> <span id="spd-val"></span></label>
    <button id="btn-solar" title="D"></button>
    <button id="btn-pause" title="Space"></button>
    <button id="btn-clock" title="C" data-t="clock"></button>
    <button id="btn-lite" title="L" data-t="lite"></button>
    <button id="btn-save" title="S" data-t="save"></button>
    <button id="btn-full" title="F" data-t="full"></button>
    <button id="btn-help" title="?">?</button>
    <span style="opacity:0.6">[H] HUD</span>
  </div>
  <div id="toast" class="glass"></div>
  <div id="help" class="hidden"><div class="card glass"><h2>&#9672; __TITLE__</h2><table id="help-table"></table></div></div>
<script>
(function () {
  'use strict';
  const CFG = __CONFIG__;
  const T = CFG.strings;
  const $ = (id) => document.getElementById(id);

  // ---- URL overrides: ?speed=2&hud=0&clock=0&solar=0&lite=1&paused=1
  const qs = new URLSearchParams(location.search);
  const qBool = (k, d) => qs.has(k) ? !/^(0|false|off|no)$/i.test(qs.get(k)) : d;
  let speedMult = qs.has('speed') ? (parseFloat(qs.get('speed')) || CFG.speed) : CFG.speed;
  let solarEnabled = qBool('solar', CFG.solar);
  let clockVisible = qBool('clock', CFG.clock);
  let hudVisible = qBool('hud', CFG.hud);
  let lite = qBool('lite', CFG.lite);
  let paused = qBool('paused', false);
  speedMult = Math.min(4, Math.max(0.1, speedMult));

  const body = document.body;
  const scene = $('scene');
  const solarWrap = $('solar-wrap');
  const contours = document.querySelectorAll('#layer-contours');
  const orbiters = Array.from(document.querySelectorAll('.orbit-body')).map(el => ({
    el, cx: parseFloat(el.dataset.cx || '0'), cy: parseFloat(el.dataset.cy || '0'),
    period: parseFloat(el.dataset.period || '120') || 120, base: el.getAttribute('transform') || ''
  }));
  const skyEl = $('astro-sky');
  const skyCx = skyEl ? parseFloat(skyEl.dataset.cx || '0') : 0;
  const skyCy = skyEl ? parseFloat(skyEl.dataset.cy || '0') : 0;
  const skyBase = skyEl ? (skyEl.getAttribute('transform') || '') : '';
  const waveLayers = Array.from(document.querySelectorAll('.wave-layer')).map((el, idx) => ({
    el, amp: parseFloat(el.dataset.amp || '10') || 10, speed: parseFloat(el.dataset.speed || '14') || 14,
    phase: idx * 1.1, base: el.getAttribute('transform') || ''
  }));
  const turbEl = $('turbWave');

  // ---- toast + help
  let toastTimer = null;
  function toast(msg) {
    const t = $('toast'); t.textContent = msg; t.classList.add('show');
    clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 1400);
  }
  document.querySelectorAll('[data-t]').forEach(el => { el.textContent = T[el.dataset.t] || el.textContent; });
  $('help-table').innerHTML = T.keys.map(k => '<tr><td><kbd>' + k[0] + '</kbd></td><td>' + k[1] + '</td></tr>').join('');

  // ---- clock + solar phase
  function solarPhase(h) {
    if (h >= 17 && h < 20) return ['dusk', 'sepia(0.18) saturate(1.15) brightness(0.94)'];
    if (h >= 20 || h < 5) return ['night', 'brightness(0.82) contrast(1.08) hue-rotate(-8deg)'];
    if (h >= 5 && h < 8) return ['dawn', 'hue-rotate(10deg) brightness(0.92)'];
    return ['day', 'none'];
  }
  function updateClockAndSolar() {
    const now = new Date();
    const h = now.getHours() + now.getMinutes() / 60.0;
    $('clk-time').textContent = now.toTimeString().slice(0, 8);
    $('clk-date').textContent = now.toLocaleDateString(CFG.lang, { weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit' });
    const ph = solarPhase(h);
    $('clk-solar').textContent = T.phase[ph[0]];
    solarWrap.style.filter = solarEnabled ? ph[1] : 'none';
  }

  // ---- state -> UI
  function applySpeedToCss() {
    if (document.getAnimations) {
      try { document.getAnimations().forEach(a => { a.playbackRate = speedMult; }); } catch (e) {}
    }
  }
  function render() {
    $('spd-slider').value = speedMult.toFixed(1);
    $('spd-val').textContent = speedMult.toFixed(1) + '×';
    $('btn-solar').textContent = T.solar + ': ' + (solarEnabled ? T.on : T.off);
    $('btn-pause').textContent = paused ? T.resume : T.pause;
    $('btn-clock').classList.toggle('on', clockVisible);
    $('btn-lite').classList.toggle('on', lite);
    $('ambient-clock').classList.toggle('hidden', !clockVisible || !hudVisible);
    $('hud-ctrl').classList.toggle('hidden', !hudVisible);
    body.classList.toggle('paused', paused);
    contours.forEach(g => { if (lite) g.removeAttribute('filter'); else g.setAttribute('filter', 'url(#liveContourWave)'); });
    applySpeedToCss();
    updateClockAndSolar();
  }

  // ---- animation loop
  let lastTime = performance.now();
  let simTime = 0;
  let lastTurb = 0;
  function tick(now) {
    const dt = Math.min(0.25, (now - lastTime) / 1000.0);  // clamp after tab sleep
    lastTime = now;
    if (!paused) {
      simTime += dt * speedMult;
      for (const o of orbiters) {
        const deg = (simTime / o.period) * 360.0;
        o.el.setAttribute('transform', `${o.base} rotate(${deg.toFixed(3)} ${o.cx} ${o.cy})`.trim());
      }
      if (skyEl) {
        const skyDeg = (simTime / 320.0) * 360.0;
        skyEl.setAttribute('transform', `${skyBase} rotate(${skyDeg.toFixed(3)} ${skyCx} ${skyCy})`.trim());
      }
      for (const w of waveLayers) {
        const dx = Math.sin((simTime / w.speed) * Math.PI * 2 + w.phase) * w.amp;
        const dy = Math.cos((simTime / (w.speed * 1.3)) * Math.PI * 2 + w.phase) * (w.amp * 0.25);
        w.el.setAttribute('transform', `${w.base} translate(${dx.toFixed(2)}, ${dy.toFixed(2)})`.trim());
      }
      // turbulence is expensive on big canvases: update ~12x per second, skip in low-power mode
      if (turbEl && !lite && now - lastTurb > 80) {
        lastTurb = now;
        const bfX = 0.004 + Math.sin(simTime * 0.25) * 0.0008;
        const bfY = 0.007 + Math.cos(simTime * 0.20) * 0.0008;
        turbEl.setAttribute('baseFrequency', `${bfX.toFixed(5)} ${bfY.toFixed(5)}`);
      }
    }
    requestAnimationFrame(tick);
  }

  // ---- actions
  const actions = {
    pause() { paused = !paused; render(); toast(paused ? T.paused : T.running); },
    hud() { hudVisible = !hudVisible; $('help').classList.add('hidden'); render(); },
    clock() { clockVisible = !clockVisible; render(); },
    solar() { solarEnabled = !solarEnabled; render(); toast(T.solar + ': ' + (solarEnabled ? T.on : T.off)); },
    lite() { lite = !lite; render(); toast(T.lite + ': ' + (lite ? T.on : T.off)); },
    speed(v) { speedMult = Math.min(4, Math.max(0.1, Math.round(v * 10) / 10)); render(); },
    full() {
      if (!document.fullscreenElement) { (document.documentElement.requestFullscreen || function(){}).call(document.documentElement); }
      else if (document.exitFullscreen) { document.exitFullscreen(); }
    },
    help() { $('help').classList.toggle('hidden'); },
    save() {
      try {
        const clone = scene.cloneNode(true);
        clone.removeAttribute('id');
        if (!clone.getAttribute('xmlns')) clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
        const xml = '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(clone);
        const url = URL.createObjectURL(new Blob([xml], { type: 'image/svg+xml' }));
        const a = document.createElement('a');
        const stamp = new Date().toISOString().replace(/[:.]/g, '-').slice(0, 19);
        a.href = url; a.download = CFG.fileBase + '-frame-' + stamp + '.svg';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 2000);
        toast(T.saved);
      } catch (e) { console.error('[VWG] save failed', e); toast('ERR: ' + e.message); }
    },
  };

  $('btn-pause').addEventListener('click', actions.pause);
  $('btn-solar').addEventListener('click', actions.solar);
  $('btn-clock').addEventListener('click', actions.clock);
  $('btn-lite').addEventListener('click', actions.lite);
  $('btn-save').addEventListener('click', actions.save);
  $('btn-full').addEventListener('click', actions.full);
  $('btn-help').addEventListener('click', actions.help);
  $('help').addEventListener('click', actions.help);
  $('spd-slider').addEventListener('input', (e) => actions.speed(parseFloat(e.target.value)));

  window.addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) && e.key !== 'Escape') {
      if (e.target.type !== 'range') return;
    }
    const k = e.key;
    let handled = true;
    if (k === ' ' || k === 'Spacebar' || k === 'p' || k === 'P') actions.pause();
    else if (k === 'h' || k === 'H') actions.hud();
    else if (k === 'f' || k === 'F') actions.full();
    else if (k === 's' || k === 'S') actions.save();
    else if (k === 'c' || k === 'C') actions.clock();
    else if (k === 'd' || k === 'D') actions.solar();
    else if (k === 'l' || k === 'L') actions.lite();
    else if (k === '+' || k === '=' || k === 'ArrowUp') actions.speed(speedMult + 0.1);
    else if (k === '-' || k === '_' || k === 'ArrowDown') actions.speed(speedMult - 0.1);
    else if (k === '0') actions.speed(1.0);
    else if (k === '?' || k === '/') actions.help();
    else if (k === 'Escape') $('help').classList.add('hidden');
    else handled = false;
    if (handled) e.preventDefault();
  });

  // hide the mouse cursor after 3 s without movement (wallpaper / kiosk friendly)
  let idleTimer = null;
  function wake() { body.classList.remove('idle'); clearTimeout(idleTimer); idleTimer = setTimeout(() => body.classList.add('idle'), 3000); }
  window.addEventListener('mousemove', wake, { passive: true });
  wake();

  render();
  setInterval(updateClockAndSolar, 1000);
  requestAnimationFrame(tick);
  console.info('[VWG] live wallpaper ready:', { orbiters: orbiters.length, waves: waveLayers.length,
    contours: contours.length, sky: !!skyEl, turbulence: !!turbEl, speed: speedMult });
})();
</script>
</body>
</html>
"""


# --------------------------------------------------------------------------- main API
def export_live_html5(svg_path: str, html_path: str, *args, **kwargs) -> str:
    """Write an animated, self-contained HTML5 live wallpaper for `svg_path`.

    Returns the written html path. Raises FileNotFoundError / OSError on real failures
    so callers can log them; argument problems are logged as warnings and defaulted.
    """
    unknown = sorted(set(kwargs) - _KNOWN_KWARGS)
    if unknown:
        _log("INFO", f"ignoring unsupported options: {', '.join(unknown)}")

    if not svg_path or not os.path.isfile(svg_path):
        raise FileNotFoundError(f"SVG source not found: {svg_path!r}")
    if not html_path:
        raise ValueError("html_path is empty")

    title, palette, subtitle, speed = _sort_args(args, kwargs)
    pal = resolve_palette(palette)
    speed = max(0.1, min(4.0, _to_float(speed, 1.0)))
    title = str(title).strip() if title else str(pal.get("name") or "VectorWallGen")
    subtitle = str(subtitle).strip() if subtitle else ""
    solar_cycle = bool(kwargs.get("solar_cycle", True))
    show_clock = bool(kwargs.get("show_clock", True))
    show_hud = bool(kwargs.get("show_hud", True))
    lite = bool(kwargs.get("lite", False))

    lang = kwargs.get("lang")
    if lang not in _STRINGS:
        try:
            from . import i18n
            lang = i18n.get_lang()
        except Exception:
            lang = "en"
        if lang not in _STRINGS:
            lang = "en"

    try:
        from . import APP_VERSION
    except Exception:
        APP_VERSION = "14"

    with open(svg_path, "r", encoding="utf-8", errors="replace") as fh:
        raw_svg = fh.read()
    if "<svg" not in raw_svg:
        raise ValueError(f"file does not look like SVG: {svg_path}")
    svg = _prepare_svg(raw_svg)

    file_base = safe_filename(os.path.splitext(os.path.basename(html_path))[0])
    config = {
        "speed": round(speed, 2), "solar": solar_cycle, "clock": show_clock, "hud": show_hud,
        "lite": lite, "lang": lang, "fileBase": file_base, "strings": _STRINGS[lang],
    }
    # "</" must never appear raw inside <script>; json.dumps + replace keeps it safe.
    config_js = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")

    subtitle_html = f' <span class="sub">{_html.escape(subtitle)}</span>' if subtitle else ""
    replacements = {
        "__LANG__": lang,
        "__VERSION__": _html.escape(str(APP_VERSION)),
        "__TITLE__": _html.escape(title),
        "__SUBTITLE_HTML__": subtitle_html,
        "__ACCENT__": _colour(pal, "accent", DEFAULT_PALETTE["accent"]),
        "__TEXT__": _colour(pal, "text", DEFAULT_PALETTE["text"]),
        "__BG__": _colour(pal, "bg_edge", _colour(pal, "bg_center", DEFAULT_PALETTE["bg_edge"])),
        "__SPEED__": f"{speed:.1f}",
        "__CONFIG__": config_js,
    }
    head, tail = _TEMPLATE.split("__SVG__", 1)
    for key, val in replacements.items():
        head = head.replace(key, val)
        tail = tail.replace(key, val)
    doc = head + svg + tail  # SVG is inserted verbatim, never scanned for tokens

    _atomic_write(html_path, doc)
    if kwargs.get("verbose"):
        _log("OK", f"{html_path} ({len(doc) // 1024} KB, speed {speed:.1f}x, lang {lang})")
    return html_path


# v10 name kept for every existing caller
export_animated_html = export_live_html5
