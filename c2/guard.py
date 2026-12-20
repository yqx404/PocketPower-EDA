"""Bench fixture for the first C2. Board axes are X right, Y from USB inwards.
Z=0 is the outer C2 component plane, increasing toward S1. Millimetres.
This is a dimensional jig, not a certified port interlock or a complete case.
"""
from pathlib import Path
import json
import math
import sys

import cadquery as cq
from .design import build, ROW0, SENSOR

ON, OFF = 10.45, 18.95
BOARD_T, GAP, HOST_T = .8, 7, 1.2
HEADER_H=2.54
FACE=-BOARD_T-GAP-HOST_T
LIP=-2.22
PORT=10.25
AXIS=SENSOR[0]+5.18
LOW,HIGH=4.05,5.60
RAMP=-2.25
FLAT=-.53


def block(a,b,c,d,e,f):
    assert a<b and c<d and e<f
    return cq.Solid.makeBox(b-a,d-c,f-e,cq.Vector(a,c,e))


def merged(*items):
    return items[0].fuse(*items[1:]).clean()


def comp(items):
    return cq.Compound.makeCompound(list(items))


def lower():
    items=[]
    for right in [False,True]:
        # The side keys pass below a continuous 2.54 mm header spacer.
        wall=block(-2.5,-.15,-4.1,10,-5.55,5.60)
        keyholes=[block(-2.7,0,y-.85,y+.85,-5.10,-3.38) for y in (3.81,8.89)]
        wall=wall.cut(*keyholes)
        lips=[wall,block(-.28,.36,1.05,10,.04,3.44)]
        if right:
            lips=[q.mirror("YZ",(10.25,0,0)) for q in lips]
        items.extend(lips)
    items.extend([
        block(-2.5,23,-4.1,1.06,3.5,5.60),
        block(-2.5,23,5.4,10,3.5,5.60),
        block(3.25,17.25,.06,1.06,0,3.80),
        block(3.25,17.25,-1.35,-.04,-.72,3.80),
        block(-2.50,5.10,-4.10,10,5.60,7.62),
        block(21.77,23,-4.10,10,5.60,7.62),
        block(5.10,21.77,8.61,10,5.60,7.62),
        block(5.1,7.85,-4.10,-2.97,5.60,7.62),
        block(20.84,21.77,-4.10,-2.97,5.60,7.62)])
    # Relief for the underside of the sliding plate is the gap between both support rails.
    return merged(*items)


def key(right=False):
    side=merged(block(-3.85,-2.5,2.2,10,-5.45,-3.10),
                *[block(-2.65,2.6,y-.64,y+.64,-4.90,-3.56) for y in (3.81,8.89)])
    return side.mirror("YZ",(10.25,0,0)) if right else side


def lid():
    return block(-2.5,23,-4.10,10,7.62,9.12).cut(
        block(ON-1.5,OFF+1.5,5.70,8.03,7.50,9.25)).clean()


def slide(center=0):
    plate=block(-4.95,2.60,-2.75,8.40,HIGH,7.40)
    shield=block(LIP,1.65,-6.65,-4.42,-14.35,7.40)
    neck=block(LIP,1.65,-4.65,-2.63,HIGH,7.40)
    lever=block(-1.5,1.5,5.90,7.83,7.30,10.75)
    cam=(cq.Workplane("XZ",origin=(0,4.38,0))
        .polyline([(RAMP,HIGH),(FLAT,LOW),(1.70,LOW),(1.70,HIGH+.18),(RAMP,HIGH+.18)])
        .close().extrude(2.26).val())
    return merged(plate,shield,neck,lever,cam).translate((center,0,0))


def stack():
    b=build()
    rods=[]
    headers=[]
    for x in [1.36,19.14]:
        headers.append(block(x-1.27,x+1.27,ROW0-1.27,ROW0+19.05,-BOARD_T-HEADER_H,-BOARD_T))
        for i in range(8):
            y=ROW0+2.54*i
            rods.append(block(x-.32,x+.32,y-.32,y+.32,FACE-.85,1.45))
    packages=[]
    heights={"U1":.8,"U2":.6,"S1":3.2,"L1":1.2,"D2":1.2}
    for ref,p in b.parts.items():
        if ref.startswith("J"):
            continue
        x,y,X,Y=p.body.bounds
        packages.append(block(x,X,y,Y,0,heights.get(ref,1.40)))
    return {
        "C2":block(0,20.5,0,25,-BOARD_T,0),
        "Original":block(0,20.5,0,25,FACE,FACE+HOST_T),
        "Connector":block(5.55,14.95,-2.40,5.80,FACE-3.35,FACE),
        "OLED_preview":block(3,17.5,6,17.5,FACE-2.0,FACE),
        "Spacers":comp(headers),"Pins":comp(rods),"Parts":comp(packages),
        "Pack18":block(5.25,17.25,.50,18.50,-6.80,-1.80)}


