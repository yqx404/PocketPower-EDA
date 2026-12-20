"""Independently trace the exported N2 Gerbers. Gerbonara 1.5 and Shapely 2."""
import json
import math
import re
from pathlib import Path
from itertools import combinations
from zipfile import ZipFile
import sys

from gerbonara import graphic_primitives as gp
from gerbonara.rs274x import GerberFile
from gerbonara.utils import MM
from shapely import union_all, get_parts
from shapely.geometry import Polygon, LineString, Point, box
from shapely.affinity import affine_transform

from .design import build


def path(obj):
    if isinstance(obj, gp.Line):
        return [(obj.x1,obj.y1), (obj.x2,obj.y2)]
    return list(gp.approximate_arc(obj.cx,obj.cy,obj.x1,obj.y1,
                                 obj.x2,obj.y2,obj.clockwise,max_error=.0002))


def shape(o):
    if not o.polarity_dark:
        raise ValueError("Unknown clear primitive in the N2 export")
    if isinstance(o, gp.Circle):
        return Point(o.x,o.y).buffer(o.r,quad_segs=48)
    if isinstance(o, gp.Rectangle):
        c,s = math.cos(o.rotation), math.sin(o.rotation)
        return affine_transform(box(-o.w/2,-o.h/2,o.w/2,o.h/2),[c,s,-s,c,o.x,o.y])
    if isinstance(o, (gp.Line,gp.Arc)):
        return LineString(path(o)).buffer(o.width/2,quad_segs=32)
    if isinstance(o, gp.ArcPoly):
        coords=[]
        for p,q,(cw,cen) in o.segments:
            if cw is None:
                coords.append(p)
            else:
                coords.extend(gp.approximate_arc(*cen,*p,*q,cw,max_error=.0002))
        return Polygon(coords).buffer(0)
    raise TypeError(type(o))


def layer(file):
    g=GerberFile.from_string(file)
    for obj in g.objects:
        parts = list(obj.to_primitives(unit=MM))
        if not parts:
            raise ValueError(obj)
        yield obj,union_all([shape(p) for p in parts])


def holes(data,h):
    if 'METRIC,LZ,0000.00000' not in data:
        raise ValueError("Unknown drill file units")
    tools={}
    result=[]
    for row in data.splitlines():
        if match:=re.fullmatch(r"(T\d+)C([.\d]+)",row):
            tools[match[1]]=float(match[2])
        elif row in tools:
            dia=tools[row]
        elif match:=re.fullmatch(r"X([-\d.]+)Y([-\d.]+)",row):
            result.append((float(match[1]),round(h-float(match[2]),5),dia))
        elif match:=re.fullmatch(r"X([-\d.]+)Y([-\d.]+)G85X([-\d.]+)Y([-\d.]+)",row):
            x,y,u,v=map(float,match.groups())
            assert abs(x-u)<.0001 and abs(y-v-.5)<.0002 or abs(x-u)<.0001 and abs(v-y-.5)<.0002
            assert abs(dia-.9)<.0001
            result.append((x,round(h-(y+v)/2,5),round(dia+abs(y-v),5)))
        elif row and not row.startswith((";","METRIC","%","M48","M30","G05","G90")):
            raise ValueError(row)
    return sorted(result)


def read(folder):
    with ZipFile(folder/'Gerber.zip') as z:
        return {name:z.read(name).decode("utf8") for name in z.namelist()
                if name.endswith((".GKO",".GTL",".GBL",".GTS",".GBS",".GTO",".GBO",
                                  ".GTP",".DRL",".json"))}


def layers(folder):
    files=read(folder)
    b=build()
    def lookup(suffix):
        one,=[v for k,v in files.items() if k.endswith('.'+suffix)]
        return one
    def flip(geom):
        return affine_transform(geom,[1,0,0,-1,0,b.h])
    outline=GerberFile.from_string(lookup("GKO"))
    border=[]
    for group in outline.objects:
        for item in group.to_primitives(unit=MM):
            pts=path(item)
            if border and math.dist(pts[0],border[-1])>1e-5:
                raise ValueError("Outline gap")
            # Eliminate trig roundoff at tangent joins without repairing a bad profile.
            border.extend((round(x,7),round(y,7)) for x,y in pts)
    if math.dist(border[0],border[-1])>1e-5:
        raise ValueError("Open outline")
    outline=flip(Polygon(border))
    doc={"outline":outline}
    for k in ("GTL","GBL","GTS","GBS","GTO","GBO","GTP"):
        raw=lookup(k)
        doc[k]=[flip(geom) for obj,geom in layer(raw)]
        if k in ("GTL","GBL"):
            split=raw.index("G04 Pad Start*")
            flags=raw[:split].count("G36")
            if flags:
                partial=raw[:split]+"M02*\n"
                doc["ground"]=[flip(geom) for _,geom in layer(partial)]
            start=raw.index("G04 Track Start*")
            prior=len(list(layer(raw[:start]+"M02*\n")))
            doc[k+"_tracks"]=doc[k][prior:]
    doc["holes"]=holes(files["Drill_PTH_Through.DRL"],b.h)
    doc["vias"]=holes(files["Drill_PTH_Through_Via.DRL"],b.h)
    doc["npth"]=holes(files["Drill_NPTH_Through.DRL"],b.h) if "Drill_NPTH_Through.DRL" in files else []
    doc["probe"]=json.loads(files["FlyingProbeTesting.json"])
    return doc


