"""Write a new mechanical study. Never overwrite an existing folder."""
import json
import secrets
import sys
import time
from pathlib import Path
from budget import check


def uid():
    return secrets.token_hex(8)


def js(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def mil(x):
    return round(x / 0.0254, 5)


def make(root, spec):
    result = check(spec)
    if "BOARD_OVERFLOW" in result["issues"]:
        raise ValueError("BOARD_OVERFLOW")
    root.mkdir()
    name = root.name
    b, s, page, pcb, panel, client = [uid() for _ in range(6)]
    t = int(time.time()*1000)
    stamp = dict(updateTime=t, version=str(t), source="")
    profile = dict(boards={b: dict(uuid=b, title=name, zIndex=1)},
        schematics={s: dict(uuid=s, name="Power", board=b, **stamp)},
        sheets={page: dict(uuid=page, title="Concept", schematic_uuid=s, zIndex=1, **stamp)},
        pcbs={pcb: dict(uuid=pcb, title=name, board=b, parent_uuid="", **stamp)},
        panels={panel: dict(uuid=panel, title="Panel1", zIndex=None)},
        blockSymbols={}, owner={}, simSchematics={}, simulations={})
    index = dict(profile=profile, config=dict(defaultSheet=page, settings={}), default_sheet=page)
    (root/(name+".eprj3")).write_text(js(index), encoding="utf8")

    def doc(path, kind, uuid, meta, records=()):
        file = root/path
        file.parent.mkdir(exist_ok=True, parents=True)
        head = dict(docType=kind, client=client, uuid=uuid, updateTime=t,
                    version=str(t), editVersion="4.1.128", user={})
        lines = [js(dict(type="DOCHEAD", ticket=len(records)+2))+"||"+js(head)+"|"]
        for i, (typ, key, data) in enumerate([("META", "META", meta), *records], 1):
            lines.append(js(dict(type=typ, ticket=i, id=key))+"||"+js(data)+"|")
        file.write_text("\n".join(lines)+"\n", encoding="utf8", newline="\n")

    doc("panel/Panel1.epan2", "PANEL", panel, dict(title="Panel1", zIndex=None))
    doc("sch/Power/Power.ecfg", "SCH", s, dict(title="Power", source="", board=b, zIndex=None))
    notes = [name+"    /    CONCEPT ONLY",
             "01    USB VBUS  >  BQ25170  >  protected 1S pack + NTC",
             "02    PACK  >  mechanical switch  >  TPS61023  >  D2  >  LDO input",
             "03    USB present  >  inhibit boost. Verify onboard VBUS diode first.",
             "04    PACK current budget   %d mA" % result["battery_budget_ma"],
             "05    No electrical nets yet. Do not fabricate."]
    texts = [("TEXT", uid(), dict(x=50, y=350-i*42, rotation=0, color="#176B68",
              fontFamily="Arial", fontSize=13, fontWeight=i==0, italic=False, underline=False,
              align="LEFT_BOTTOM", value=line, fillColor="#176B68", zIndex=i+1,
              yAxisDirection="up")) for i,line in enumerate(notes)]
    doc("sch/Power/Concept.esch2", "SCH_PAGE", page,
        dict(title="Concept", schematic=s, source="", zIndex=1), texts)
    w, h = spec["pcb_w"], spec["pcb_h"]
    rec = [("CANVAS", "CANVAS", dict(originX=0, originY=0, unit="mm", gridXSize=5, gridYSize=5))]
    common = dict(partitionId="", groupId=0, locked=False, zIndex=-1, specialColor=None)

    def box(layer, x, y, dx, dy, label="", radius=0):
        rec.append(("POLY", uid(), dict(**common, netName="", layerId=layer,
            width=mil(.1), path=["R", mil(x), mil(y+dy), mil(dx), mil(dy), 0, mil(radius)],
            polyType="NORMAL")))
        if label:
            rec.append(("STRING", uid(), dict(**common, layerId=layer, x=mil(x+dx/2),
                y=mil(y+dy/2), text=label, fontFamily="default", fontSize=mil(.85),
                strokeWidth=mil(.12), bold=0, italic=0, origin="CENTER_MIDDLE",
                angle=0, reverse=False, expansion=0, mirror=False)))
    box(11, 0, 0, w, h, radius=min(1, w/5, h/5))
    box(13, .04*w, .06*h, .40*w, .46*h, "CHG")
    box(13, .48*w, .06*h, .48*w, .60*h, "BOOST")
    box(13, 0, .62*h, .38*w, .25*h, "SW")
    box(13, .48*w, .74*h, .48*w, .20*h, "PADS")
    box(13, 0, h, w, spec["rf"], "RF - KEEP CLEAR")
    doc("pcb/"+name+".epcb2", "PCB", pcb,
        dict(title=name, parent="", source="", board=b, zIndex=None), rec)


if __name__ == "__main__":
    make(Path(sys.argv[2]), json.loads(Path(sys.argv[1]).read_text(encoding="utf8")))

