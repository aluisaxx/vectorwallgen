import re
from . import i18n
from .i18n import _SAFE_AMP_RE, _STROKE_RE

MOOD_DEFS = {
    "golden": (
        '<radialGradient id="moodWash" cx="72%" cy="22%" r="75%">'
        '<stop offset="0%" stop-color="#FFB347" stop-opacity="0.22"/>'
        '<stop offset="60%" stop-color="#D9531E" stop-opacity="0.09"/>'
        '<stop offset="100%" stop-color="#1E130C" stop-opacity="0.18"/>'
        '</radialGradient>'
    ),
    "nocturne": (
        '<radialGradient id="moodWash" cx="50%" cy="18%" r="82%">'
        '<stop offset="0%" stop-color="#38BDF8" stop-opacity="0.14"/>'
        '<stop offset="55%" stop-color="#1E1B4B" stop-opacity="0.18"/>'
        '<stop offset="100%" stop-color="#05070E" stop-opacity="0.34"/>'
        '</radialGradient>'
    ),
    "aurora": (
        '<linearGradient id="moodWash" x1="0%" y1="0%" x2="100%" y2="100%">'
        '<stop offset="0%" stop-color="#34D399" stop-opacity="0.18"/>'
        '<stop offset="50%" stop-color="#38BDF8" stop-opacity="0.12"/>'
        '<stop offset="100%" stop-color="#A855F7" stop-opacity="0.18"/>'
        '</linearGradient>'
    ),
    "blueprint": (
        '<linearGradient id="moodWash" x1="0%" y1="0%" x2="0%" y2="100%">'
        '<stop offset="0%" stop-color="#0284C7" stop-opacity="0.18"/>'
        '<stop offset="100%" stop-color="#0C4A6E" stop-opacity="0.24"/>'
        '</linearGradient>'
    ),
}


def postprocess_svg_file(svg_path: str, film_grain: bool = False, neon_glow: bool = False,
                         clean_no_hud: bool = False, stroke_scale: float = 1.0,
                         symmetry: str = "none", mood: str = "neutral"):
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg = fh.read()

    svg = _SAFE_AMP_RE.sub("&amp;", svg)

    if abs(stroke_scale - 1.0) > 0.02:
        def scale_sw(match):
            val = float(match.group(1)) * stroke_scale
            return f'stroke-width="{val:.2f}"'
        svg = _STROKE_RE.sub(scale_sw, svg)

    if clean_no_hud:
        svg = re.sub(r"<text\b[^>]*>.*?</text>", "", svg, flags=re.DOTALL)
        svg = re.sub(r'<g id="hud-chrome">.*?</g>', "", svg, flags=re.DOTALL)

    m_dim = re.search(r'viewBox="0 0 (\d+) (\d+)"', svg)
    W = int(m_dim.group(1)) if m_dim else 5120
    H = int(m_dim.group(2)) if m_dim else 2880

    if symmetry != "none" and '<g id="sim-stage"' in svg:
        sym_blocks = []
        if symmetry == "mirror-x":
            sym_blocks.append(f'<use href="#sim-stage" transform="translate({W}, 0) scale(-1, 1)" opacity="0.65"/>')
        elif symmetry == "mirror-y":
            sym_blocks.append(f'<use href="#sim-stage" transform="translate(0, {H}) scale(1, -1)" opacity="0.65"/>')
        elif symmetry == "quad":
            sym_blocks.append(f'<use href="#sim-stage" transform="translate({W}, 0) scale(-1, 1)" opacity="0.55"/>')
            sym_blocks.append(f'<use href="#sim-stage" transform="translate(0, {H}) scale(1, -1)" opacity="0.55"/>')
            sym_blocks.append(f'<use href="#sim-stage" transform="translate({W}, {H}) scale(-1, -1)" opacity="0.45"/>')
        elif symmetry == "kaleido-6":
            cx, cy = W * 0.5, H * 0.5
            for deg in (60, 120, 180, 240, 300):
                sym_blocks.append(f'<use href="#sim-stage" transform="rotate({deg} {cx:.1f} {cy:.1f})" opacity="0.38"/>')
        elif symmetry == "kaleido-8":
            cx, cy = W * 0.5, H * 0.5
            for deg in (45, 90, 135, 180, 225, 270, 315):
                sym_blocks.append(f'<use href="#sim-stage" transform="rotate({deg} {cx:.1f} {cy:.1f})" opacity="0.32"/>')
        elif symmetry == "tile-2x2":
            hw, hh = W * 0.5, H * 0.5
            for tx, ty in ((0.0, 0.0), (hw, 0.0), (0.0, hh), (hw, hh)):
                sym_blocks.append(f'<use href="#sim-stage" transform="translate({tx:.1f}, {ty:.1f}) scale(0.5, 0.5)" opacity="0.72"/>')

        if sym_blocks:
            target_marker = '<g id="hud-chrome">' if '<g id="hud-chrome">' in svg else '</svg>'
            svg = svg.replace(target_marker, "\n".join(sym_blocks) + "\n" + target_marker, 1)

    extra_defs = []
    if mood in MOOD_DEFS:
        extra_defs.append(MOOD_DEFS[mood])
    if film_grain:
        extra_defs.append(
            '<filter id="fxGrain" x="0%" y="0%" width="100%" height="100%">'
            '<feTurbulence type="fractalNoise" baseFrequency="0.75" numOctaves="2" stitchTiles="stitch" result="noise"/>'
            '<feColorMatrix type="matrix" values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 0.045 0" in="noise" result="softNoise"/>'
            '<feComposite operator="over" in="softNoise" in2="SourceGraphic"/>'
            '</filter>'
        )
    if neon_glow:
        extra_defs.append(
            '<filter id="fxGlow" x="-15%" y="-15%" width="130%" height="130%">'
            '<feGaussianBlur stdDeviation="3.5" result="blur"/>'
            '<feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>'
            '</filter>'
        )

    if extra_defs and "</defs>" in svg:
        svg = svg.replace("</defs>", "\n  " + "\n  ".join(extra_defs) + "\n</defs>", 1)

    if mood in MOOD_DEFS:
        wash_rect = f'<rect width="{W}" height="{H}" fill="url(#moodWash)" pointer-events="none"/>\n'
        target_marker = '<g id="hud-chrome">' if '<g id="hud-chrome">' in svg else '</svg>'
        svg = svg.replace(target_marker, wash_rect + target_marker, 1)

    if film_grain:
        svg = svg.replace("<svg ", '<svg filter="url(#fxGrain)" ', 1)
    if neon_glow:
        svg = svg.replace('<g id="sim-stage"', '<g id="sim-stage" filter="url(#fxGlow)"', 1)

    with open(svg_path, "w", encoding="utf-8") as fh:
        fh.write(svg)