def connectivity(b,doc,errors):
    # Cut all drills. Join connected copper polygons through plated barrels only.
    cuts=union_all([(LineString([(x,y-.25),(x,y+.25)]).buffer(.45,quad_segs=48) if abs(d-1.4)<1e-4 else Point(x,y).buffer(d/2,quad_segs=48)) for x,y,d in doc["holes"]+doc["npth"]])
    regions=[list(get_parts(union_all(doc[z])-cuts)) for z in ("GTL","GBL")]
    parent={(z,i):(z,i) for z in [0,1] for i in range(len(regions[z]))}
    def root(k):
        while parent[k]!=k:
            k=parent[k]
        return k
    def hit(z,x,y,via=0):
        q=Point(x,y)
        indexes=[i for i,f in enumerate(regions[z]) if f.distance(q)<=via/2+.0002]
        if len(indexes)!=1:
            raise ValueError(f"Unexpected copper at {z,x,y,via} -> {indexes}")
        return (z,indexes[0])
    for x,y,d in doc["holes"]:
        a,c=[hit(z,x,y,d) for z in [0,1]]
        parent[root(c)]=root(a)
    names={}
    bucket={}
    for item,p in b.pins.items():
        name=p.net or "NC_"+item
        node=root(hit(0,p.x,p.y,p.drill))
        names.setdefault(name,set()).add(node)
        bucket.setdefault(node,set()).add(name)
    for n,x,y,od,d in b.vias:
        node=root(hit(0,x,y,d))
        bucket.setdefault(node,set()).add(n)
        names.setdefault(n,set()).add(node)
    for n,items in names.items():
        if len(items)!=1:
            errors.append(f"Open {n} {sorted(items)}")
    for node,items in bucket.items():
        if len(items)!=1:
            errors.append(f"Short {node} {sorted(items)}")
    floating={root(q) for q in parent if root(q) not in bucket}
    nearest=min(regions[z][a].distance(regions[z][c]) for z in [0,1]
                for a,c in combinations(range(len(regions[z])),2) if root((z,a))!=root((z,c)))
    if floating:
        errors.append(f"Orphans {sorted(floating)}")
    if nearest<.14:
        errors.append(f"Spacing {nearest}")
    return {"physical_groups":len(bucket),"floating":len(floating),"different_net_gap_mm":round(nearest,4)}


def probes(b,data):
    if data["lengthUnit"]!="mil":
        raise ValueError("Unsupported probe units")
    # v4.1.128 repeats each DIP pin twice with the same T marker.
    # Treat these as duplicate records. Check actual layer spans in the copper graph.
    seen={}
    anon={}
    for r in data["pins"]["rows"]:
        tag=r[1].replace("_",".")
        p=b.pins[tag]
        if p.net:
            if r[6]!=p.net:
                raise ValueError((tag,p.net,r[6]))
        else:
            if not r[6].startswith("NET_") or anon.setdefault(r[6],tag)!=tag:
                raise ValueError(("Unconnected pin",tag,r[6]))
        if math.dist((r[2]*.0254,b.h-r[3]*.0254),p.pt)>.00085:
            raise ValueError(("Position",tag))
        if abs(max(r[11],r[12])*.0254-p.drill)>.00085:
            raise ValueError(("Drill",tag))
        if tag in seen and (not p.drill or seen[tag]!=r[1:]):
            raise ValueError(("Inconsistent probe data",tag))
        seen[tag]=r[1:]
    if set(seen)!=set(b.pins):
        raise ValueError(set(seen)^set(b.pins))
    return len(seen)


def ipc(b,folder):
    """Cross-check the micrometre coordinates and all assigned names in this IPC-D-356A dialect."""
    lines=(folder/"netlist.ipc").read_text(encoding="utf8").splitlines()
    if "P  UNITS  CUST 1" not in lines:
        raise ValueError("Unknown IPC units")
    seen=set()
    vias=list(b.vias)
    for row in lines:
        if not row.startswith(("317","327")):
            continue
        net=row[3:20].strip()
        ref=row[20:26].strip()
        x,y=int(row[42:49])*.001,b.h-int(row[50:57])*.001
        if ref=="VIA":
            v,=[v for v in vias if v[0]==net and math.dist(v[1:3],(x,y))<.002]
            vias.remove(v)
            continue
        tag=ref+"."+row[27:31].strip()
        p=b.pins[tag]
        if (tag in seen or (p.net or "N/C")!=net or math.dist(p.pt,(x,y))>.002
                or row.startswith("317")!=bool(p.drill)):
            raise ValueError(("IPC mismatch",tag,net))
        seen.add(tag)
    if seen!=set(b.pins) or vias:
        raise ValueError(("Missing IPC",seen^set(b.pins),vias))
    return len(seen)+len(b.vias)


