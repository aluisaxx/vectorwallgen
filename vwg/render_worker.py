"""Process-safe render jobs.

The GUI ships every render to a separate process so heavy simulations never block the
Tk event loop (Python threads share the GIL, processes do not). Jobs are plain dicts and
results are plain dicts, so they pickle cleanly with the "spawn" start method.
"""

import multiprocessing
import os
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

_POOL = None


def render_job(job: dict) -> dict:
    """Generate -> post-process -> HTML -> PNG for one palette. Never raises."""
    from . import i18n
    from .i18n import tr
    from .engines_3d_pro import get_all_renderers
    from .postprocess import postprocess_svg_file, export_animated_html
    from .simdrive import drive_svg, SIM_DRIVE_DEFAULT
    from .system_io import split_panorama_png

    if job.get("lang") in i18n.LANG_CHOICES:
        i18n.set_lang(job["lang"])
    t0 = time.time()
    res = {"ok": False, "svg": None, "png": None, "html": None, "preview": None,
           "logs": [], "secs": 0.0, "seed": job["seed"], "tag": job.get("tag", "")}
    logs = res["logs"]
    svg_path, png_path, html_path = job["svg_path"], job["png_path"], job["html_path"]
    tw, th = job["width"], job["height"]
    draft = job.get("draft", False)

    try:
        renderers = get_all_renderers(gpx_path=job.get("gpx", ""))
        renderers[job["mode_type"]](tw, th, job["seed"], job["palette"], svg_path)
        fx = job.get("fx", {})
        drive_svg(svg_path, job["mode_type"], job["seed"], fx.get("sim_drive", SIM_DRIVE_DEFAULT))
        postprocess_svg_file(svg_path, palette=job["palette"], **job.get("fx", {}))
        res["svg"] = svg_path
    except Exception as exc:  # report and bail out
        logs.append(f"[ERR] Render {os.path.basename(svg_path)}: {type(exc).__name__}: {exc}")
        res["secs"] = time.time() - t0
        return res

    if job.get("export_html"):
        h = job.get("html", {})
        try:
            export_animated_html(svg_path, html_path, h.get("title", ""), job["palette"],
                                 speed_mult=h.get("speed", 1.0), solar_cycle=h.get("solar", True),
                                 show_clock=h.get("clock", True), subtitle=h.get("subtitle", ""))
            res["html"] = html_path
            if not draft:
                logs.append(tr("log_html", name=os.path.basename(html_path)[:-5]))
        except Exception as exc:
            logs.append(f"[ERR] HTML {os.path.basename(html_path)}: {type(exc).__name__}: {exc}")

    # Drafts rasterise at 2x so zooming the preview stays crisp; finals at full size.
    rw, rh = (job.get("raster_w", tw), job.get("raster_h", th))
    try:
        subprocess.run(["rsvg-convert", "--unlimited", "-w", str(rw), "-h", str(rh), svg_path, "-o", png_path],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                       timeout=job.get("timeout", 240))
        res["preview"] = png_path
        if draft:
            logs.append(tr("log_draft_ok", w=tw, h=th))
        else:
            res["png"] = png_path
            logs.append(tr("log_png", name=os.path.basename(png_path)[:-4]))
            if job.get("monitors"):
                from .monitors import split_by_monitors
                res["parts"] = split_by_monitors(png_path, job["monitors"])
                for mon, part in res["parts"]:
                    logs.append(f"[SPAN] {mon['name']} -> {os.path.basename(part)}")
            elif job.get("split_cols", 1) > 1:
                for part in split_panorama_png(png_path, job["split_cols"]):
                    logs.append(f"[SPAN] -> {os.path.basename(part)}")
            if job.get("keep_svg", True):
                logs.append(tr("log_svg", name=os.path.basename(svg_path)[:-4]))
            elif os.path.exists(svg_path):
                os.remove(svg_path)
                res["svg"] = None
        res["ok"] = True
    except FileNotFoundError:
        logs.append(tr("log_no_rsvg", path=svg_path))
        res["preview"] = svg_path
        res["ok"] = True
    except subprocess.CalledProcessError as err:
        logs.append(tr("log_rsvg_err", err=(err.stderr or "").strip()))
    except subprocess.TimeoutExpired:
        logs.append(f"[ERR] rsvg-convert timeout: {os.path.basename(svg_path)}")
    res["secs"] = time.time() - t0
    return res