def volume(a,b):
    return a.intersect(b).Volume()


def prove(fixed,host,mover):
    # Swept volume is a conservative superset of the moving plastic for the full travel.
    sweep=comp([block(ON-4.95,OFF+2.6,-2.75,8.40,HIGH,7.4),
                block(ON+LIP,OFF+1.65,-6.65,-4.42,-14.35,7.40),
                block(ON+LIP,OFF+1.65,-4.65,-2.63,HIGH,7.40),
                block(ON-1.50,OFF+1.50,5.90,7.83,7.40,10.75),
                block(ON+RAMP,OFF+1.7,2.12,4.38,LOW,HIGH)])
    # Test each slab separately so coincident overlapping tools cannot mask a collision.
    for name,shape in {**fixed,"slider":mover}.items():
        if len(shape.Solids())!=1 or not shape.isValid():
            raise ValueError(("Invalid printable",name))
    from itertools import combinations
    pairs=list(combinations(fixed.items(),2))
    pairs.extend((a,b) for a in fixed.items() for b in host.items())
    pairs.extend(((f"travel_{i}",a),b) for i,a in enumerate(sweep.Solids())
                 for b in {**fixed,**host}.items())
    for (n,a),(m,b) in pairs:
        clash=volume(a,b)
        if clash>1e-5:
            raise ValueError((n,m,clash))
    # Metal nose and cable body are gauges only. The compressible lever is separate.
    nose=block(PORT-4.05,PORT+4.05,-15,-2.40,FACE-2.92,FACE-.42)
    plug=block(PORT-6.15,PORT+6.15,-21,-3.80,FACE-4.75,FACE+1.40)
    if any(volume(plug,a)>1e-5 for a in [*fixed.values(),mover.translate((OFF,0,0))]):
        raise ValueError("OFF plug collision")
    if volume(nose,mover.translate((ON,0,0)))<1:
        raise ValueError("ON port is exposed")
    # The switch lever drawing extends at most to x=5.3+7.9, including its base.
    # Use the entire possible body width for a conservative horizontal sweep bound.
    first_possible=SENSOR[0]+7.9-RAMP
    first_block=PORT+4.05-LIP
    if first_possible>=first_block or AXIS-ON<FLAT or AXIS-ON>1.7:
        raise ValueError("Invalid switching sequence")
    for y in (3.81,8.89):
        if min(abs(y-ROW0-i*2.54) for i in range(8))-.32-.64<.25:
            raise ValueError("Key too close to pins")
    return {"state":"nominal solids only","tests":len(pairs),"unexpected_intersections":0,
        "slider_centres_mm":[ON,OFF],"travel_mm":round(OFF-ON,3),
        "press_height_mm":[LOW,round(LOW+7.62-7.40,2)],
        "nominal_flat_tip_x_mm":AXIS,"first_block_x_mm":round(first_block,3),
        "cam_misses_switch_body_above_x_mm":round(first_possible,3),
        "nominal_min_sequence_margin_mm":round(first_block-first_possible,3),
        "plug_width_gauge_mm":12.30,"plug_side_gap_off_mm":round(OFF+LIP-(PORT+6.15),3),
        "metal_gauge_width_mm":8.10,"candidate_packs":[]}


