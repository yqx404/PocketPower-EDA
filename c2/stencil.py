"""Derive an optional split-window stencil. Never modify the editor's Gerber.zip."""
from pathlib import Path
import json
import re
import sys

from shapely.geometry import box
from shapely import union_all
from .cam import layer, read
from .design import build


def split(folder):
    b=build()
    ep=b.pins["U1.9"]
    raw=read(folder)["Gerber_TopPasteMaskLayer.GTP"]
    x=round(ep.x*1e5)
    y=round((b.h-ep.y)*1e5)
    if "%FSLAX45Y45*%" not in raw or "%MOMM*%" not in raw or (ep.w,ep.h)!=(.9,1.6):
        raise ValueError("Unexpected aperture or units")
    name=f"G01X{x}Y{y}D03*"
    if raw.count(name)!=1:
        raise ValueError("Ambiguous or missing U1.9")
    aperture=max(int(n) for n in re.findall(r'%ADD(\d+)',raw))+1
    if raw.count("G75*")!=1:
        raise ValueError("Unexpected Gerber mode")
    prefix=raw[:raw.index(name)]
    prior=re.findall(r"G54D(\d+)\*",prefix)[-1]
    replacement="\n".join([
        "G04 Pocket C2 - optional WSON thermal paste split - U1 pin 9*",
        f"G54D{aperture}*",
        f"G01X{x}Y{y-45000}D03*",
        f"G01X{x}Y{y+45000}D03*",
        f"G54D{prior}*"])
    txt=raw.replace("G75*",f"%ADD{aperture}R,0.9X0.7*%\nG75*").replace(name,replacement)
    original=union_all([s for _,s in layer(raw)])
    apertures=[s for _,s in layer(txt)]
    changed=union_all(apertures)
    cx,cy=x/1e5,y/1e5
    strip=box(cx-.45,cy-.1,cx+.45,cy+.1)
    if (len(apertures)!=54 or abs(original.area-changed.area-.18)>1e-6
            or original.symmetric_difference(changed).symmetric_difference(strip).area>1e-6
            or changed.difference(original).area>1e-6):
        raise ValueError("Changes outside the target strip")
    pad=box(cx-.45,cy-.8,cx+.45,cy+.8)
    windows=[s for s in apertures if pad.intersection(s).area>1e-5]
    if len(windows)!=2 or any(abs(s.area-.63)>1e-6 for s in windows):
        raise ValueError("Expected two 0.90 x 0.70 mm apertures")
    results=dict(pad="U1.9",stencil_apertures=len(apertures),other_apertures_unchanged=52,
                 windows_mm=[[.90,.70],[.90,.70]],web_mm=.20,
                 coverage_percent=round(changed.intersection(pad).area/pad.area*100,2),
                 removed_mm2=.18)
    out=folder/"stencil-only"
    out.mkdir(exist_ok=True)
    (out/"C2-split.GTP").write_text(txt,encoding="ascii",newline="\n")
    (out/"audit.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf8")
    print(results)
    return results


if __name__=="__main__":
    split(Path(sys.argv[1]))