def export_animated_html(svg_path: str, html_path: str, title: str, palette: dict,
                         speed_mult: float = 1.0, solar_cycle: bool = True, show_clock: bool = True):
    with open(svg_path, "r", encoding="utf-8") as fh:
        svg_content = fh.read()

    svg_content = _SAFE_AMP_RE.sub("&amp;", svg_content)

    contour_filter = (
        '<filter id="liveContourWave" x="-5%" y="-5%" width="110%" height="110%">'
        '<feTurbulence id="turbWave" type="fractalNoise" baseFrequency="0.004 0.007" numOctaves="2" '
        'seed="3" stitchTiles="stitch" result="noise"/>'
        '<feDisplacementMap in="SourceGraphic" in2="noise" scale="11" xChannelSelector="R" yChannelSelector="G"/>'
        '</filter>'
    )
    if "</defs>" in svg_content:
        svg_content = svg_content.replace("</defs>", f"  {contour_filter}\n</defs>", 1)

    svg_content = svg_content.replace('<g id="layer-contours">', '<g id="layer-contours" filter="url(#liveContourWave)">')
    svg_content = svg_content.replace("<svg ", '<svg id="scene" preserveAspectRatio="xMidYMid slice" ', 1)

    bg_col = palette.get("bg_edge", "#0B0D13")
    accent = palette.get("accent", "#E5A93B")
    text_col = palette.get("text", "#E2E6ED")
    clock_display = "flex" if show_clock else "none"
    lbl_speed = "Tempo" if i18n.get_lang() == "pl" else "Speed"
    lbl_hide = "[H] Ukryj" if i18n.get_lang() == "pl" else "[H] Hide"
    lbl_hud = "HUD"
    lbl_fs = "[F] Ekran" if i18n.get_lang() == "pl" else "[F] Full"
    lbl_snap = "[S] SVG"

    html_doc = f"""<!DOCTYPE html>
<html lang="{i18n.get_lang()}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} // Live Generative Wallpaper</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%; height: 100%; overflow: hidden;
    background: {bg_col};
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
  }}
  #solar-wrap {{ width: 100vw; height: 100vh; transition: filter 2s ease; }}
  svg#scene {{ width: 100%; height: 100%; display: block; }}
  .flow-stream {{ animation: dashFlow 18s linear infinite; }}
  .traffic-flow {{ animation: dashTraffic 9s linear infinite; }}
  .traffic-flow-rev {{ animation: dashTrafficRev 11s linear infinite; }}
  .metro-pulse {{ animation: dashFlow 12s linear infinite, softPulse 4s ease-in-out infinite alternate; }}
  .pulse-node {{ animation: softPulse 3.8s ease-in-out infinite alternate; }}
  @keyframes dashFlow {{ to {{ stroke-dashoffset: -180; }} }}
  @keyframes dashTraffic {{ to {{ stroke-dashoffset: -320; }} }}
  @keyframes dashTrafficRev {{ to {{ stroke-dashoffset: 320; }} }}
  @keyframes softPulse {{ 0% {{ opacity: 0.45; }} 100% {{ opacity: 1.0; }} }}

  #ambient-clock {{
    position: fixed; top: 22px; left: 50%; transform: translateX(-50%); z-index: 90;
    background: rgba(14, 17, 23, 0.58); backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.14); border-radius: 6px;
    padding: 6px 16px; color: {text_col}; font-size: 11px; letter-spacing: 1.4px;
    display: {clock_display}; gap: 14px; align-items: center; pointer-events: none;
  }}
  #hud-ctrl {{
    position: fixed; bottom: 16px; right: 16px; z-index: 99;
    background: rgba(14, 17, 23, 0.78); backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 8px;
    padding: 8px 14px; color: {text_col}; font-size: 11px;
    display: flex; gap: 10px; align-items: center; flex-wrap: wrap;
    opacity: 0.24; transition: opacity 0.3s ease;
  }}
  #hud-ctrl:hover {{ opacity: 0.96; }}
  #hud-ctrl button {{
    background: transparent; border: 1px solid {accent}; color: {accent};
    border-radius: 4px; padding: 3px 8px; cursor: pointer; font-family: inherit; font-size: 10px;
  }}
  #hud-ctrl button:hover {{ background: {accent}; color: #0E1117; }}
  #hud-ctrl input[type=range] {{ width: 75px; accent-color: {accent}; cursor: pointer; }}
  .hidden {{ display: none !important; }}
</style>
</head>
<body>
  <div id="ambient-clock">
    <span style="color:{accent};font-weight:700" id="clk-time">00:00:00</span>
    <span id="clk-date">UTC</span>
    <span id="clk-solar">SOLAR PHASE</span>
  </div>
  <div id="solar-wrap">{svg_content}</div>
  <div id="hud-ctrl">
    <span>&#9672; {title}</span>
    <label>{lbl_speed}: <input id="spd-slider" type="range" min="0.2" max="3.0" step="0.1" value="{speed_mult:.1f}"></label>
    <button id="btn-solar">CYCLE: {"ON" if solar_cycle else "OFF"}</button>
    <button id="btn-hud">{lbl_hud}: ON</button>
    <button id="btn-snap">{lbl_snap}</button>
    <button id="btn-fs">{lbl_fs}</button>
    <button id="btn-pause">PAUSE</button>
    <span style="opacity:0.6">{lbl_hide}</span>
  </div>
<script>
  let speedMult = {speed_mult:.2f};
  let solarEnabled = {"true" if solar_cycle else "false"};
  let paused = false;
  let hudVisible = true;
  let lastTime = performance.now();
  let simTime = 0;

  const solarWrap = document.getElementById('solar-wrap');
  const orbiters = Array.from(document.querySelectorAll('.orbit-body')).map(el => ({{
    el, cx: parseFloat(el.dataset.cx || '0'), cy: parseFloat(el.dataset.cy || '0'), period: parseFloat(el.dataset.period || '120')
  }}));
  const skyEl = document.getElementById('astro-sky');
  const skyCx = skyEl ? parseFloat(skyEl.dataset.cx || '0') : 0;
  const skyCy = skyEl ? parseFloat(skyEl.dataset.cy || '0') : 0;
  const waveLayers = Array.from(document.querySelectorAll('.wave-layer')).map((el, idx) => ({{
    el, amp: parseFloat(el.dataset.amp || '10'), speed: parseFloat(el.dataset.speed || '14'), phase: idx * 1.1
  }}));
  const turbEl = document.getElementById('turbWave');

  function updateClockAndSolar() {{
    const now = new Date();
    const h = now.getHours() + now.getMinutes() / 60.0;
    document.getElementById('clk-time').textContent = now.toTimeString().slice(0, 8);
    document.getElementById('clk-date').textContent = now.toISOString().slice(0, 10);
    let phaseName = 'ZENITH DAY';
    let filterCss = 'none';
    if (h >= 17 && h < 20) {{
      phaseName = 'GOLDEN DUSK';
      filterCss = 'sepia(0.18) saturate(1.15) brightness(0.94)';
    }} else if (h >= 20 || h < 5) {{
      phaseName = 'NOCTURNE';
      filterCss = 'brightness(0.82) contrast(1.08) hue-rotate(-8deg)';
    }} else if (h >= 5 && h < 8) {{
      phaseName = 'DAWN TWILIGHT';
      filterCss = 'hue-rotate(10deg) brightness(0.92)';
    }}
    document.getElementById('clk-solar').textContent = phaseName;
    solarWrap.style.filter = solarEnabled ? filterCss : 'none';
  }}
  updateClockAndSolar();
  setInterval(updateClockAndSolar, 1000);

  function tick(now) {{
    const dt = (now - lastTime) / 1000.0;
    lastTime = now;
    if (!paused) {{
      simTime += dt * speedMult;
      for (const o of orbiters) {{
        const deg = (simTime / o.period) * 360.0;
        o.el.setAttribute('transform', `rotate(${{deg.toFixed(3)}} ${{o.cx}} ${{o.cy}})`);
      }}
      if (skyEl) {{
        const skyDeg = (simTime / 320.0) * 360.0;
        skyEl.setAttribute('transform', `rotate(${{skyDeg.toFixed(3)}} ${{skyCx}} ${{skyCy}})`);
      }}
      for (const w of waveLayers) {{
        const dx = Math.sin((simTime / w.speed) * Math.PI * 2 + w.phase) * w.amp;
        const dy = Math.cos((simTime / (w.speed * 1.3)) * Math.PI * 2 + w.phase) * (w.amp * 0.25);
        w.el.setAttribute('transform', `translate(${{dx.toFixed(2)}}, ${{dy.toFixed(2)}})`);
      }}
      if (turbEl) {{
        const bfX = 0.004 + Math.sin(simTime * 0.25) * 0.0008;
        const bfY = 0.007 + Math.cos(simTime * 0.20) * 0.0008;
        turbEl.setAttribute('baseFrequency', `${{bfX.toFixed(5)}} ${{bfY.toFixed(5)}}`);
      }}
    }}
    requestAnimationFrame(tick);
  }}
  requestAnimationFrame(tick);

  function togglePause() {{
    paused = !paused;
    document.querySelectorAll('.flow-stream, .traffic-flow, .traffic-flow-rev, .metro-pulse, .pulse-node').forEach(el => {{
      el.style.animationPlayState = paused ? 'paused' : 'running';
    }});
    document.getElementById('btn-pause').textContent = paused ? 'RESUME' : 'PAUSE';
  }}

  function toggleHudChrome() {{
    hudVisible = !hudVisible;
    const chrome = document.getElementById('hud-chrome');
    if (chrome) chrome.style.display = hudVisible ? '' : 'none';
    document.getElementById('btn-hud').textContent = '{lbl_hud}: ' + (hudVisible ? 'ON' : 'OFF');
  }}

  function downloadSvgSnapshot() {{
    const svgEl = document.getElementById('scene');
    if (!svgEl) return;
    const xml = new XMLSerializer().serializeToString(svgEl);
    const blob = new Blob([xml], {{ type: 'image/svg+xml;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'vectorwallgen-snapshot.svg';
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }}

  function toggleFullscreen() {{
    if (!document.fullscreenElement) {{
      document.documentElement.requestFullscreen().catch(() => {{}});
    }} else {{
      document.exitFullscreen().catch(() => {{}});
    }}
  }}

  document.getElementById('btn-pause').addEventListener('click', togglePause);
  document.getElementById('btn-hud').addEventListener('click', toggleHudChrome);
  document.getElementById('btn-snap').addEventListener('click', downloadSvgSnapshot);
  document.getElementById('btn-fs').addEventListener('click', toggleFullscreen);
  document.getElementById('btn-solar').addEventListener('click', (e) => {{
    solarEnabled = !solarEnabled;
    updateClockAndSolar();
    e.target.textContent = 'CYCLE: ' + (solarEnabled ? 'ON' : 'OFF');
  }});
  document.getElementById('spd-slider').addEventListener('input', (e) => {{ speedMult = parseFloat(e.target.value); }});
  window.addEventListener('keydown', (e) => {{
    const k = e.key.toLowerCase();
    if (k === 'h') document.getElementById('hud-ctrl').classList.toggle('hidden');
    else if (k === ' ') {{ e.preventDefault(); togglePause(); }}
    else if (k === 'f') toggleFullscreen();
    else if (k === 's') downloadSvgSnapshot();
    else if (k === 'c') document.getElementById('btn-solar').click();
  }});
</script>
</body>
</html>
"""
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)