def detail(host):
    """Add holes to the display model after testing the conservative placement envelopes."""
    b=build()
    def drilled(z,height,all_holes):
        slab=(cq.Workplane("XY",origin=(b.w/2,b.h/2,z)).box(b.w,b.h,height,centered=(True,True,False))
              .edges("|Z").fillet(1).val())
        tools=[cq.Solid.makeCylinder(d/2,height+2,cq.Vector(x,y,z-1)) for x,y,d in all_holes]
        return slab.cut(*tools)
    heads=[(p.x,p.y,p.drill) for ref,p in b.pins.items() if ref.startswith(("J1.","J2."))]
    drilled_pads=[(p.x,p.y,p.drill) for p in b.pins.values() if p.drill]
    drills=drilled_pads+b.holes+[(x,y,id_) for net,x,y,od,id_ in b.vias]
    host["C2"]=drilled(-BOARD_T,BOARD_T,drills)
    host["Original"]=drilled(FACE,HOST_T,heads)
    host["Spacers"]=host["Spacers"].cut(*host["Pins"].Solids())
    host["Connector"]=host["Connector"].cut(block(6.0,14.5,-2.6,4,FACE-3.03,FACE-.32))
    return host


def verify_stl(file,shape):
    import struct
    from collections import Counter
    raw=file.read_bytes()
    triangles=struct.unpack_from("<I",raw,80)[0]
    if len(raw)!=84+50*triangles:
        raise ValueError(file)
    edges=Counter()
    vol=0
    for pos in range(84,len(raw),50):
        v=struct.unpack_from("<9f",raw,pos+12)
        pts=[tuple(round(k,5) for k in v[i:i+3]) for i in (0,3,6)]
        for i in range(3):
            edges[pts[i],pts[(i+1)%3]]+=1
        a,b,c=map(cq.Vector,pts)
        vol+=a.dot(b.cross(c))/6
    if abs(vol-shape.Volume())>.001 or any(n!=1 or edges[b,a]!=1 for (a,b),n in edges.items()):
        raise ValueError(("STL is not a closed oriented solid",file,vol,shape.Volume()))
    return dict(triangles=triangles,volume_mm3=round(vol,3),watertight=True)


def export(folder):
    folder.mkdir(exist_ok=True)
    fixed={"bridge":lower(),"left_key":key(),"right_key":key(True),"lid":lid()}
    mover=slide()
    host=stack()
    report=prove(fixed,host,mover)
    for length in (18,20,22):
        pack=block(5.25,17.25,18.50-length,18.50,-6.8,-1.8)
        gap=round(18.50-length+4.42,2)
        for x in [*fixed.values(),mover.translate((ON,0,0)),mover.translate((OFF,0,0)),
                  *[s for k,s in host.items() if not k.startswith("Pack")]]:
            if volume(pack,x)>1e-5:
                raise ValueError(("Pack",length))
        report["candidate_packs"].append({"length_mm":length,"overhang_mm":max(0,length-18.5),
            "blade_gap_mm":gap,"fits_board_outline":length<=18.5})
    report["STL"]={}
    for name,s in {**fixed,"slider":mover}.items():
        # In-assembly orientation. Reorient each independent STL on the build plate.
        if not s.exportStl(str(folder/(name+".stl")),tolerance=.015,angularTolerance=.06,
                           relative=False,parallel=False):
            raise ValueError(name)
        report["STL"][name]=verify_stl(folder/(name+".stl"),s)
    detail(host)
    report["STEP"]={}
    for state,cx in [("ON",ON),("OFF",OFF)]:
        assembly=cq.Assembly(name="C2_"+state)
        lever=block(AXIS-.22,AXIS+.22,2.65,3.85,3.20,LOW if state=="ON" else 5.20)
        parts={**host,**fixed,"LeverEnvelope":lever,"slider":mover.translate((cx,0,0))}
        for tag,s in parts.items():
            col=("#E98A35" if tag=="slider" else "#174A59" if tag in fixed else
                 "#1B9B88" if tag=="C2" else "#3C334F" if tag=="Original" else
                 "#E8CE84" if tag=="Pins" else "#BFC9D3" if tag in ("Pack18","Connector")
                 else "#344657")
            color=cq.Color(*[int(col[i:i+2],16)/255 for i in (1,3,5)])
            assembly.add(s,name=tag,color=color)
        step=folder/("C2-"+state+".step")
        assembly.export(str(step))
        back=cq.importers.importStep(str(step)).val()
        if not back.isValid() or len(back.Solids())!=sum(len(p.Solids()) for p in parts.values()):
            raise ValueError(("STEP round-trip",state))
        report["STEP"][state]={"valid":True,"solids":len(back.Solids())}
    (folder/"checks.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(report)


if __name__=="__main__":
    export(Path(sys.argv[1]))
