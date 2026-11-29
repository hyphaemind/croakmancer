"""`studio perf <id>`: measure load, frame times and memory of a real build in a headless browser.

The frontend is built in development mode (minified like production, but allowed to talk to the local
mock RGS over http) into artifacts/<id>/perf/build, served from a local static server, and played
against `studio rgs-mock`. tools/frontend/perf-probe.mjs drives the browser over the DevTools
protocol. Results: artifacts/<id>/perf/<device>.json and a readable perf-report.md.

Emulated phones/tablets use the desktop GPU with CPU throttling: the numbers approximate a phone's
main-thread budget, not its GPU. Real-device profiling stays a manual QA item.
"""

from __future__ import annotations

import functools
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from studio_cli import frontend
from studio_cli.registry import STUDIO_ROOT, StudioError

PROBE = STUDIO_ROOT / "tools" / "frontend" / "perf-probe.mjs"

# Studio defaults. A budget failure makes `studio perf` exit 1; see docs/QA_AND_TESTING.md.
BUDGETS = {
    "ready_ms": 6000,  # launch -> spin button usable, at the device's CPU throttle
    "p95_frame_vs_idle": 1.5,  # p95 frame time during play / idle frame time (browser cadence)
    "long_frame_share_pct": 1.0,  # frames > 33.4 ms
    "decoded_images_mib": {"phone": 64, "tablet": 96, "desktop": 128},
}

BROWSER_CANDIDATES = [
    "chrome", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge", "microsoft-edge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def find_browser() -> str:
    explicit = os.environ.get("STUDIO_BROWSER")
    if explicit:
        return explicit
    for c in BROWSER_CANDIDATES:
        found = shutil.which(c) or (c if Path(c).is_file() else None)
        if found:
            return found
    raise StudioError("no Chromium-family browser found; set STUDIO_BROWSER to chrome/chromium/msedge")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_http(url: str, timeout: float = 30.0) -> None:
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)  # noqa: S310 - loopback only
            return
        except OSError as exc:
            # The mock answers unknown GET paths with 404: that still proves it is listening.
            if getattr(exc, "code", None):
                return
            time.sleep(0.3)
    raise StudioError(f"{url} did not come up within {timeout:.0f} s")


class _QuietHandler(SimpleHTTPRequestHandler):
    # Windows' mimetypes registry may not know these; browsers need the right type to decode them.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".webp": "image/webp", ".webm": "audio/webm",
                      ".mp3": "audio/mpeg", ".woff2": "font/woff2", ".js": "text/javascript", ".json": "application/json"}

    def log_message(self, format, *args):  # noqa: A002 - base signature; the URL carries a session id
        pass


def check_budgets(device: str, r: dict) -> list[str]:
    fails = []
    load, play, mem = r.get("load", {}), r.get("play", {}), r.get("memory", {})
    if r.get("stoppedEarly"):
        fails.append(f"play stopped early: {r['stoppedEarly']}")
    if play.get("pageErrors"):
        fails.append(f"{play['pageErrors']} page error(s)")
    if load.get("readyMs", 0) > BUDGETS["ready_ms"]:
        fails.append(f"ready {load['readyMs']} ms > {BUDGETS['ready_ms']} ms")
    idle = (r.get("idle") or {}).get("frameMsP50")
    p95 = (play.get("frameMs") or {}).get("p95")
    if idle and p95 and p95 > idle * BUDGETS["p95_frame_vs_idle"]:
        fails.append(f"p95 frame {p95} ms > {BUDGETS['p95_frame_vs_idle']}x idle cadence ({idle} ms)")
    share = play.get("longFrameShare")
    if share is not None and share > BUDGETS["long_frame_share_pct"]:
        fails.append(f"long frames {share}% > {BUDGETS['long_frame_share_pct']}%")
    dec = (mem.get("decodedImages") or {}).get("mib")
    if not (mem.get("decodedImages") or {}).get("images"):
        fails.append("no images observed (probe could not account for textures)")
    limit = BUDGETS["decoded_images_mib"][device]
    if dec is not None and dec > limit:
        fails.append(f"decoded images {dec} MiB > {limit} MiB")
    return fails


