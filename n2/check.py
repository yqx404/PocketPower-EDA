"""Rebuild copper, persist, reopen, compare both netlists and export production layers."""
import argparse
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import cli
from .design import build


def session(folder, refill, export_files, script_name='check'):
    env = cli("doctor")
    if not env["connected"] or not env["versionMatch"]:
        raise RuntimeError("The JLCEDA desktop and CLI versions must match and be connected")
    project, = folder.glob("*.eprj3")
    opened = cli("open", "--headless", "--path", project.resolve().as_posix())
    sid = opened["sessionId"]
    try:
        prelude = (f"const dest={json.dumps(folder.resolve().as_posix())}, "
                   f"refill={json.dumps(refill)}, exportFiles={json.dumps(export_files)};\n")
        script = prelude + Path(__file__).with_name(script_name+".js").read_text(encoding="utf8")
        with TemporaryDirectory() as tmp:
            file = Path(tmp)/"check.js"
            file.write_text(script, encoding="utf8")
            result = cli("invoke", "--session", sid, "--code-file", file.as_posix(), "--timeout", "150000")
        return result
    finally:
        cli("session", "close", "--session", sid)


def rows(netlist):
    refs, pins = {}, {}
    for info in netlist["components"].values():
        attrs = info["props"]
        ref = attrs["Designator"]
        if ref in refs:
            raise ValueError(f"Duplicate reference {ref}")
        refs[ref] = tuple(attrs[k] for k in ("Unique ID", "Footprint", "Device", "Name"))
        for i, p in info["pinInfoMap"].items():
            if str(p["number"]) != i:
                raise ValueError((ref, i, p))
            pins[ref+"."+i] = p["net"]
    return refs, pins


def check(folder, d, phase):
    b = build()
    s, sn = rows(d["sn"])
    p, pn = rows(d["pn"])
    wanted = {tag: pin.net for tag, pin in b.pins.items()}
    counts = dict(stage=phase, parts=len(p), pads=d["pads"], nets=len(set(pn.values())-{""}),
                  erc=len(d["erc"]), drc=d["drc"]["state"], violations=d["drc"]["totalCount"],
                  failed=d["drc"]["failedItems"], ratlines=d["rats"]["total"])
    good = (s == p and {k:a[3] for k,a in p.items()} == {k:a.value for k,a in b.parts.items()}
            and wanted == sn == pn and len(wanted) == d["pads"])
    counts["all_pins_match"] = good
    print(counts, flush=True)
    (folder/(phase+".json")).write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding="utf8")
    if (not good or d["erc"] or counts["drc"]!="passed" or counts["violations"] or counts["failed"]
            or counts["ratlines"] or d["rats"]["items"]):
        raise ValueError(counts)
    if phase == "readback":
        with (folder/"pins.csv").open("w",encoding="utf-8-sig",newline="") as f:
            w = csv.writer(f)
            w.writerow(["Pin","Label","Design","Schematic","PCB","X_mm","Y_mm"])
            for k, pin in b.pins.items():
                w.writerow([k, pin.name, wanted[k], sn[k], pn[k], *pin.pt])
    return counts


def run(folder, refill=True, export=True):
    results=[]
    if refill:
        results.append(check(folder,session(folder,True,False),"fill"))
    results.append(check(folder,session(folder,False,export),"readback"))
    if export:
        for name in ["pcb.png","Gerber.zip","schematic.pdf","netlist.ipc"]:
            if (folder/name).stat().st_size < 100:
                raise ValueError(name)
    (folder/"eda.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf8")
    return results


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("folder",type=Path)
    args.add_argument("--read-only",action="store_true",help="No PCB save or refill")
    args.add_argument("--no-export",action="store_true")
    args.add_argument("--views",action="store_true",help="Export native model and three views")
    opt = args.parse_args()
    run(opt.folder, not opt.read_only, not opt.no_export)
    if opt.views:
        for script in ("step","camera"):
            session(opt.folder,False,True,script)