def audit(folder):
    b=build()
    doc=layers(folder)
    errors=[]
    metrics={}
    def require(condition,msg):
        if not condition:
            errors.append(msg)
    edge=doc["outline"]
    require(edge.is_valid and edge.hausdorff_distance(b.edge)<.001,"Outline")
    metrics["board_mm"]=[round(a,4) for a in edge.bounds[2:]]
    via_list=sorted([(x,y,d) for n,x,y,diam,d in b.vias])
    plated=sorted([(p.x,p.y,p.drill) for p in b.pins.values() if p.drill]+via_list)
    require(len(plated)==len(doc["holes"]) and all(math.dist(p,q)<.0006 for p,q in zip(plated,doc["holes"])),"PTH drill data")
    require(via_list==doc["vias"],"Via drill data")
    require(sorted(b.holes)==doc["npth"],"Locating holes")
    metrics.update(plated=len(plated)-len(via_list),vias=len(via_list),npth=len(doc["npth"]))
    metrics["probe_contacts"]=probes(b,doc['probe'])
    copper=union_all(doc["GTL"]+doc["GBL"])
    metrics["ipc_contacts_including_vias"]=ipc(b,folder)
    metrics.update(connectivity(b,doc,errors))
    def padshape(k,p):
        if k in ("SW1.7","SW1.8"):
            return LineString([(p.x,p.y-.25),(p.x,p.y+.25)]).buffer(.90,quad_segs=48)
        return p.shape
    expected=union_all([padshape(k,p) for k,p in b.pins.items()]+[bit.shape for bit in b.copper() if bit.kind in ("track","via")])
    require(expected.difference(copper.buffer(.003)).area<1e-5,"Missing copper at design features")
    require(copper.disjoint(b.rf),"RF clearance")
    metrics["rf_copper_mm2"]=round(copper.intersection(b.rf).area,5)
    for key,group,limit in [
        ("all_copper",copper,.55),("tracks",union_all(doc["GTL_tracks"]+doc["GBL_tracks"]),1),
        ("plane",union_all(doc["ground"]),1)]:
        gap=group.distance(edge.boundary)
        metrics[key+"_to_edge_mm"]=round(gap,4)
        require(edge.contains(group) and gap>=limit-1e-4,key+" edge gap")
    silks=union_all(doc["GTO"])
    mask=union_all(doc["GTS"])
    metrics["silk_mask_gap_mm"]=round(silks.distance(mask),4)
    bottom_silk=union_all(doc["GBO"])
    metrics["back_silk_gap"]=round(bottom_silk.distance(union_all(doc["GBS"])),5)
    require(silks.distance(mask)>.0 and metrics["back_silk_gap"]>0,"Silk overlaps mask")
    bad=[tag for tag,p in b.pins.items() if padshape(tag,p).buffer(.05).distance(silks)<.0999]
    metrics["catalog_silk_within_0_1_mm"]=bad
    stencil=union_all(doc["GTP"])
    smd=[p for p in b.pins.values() if not p.drill]
    metrics["paste_apertures"]=len(doc["GTP"])
    metrics["mask_apertures"]=[len(doc["GTS"]),len(doc["GBS"])]
    require(len(doc["GTP"])==len(smd) and mask.covers(stencil),"Stencil count or containment")
    bottom_mask=union_all(doc["GBS"])
    for k,p in b.pins.items():
        require(mask.covers(padshape(k,p)),"Top mask "+k)
        if p.drill:
            require(bottom_mask.covers(padshape(k,p)),"Bottom mask "+k)
        else:
            frac=p.shape.intersection(stencil).area/p.shape.area
            require(.5<frac<1.001,"Paste ratio "+k)
    for x,y,dia in via_list:
        hole=Point(x,y).buffer(dia/2)
        require(hole.disjoint(stencil) and hole.disjoint(mask),"Via in pad")
    for x,y,dia in doc["npth"]:
        require(Point(x,y).distance(copper)-dia/2>=.24,"NPTH clearance")
    metrics["errors"]=errors
    (folder/"cam.json").write_text(json.dumps(metrics,indent=2)+"\n",encoding="utf8")
    print(metrics)
    if errors:
        raise ValueError(errors)
    return metrics


if __name__=="__main__":
    audit(Path(sys.argv[1]))