def write_report(spec, out_dir: Path, results: dict[str, dict], fails: dict[str, list[str]]) -> Path:
    lines = [f"# Performance - {spec.data['title']} {spec.data['versions']['game']}", "",
             f"{datetime.now():%Y-%m-%d %H:%M}, development-mode build, local mock RGS. "
             "Emulated devices use this machine's GPU with CPU throttling (main-thread budget, not a phone GPU).", ""]
    for device, r in results.items():
        load, play, mem, idle = r["load"], r["play"], r["memory"], r.get("idle", {})
        res = ", ".join(f"{k} {v['count']} / {v['kib']} KiB" for k, v in sorted(load["resources"].items()))
        verdict = "PASS" if not fails[device] else "FAIL: " + "; ".join(fails[device])
        lines += [
            f"## {device} ({r['viewport']['width']}x{r['viewport']['height']} @{r['viewport']['deviceScaleFactor']}x, CPU {r['cpuThrottle']}x slower) - {verdict}", "",
            f"- Renderer: {load['webglRenderer']}",
            f"- Ready (spin button usable): {load['readyMs']} ms; transferred before ready: {load['transferredKiBAtReady']} KiB ({res})",
            f"- Idle frame cadence: {idle.get('frameMsP50')} ms",
            f"- Play: {play['rounds']} rounds (median {(play['roundMs'] or {}).get('median')} ms), {play['frames']} frames, "
            f"avg {play['avgFps']} FPS, frame ms p50/p95/p99/max {play['frameMs']['p50']}/{play['frameMs']['p95']}/"
            f"{play['frameMs']['p99']}/{play['frameMs']['max']}, long frames {play['longFrames']} ({play['longFrameShare']}%), page errors {play['pageErrors']}",
            f"- Memory: JS heap {mem['jsHeapUsedMiB']} MiB used; decoded images {mem['decodedImages']['mib']} MiB in "
            f"{mem['decodedImages']['images']} files (largest {mem['decodedImages']['largest']['file']}, {mem['decodedImages']['largest']['mib']} MiB)",
            "",
        ]
    lines += ["Budgets: " + json.dumps(BUDGETS), ""]
    path = out_dir / "perf-report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def run(spec, devices: list[str], spins: int, cpu: dict[str, float], skip_build: bool = False) -> int:
    publish = spec.sdk_game_dir / "library" / "publish_files" / "index.json"
    if not publish.exists():
        raise StudioError(f"no publish files; run `studio math {spec.id} --profile development` first")
    node = shutil.which("node")
    if not node:
        raise StudioError("node not found")
    browser = find_browser()
    out_dir = STUDIO_ROOT / "artifacts" / spec.id / "perf"
    build_dir = out_dir / "build"
    out_dir.mkdir(parents=True, exist_ok=True)

    if not skip_build or not (build_dir / "index.html").exists():
        os.environ["STUDIO_BUILD_DIR"] = str(build_dir)
        try:
            code = frontend.run_script(spec, "build", ["--mode", "development"])
        finally:
            os.environ.pop("STUDIO_BUILD_DIR", None)
        if code != 0 or not (build_dir / "index.html").exists():
            raise StudioError(f"development build failed or did not write {build_dir} (does svelte.config.js read STUDIO_BUILD_DIR?)")

    web_port, rgs_port = free_port(), free_port()
    httpd = ThreadingHTTPServer(("127.0.0.1", web_port), functools.partial(_QuietHandler, directory=str(build_dir)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    mock = subprocess.Popen(
        [sys.executable, "-m", "studio_cli", "rgs-mock", spec.id, "--port", str(rgs_port), "--balance", "1000000"],
        cwd=STUDIO_ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    results: dict[str, dict] = {}
    fails: dict[str, list[str]] = {}
    try:
        wait_http(f"http://127.0.0.1:{rgs_port}/")
        for device in devices:
            url = f"http://127.0.0.1:{web_port}/index.html?sessionID=perf-{device}&rgs_url=127.0.0.1:{rgs_port}&lang=en&currency=USD"
            out = out_dir / f"{device}.json"
            cmd = [node, str(PROBE), "--browser", browser, "--url", url, "--out", str(out),
                   "--device", device, "--cpu", str(cpu[device]), "--spins", str(spins)]
            print(f"$ perf-probe {device} (cpu {cpu[device]}x, {spins} rounds)", flush=True)
            if subprocess.call(cmd, cwd=STUDIO_ROOT, stdout=subprocess.DEVNULL) != 0 or not out.exists():
                fails[device] = ["probe failed (see stderr above)"]
                continue
            results[device] = json.loads(out.read_text(encoding="utf-8"))
            fails[device] = check_budgets(device, results[device])
    finally:
        mock.terminate()
        httpd.shutdown()
    report = write_report(spec, out_dir, results, fails) if results else None
    for device in devices:
        print(f"  [{'OK  ' if not fails.get(device) else 'FAIL'}] {device}" + (": " + "; ".join(fails[device]) if fails.get(device) else ""))
    if report:
        print(f"Report: {report.relative_to(STUDIO_ROOT)}")
    return 0 if all(not f for f in fails.values()) and len(results) == len(devices) else 1
