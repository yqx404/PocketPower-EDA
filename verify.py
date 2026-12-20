"""Open a generated project in its own JLCEDA Pro session. No save."""
import json
import shutil
import subprocess
import sys
from pathlib import Path


def cli(*args):
    raw = subprocess.check_output([shutil.which("lceda-pro") or "lceda-pro", *args])
    r = json.loads(raw.decode("utf-8-sig"))
    if not r["ok"]:
        raise RuntimeError(r.get("error"))
    return r["value"]


def inspect(path, spec):
    env = cli("doctor")
    if not (env["connected"] and env["versionMatch"]):
        raise RuntimeError("Check CLI and editor versions")
    sid = cli("open", "--headless", "--path", path.resolve().as_posix())["sessionId"]
    try:
        script = Path(__file__).resolve().with_name("read.js")
        data = cli("invoke", "--session", sid, "--code-file", script.as_posix())
        borders = [p for layer, p in data["shapes"] if layer == 11]
        docs = [p for layer, p in data["shapes"] if layer == 13]
        if len(borders) != 1 or len(docs) != 5 or data["notes"] != 6:
            raise ValueError("Unexpected number of primitives")
        def rect(p):
            if len(p) != 7 or p[0] != "R" or p[5] != 0:
                raise ValueError("Expected axis-aligned rectangle")
            return [round(x*.0254, 3) for x in p[1:5]]
        w, h = spec["pcb_w"], spec["pcb_h"]
        if rect(borders[0]) != [0,h,w,h]:
            raise ValueError("Board outline mismatch")
        zones = [rect(p) for p in docs]
        zones.remove([0,round(h+spec["rf"],3),w,spec["rf"]])
        for x,y,dx,dy in zones:
            if x < 0 or x+dx > w+.001 or y > h or y-dy < -.001:
                raise ValueError("Zone outside board")
        return dict(version=env["bridgeVersion"], connected=True, versionMatch=True,
                    outline_mm=[w,h], zones_mm=zones, rf_mm=spec["rf"], notes=data["notes"])
    finally:
        cli("session", "close", "--session", sid)


if __name__ == "__main__":
    print(json.dumps(inspect(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(
        encoding="utf-8-sig"))), indent=2))