_FLOW_CACHE = {}


def quick_job(job: dict) -> dict:
    """Fast look-only re-render for the live drag preview. Never raises.

    The engine's raw design is cached at ``job["base_path"]`` (rendered on first use), so a change
    of simulation drive, stroke, symmetry, mood or FX only re-runs drive -> post-process -> rsvg.
    Flow maps are cached per worker process by (base, strength).
    """
    from .engines_3d_pro import get_all_renderers
    from .postprocess import postprocess_svg_file
    from .simdrive import SIM_DRIVE_DEFAULT, sim_mode_for, simulate_flowmap, drive_svg_text, svg_size
    from .composer import write_svg

    t0 = time.time()
    res = {"ok": False, "png": None, "svg": None, "secs": 0.0, "error": None, "token": job.get("token")}
    base_path, svg_path, png_path = job["base_path"], job["svg_path"], job["png_path"]
    try:
        if not os.path.exists(base_path):
            tmp = base_path + ".part.svg"
            get_all_renderers(gpx_path=job.get("gpx", ""))[job["mode_type"]](
                job["width"], job["height"], job["seed"], job["palette"], tmp)
            os.replace(tmp, base_path)
        with open(base_path, "r", encoding="utf-8") as fh:
            svg = fh.read()
        fx = dict(job.get("fx", {}))
        strength = max(0.0, min(1.5, float(fx.pop("sim_drive", SIM_DRIVE_DEFAULT) or 0.0)))
        mode, gain = sim_mode_for(job["mode_type"])
        if mode is not None and strength > 0 and 'id="sim-stage"' in svg:
            key = (base_path, round(strength, 3))
            flow = _FLOW_CACHE.get(key)
            if flow is None:
                W, H = svg_size(svg)
                flow = simulate_flowmap(W, H, job["seed"], mode, strength * gain)
                if len(_FLOW_CACHE) > 24:
                    _FLOW_CACHE.clear()
                _FLOW_CACHE[key] = flow
            svg, _n = drive_svg_text(svg, flow)
        write_svg(svg_path, svg)
        postprocess_svg_file(svg_path, palette=job["palette"], **fx)
        subprocess.run(["rsvg-convert", "--unlimited", "-w", str(job["raster_w"]), "-h", str(job["raster_h"]),
                        svg_path, "-o", png_path], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       text=True, timeout=120)
        res.update(ok=True, png=png_path, svg=svg_path)
    except Exception as exc:
        res["error"] = f"{type(exc).__name__}: {exc}"
    res["secs"] = time.time() - t0
    return res


def get_pool(max_workers=None):
    """Lazily create one persistent process pool; fall back to threads if processes are unavailable."""
    global _POOL
    if _POOL is not None:
        return _POOL
    workers = max_workers or max(1, min(4, (os.cpu_count() or 2)))
    try:
        ctx = multiprocessing.get_context("spawn")
        _POOL = ProcessPoolExecutor(max_workers=workers, mp_context=ctx)
    except Exception:
        _POOL = ThreadPoolExecutor(max_workers=workers)
    return _POOL


def warm_up_pool():
    """Start worker processes in the background so the first render does not pay the import cost."""
    try:
        pool = get_pool()
        for _ in range(getattr(pool, "_max_workers", 1)):
            pool.submit(_noop)
    except Exception:
        pass


def _noop():
    from . import engines_3d_pro  # noqa: F401  (pre-import engines + numpy in the worker)
    return True


def shutdown_pool():
    global _POOL
    if _POOL is not None:
        try:
            _POOL.shutdown(wait=False, cancel_futures=True)
        except TypeError:
            _POOL.shutdown(wait=False)
        _POOL = None
