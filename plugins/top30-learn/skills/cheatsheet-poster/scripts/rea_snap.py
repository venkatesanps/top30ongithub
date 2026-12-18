#!/usr/bin/env python3
"""Visual regression for rendered posters with REA (Reverse Engineer Anything, rea-agents).

  rea_snap.py snap SVG_DIR -o SNAP_DIR     screenshot every *.svg through REA, save PNG artifacts
  rea_snap.py diff OLD_SNAP NEW_SNAP [--max-ratio 0.001] [--json]
                                           REA pixel diff per poster; exit 1 if any changed more

How it works: serves SVG_DIR on 127.0.0.1, starts headless Chrome with a throwaway profile and
a loopback-only DevTools port, opens each poster as its own tab, and runs
`rea capture-web-screenshot` (restricted to that one origin) and `rea compare-web-screenshots`.
Nothing leaves the machine. REA runs through npx, which downloads rea-agents into the npm
cache on first use: ask the user before the first run. Override the command with REA_CMD.
"""
import argparse
import http.server
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

REA = os.environ.get("REA_CMD", "npx -y -p node@26 -p rea-agents@6.10.1 -- rea").split()


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def find_chrome():
    for c in (os.environ.get("CHROME"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium", shutil.which("google-chrome"),
              shutil.which("chromium"), shutil.which("chromium-browser")):
        if c and os.path.exists(c):
            return c
    raise SystemExit("needs Chrome or Chromium (set CHROME=/path/to/chrome)")


def rea(*args):
    r = subprocess.run(REA + list(args) + ["--json"], capture_output=True, text=True, timeout=300)
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise SystemExit(f"REA gave no JSON (exit {r.returncode}): {r.stderr[-600:]}")
    if isinstance(d, dict) and d.get("error"):
        raise SystemExit(f"REA error: {d.get('message')} {json.dumps(d.get('details', {}))[:400]}")
    return d


def snap(svg_dir, out_dir):
    svg_dir, out_dir = Path(svg_dir).resolve(), Path(out_dir)
    svgs = sorted(svg_dir.glob("*.svg"))
    if not svgs:
        raise SystemExit(f"no SVGs in {svg_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)
    web = free_port()
    cdp = free_port()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    handler = lambda *a, **k: Quiet(*a, directory=str(svg_dir), **k)  # noqa: E731
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", web), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp(prefix="rea-snap-")
    chrome = subprocess.Popen([find_chrome(), "--headless=new", f"--remote-debugging-port={cdp}",
                               "--remote-debugging-address=127.0.0.1", f"--user-data-dir={prof}",
                               "--hide-scrollbars", "--window-size=1200,2400", "about:blank"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    origin = f"http://127.0.0.1:{web}"
    endpoint = f"http://127.0.0.1:{cdp}"
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(endpoint + "/json/version", timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        for svg in svgs:
            req = urllib.request.Request(f"{endpoint}/json/new?{origin}/{svg.name}", method="PUT")
            target = json.load(urllib.request.urlopen(req, timeout=10))["id"]
            time.sleep(1.0)
            d = rea("capture-web-screenshot", endpoint, target, "--allowed-origins", origin)
            art = d["normalized_result"]["artifact"]
            (out_dir / (svg.stem + ".art.json")).write_text(json.dumps(art))
            print(f"captured {svg.name}: {art.get('bytes')} bytes, sha256 {art.get('sha256', '')[:12]}")
    finally:
        chrome.terminate()
        httpd.shutdown()
        shutil.rmtree(prof, ignore_errors=True)


def diff(old, new, max_ratio, as_json):
    old, new = Path(old), Path(new)
    rows, worst = [], 0
    for a in sorted(old.glob("*.art.json")):
        b = new / a.name
        name = a.name.replace(".art.json", "")
        if not b.exists():
            rows.append({"poster": name, "status": "missing in new"})
            worst = 1
            continue
        r = rea("compare-web-screenshots", str(a), str(b))["normalized_result"]
        ratio = r.get("changed_ratio", 0)
        size = f"{r['before']['width']}x{r['before']['height']} -> {r['after']['width']}x{r['after']['height']}"
        rows.append({"poster": name, "status": r.get("status"), "changed_ratio": ratio, "size": size})
        if r.get("status") != "identical" and (ratio > max_ratio or r["before"] != r["after"]):
            worst = 1
    if as_json:
        print(json.dumps(rows, indent=2))
    else:
        for x in rows:
            print(f"{x['poster']:32} {x['status']:10} {x.get('changed_ratio', 0):.4%}  {x.get('size', '')}")
    return worst


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snap")
    s.add_argument("svg_dir")
    s.add_argument("-o", "--out", required=True)
    s = sub.add_parser("diff")
    s.add_argument("old")
    s.add_argument("new")
    s.add_argument("--max-ratio", type=float, default=0.001)
    s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.cmd == "snap":
        snap(a.svg_dir, a.out)
        return 0
    return diff(a.old, a.new, a.max_ratio, a.json)


if __name__ == "__main__":
    sys.exit(main())
