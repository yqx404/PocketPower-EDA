"""Validate the common RT1 land pattern before emitting the alternate 10 kOhm build."""
import csv
import json
import sys
from pathlib import Path
from openpyxl import load_workbook
from .design import Library, objs
from .check import rows

def require(value,reason):
    if not value:
        raise ValueError(reason)

def variants(root):
    catalog = Library(root)
    fp = catalog.pcb["RT1"][2]["Footprint"]
    require(fp == catalog.pcb["R3"][2]["Footprint"], "R3 and RT1 must use one land pattern")
    require(catalog.pcb["RT1"][1]["layerId"] == catalog.pcb["U1"][1]["layerId"] == 1, "RT1 placement side")
    require(len(objs(catalog.footprint("RT1"),"PAD")) == 2, "RT1 must have two terminals")
    readback = json.loads((root/"readback.json").read_text(encoding="utf8"))
    for key in ("sn","pn"):
        refs,nets = rows(readback[key])
        require("J4" not in refs and len(refs)==14, "Expected RT1 in place of J4")
        require(nets["RT1.1"] == nets["U1.3"] == "TS" and nets["RT1.2"]=="GND", "TS wiring")
        require(sorted(k for k,n in nets.items() if n=="TS")==["RT1.1","U1.3"],"Parallel bias on TS")
        require(nets["J3.1"]=="BAT" and nets["J3.2"]=="GND", "Battery polarity")
    def read(path):
        with path.open(encoding="utf-8-sig",newline="") as stream:
            return list(csv.DictReader(stream))
    table = read(root/"BOM.csv")
    components = {r["Ref"]:r for r in table}
    rt = components["RT1"]
    fixed = components["R3"]
    require(rt["LCSC"]=="C13564" and fixed["LCSC"]=="C25804", "Check part substitutions")
    require(rt["Footprint"]==fixed["Footprint"]=="R0603" and fixed["Display"]=="10kΩ", "0603 10k")
    require(rt["Side"]=="Top" and len(table)==len(components)==14, "Placement count and side")
    keys = ("LCSC","Manufacturer","MPN","Display","3D")
    rt.update({k:fixed[k] for k in keys})
    variant = root/"BOM-fixed-10k.csv"
    with variant.open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    require([x["Ref"] for x,y in zip(read(root/"BOM.csv"),read(variant)) if x!=y]==["RT1"], "Unexpected BOM change")
    workbook=load_workbook(root/"PickAndPlace.xlsx")
    sheet=workbook.active
    fields={c.value:c.column for c in sheet[1]}
    rr={c.value:c.row for c in sheet["A"]}
    require(sheet.cell(rr["RT1"],fields["Layer"]).value=="T","Not top mounted")
    for field in ("Device","Comment","Value","Type","Supplier","Datasheet"):
        sheet.cell(rr["RT1"],fields[field]).value=sheet.cell(rr["R3"],fields[field]).value
    dst=root/"PickAndPlace-fixed-10k.xlsx"
    workbook.save(dst)
    def values(name):
        wb=load_workbook(name,read_only=True)
        result=[tuple(x or "" for x in row) for row in wb.active.values]
        wb.close()
        return result
    old,new=values(root/"PickAndPlace.xlsx"),values(dst)
    require(len(old)==len(new)==15 and [x[0] for x,y in zip(old,new) if x!=y]==["RT1"], "Pick and place rows")
    require(all(x[2:13]==y[2:13] for x,y in zip(old,new)), "Pick and place geometry")
    print("RT1 on top. Same 0603 footprint and placement. Only RT1 changes, C13564 or C25804.")
if __name__=="__main__":
    variants(Path(sys.argv[1]))
