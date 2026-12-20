"""Emit self-contained JLCEDA Pro project with local symbol/footprint definitions."""
import csv
import json
from pathlib import Path
import sys

from layout import make, mil, js, uid
from native import record, document, poly, attr, common
from .design import build, SENSOR, ROW0

BASE=Path(__file__).parent
# The columns reflect functional groups, not footprint order.
GROUPS=[
    ("01   /   MODULE + PACK", [["J1","J2"],["J3","J4"]]),
    ("02   /   CHARGE", [["U1"],["R1","R2"],["C1","C2"]]),
    ("03   /   SHUTTER + UVLO", [["S1","R6"],["Q1","R3"],["U3","C6"],["R7"]]),
    ("04   /   BOOST", [["U2","D2"],["L1","C3"],["R4","R5"],["C4","C5"]])
]


def text(sch,x,y,value,size=12,color="#135957"):
    record(sch,"TEXT",dict(x=x,y=y,rotation=0,color=color,fontFamily="Arial",fontSize=size,
        fontWeight=True,italic=False,underline=False,align="LEFT_BOTTOM",value=value,
        fillColor=color,zIndex=1,yAxisDirection="up"))


def locations(sch):
    text(sch,20,955,"POCKET POWER   /   C2      +      20.5 x 25 mm     /     DESIGN REVIEW",21)
    text(sch,20,916,"USB UP    -    Outer component view. J2.1 and J2.2 only. Leave D1 and ME6211 intact.",13)
    text(sch,20,890,"INTERLOCK REQUIRED    -    Never press S1 while a cable can enter the Type-C port.",13,"#A33C15")
    loc={}
    for col,(title,group) in enumerate(GROUPS):
        x=20+col*430
        text(sch,x,830,title,15,"#20436A")
        y=770
        for row in group:
            for j,ref in enumerate(row):
                loc[ref]=(x+85+j*210,y)
            y-=230 if row[0] in ("J1","U1") else 180 if row[0]=="U2" else 115
    text(sch,20,206,"CONTROL SEQUENCE",14)
    for i,msg in enumerate([
        "PORT OPEN     /    S1 released. RUN and EN low. USB powers the host and U1 charges via J3 with J4 thermistor.",
        "PORT BLOCKED     /    S1 closes. Q1 forces TS low. U3 qualifies the pack before enabling U2. D2 feeds VUSB.",
        "D2 blocks external VUSB from BST. The shutter is required to prevent battery power reaching an inserted cable.",
        "1S protected pack only. Verify pin offsets, NTC contact, UVLO cycling, supply transients and shutter travel on a fixture."]):
        text(sch,20,170-i*28,msg,11)
    return loc


def symbol(p,sch,symbols,library,f,d,cid,position):
    ref,value=p.ref,p.value
    sym=uid()
    part="PP_"+ref+".1"
    body=[]
    x,y=position
    depth=len(p.pins)*20
    record(body,"PART",dict(BBOX=[0,-depth,58,0],title=part),part)
    record(body,"RECT",dict(partId=part,groupId="",locked=False,zIndex=1,dotX1=0,dotY1=0,
        dotX2=58,dotY2=-depth,radiusX=0,radiusY=0,rotation=0,strokeColor="#174669",
        strokeStyle="SOLID",fillColor=None,strokeWidth=1,fillStyle="NONE",yAxisDirection="up"))
    fields={"Symbol":sym,"Device":d,"Unique ID":cid,"Add into BOM":"yes","Convert to PCB":"yes",
            "Footprint":f,"Designator":ref,"Name":value}
    inst=record(sch,"COMPONENT",dict(partId=part,x=x,y=y,rotation=0,isMirror=False,
        attrs=dict(Footprints="[]",Devices="[]",DeviceName=None,FootprintName=None,pinClass={},
                   differentialPairClass={},Symbols="[]"),zIndex=len(sch)+1,yAxisDirection="up"))
    for key,val in fields.items():
        place=(x-30,y+14) if key=="Designator" else (x,y+14) if key=="Name" else ()
        attr(sch,key,val,inst,*place,size=10)
    for i,pin in enumerate(p.pins,1):
        yy=10-i*20
        pp=record(body,"PIN",dict(partId=part,groupId="",locked=False,zIndex=i+2,display=True,x=-20,
                  y=yy,length=20,rotation=0,color="#174669",pinShape="NONE",yAxisDirection="up"))
        attr(body,"Pin Name",pin.name,pp,5,yy,part)
        attr(body,"Pin Number",str(i),pp,-16,yy+5,part,size=7)
        attr(body,"Pin Type","Passive",pp,part=part)
        if not pin.net:
            attr(sch,"NO_CONNECT","yes",inst+"-"+pp,x-20,y+yy)
            continue
        wireid=record(sch,"WIRE",dict(zIndex=len(sch)+1))
        record(sch,"LINE",dict(fillColor=None,fillStyle=None,strokeColor="#147558",strokeWidth=1,
            strokeStyle=None,startX=x-20,startY=y+yy,endX=x-80,endY=y+yy,lineGroup=wireid,yAxisDirection="up"))
        attr(sch,"NET",pin.net,wireid,x-78,y+yy+5,color="#99341A")
    symbols.extend(document("SYMBOL",sym,"PP_"+ref,body,description="",tags=[],docType=2))
    fields.pop("Device")
    fields.pop("Unique ID")
    dev=document("DEVICE",d,"PP_"+ref,[],tags=[],images=[],attributes=fields)
    symbols.extend(dev)
    library.extend(dev)


def mount(b,pcb,library,p,f,d,cid,number):
    body=[]
    for i,pin in enumerate(p.pins,1):
        dia=mil(pin.drill)
        hole=dict(holeType="ROUND",width=dia,height=dia) if dia else None
        lands=dict(padType="OVAL" if pin.round_pad else "RECT",width=mil(pin.w),height=mil(pin.h),radius=0)
        record(body,"PAD",dict(groupId=0,netName="",layerId=12 if dia else 1,num=str(i),
            centerX=mil(pin.x-p.x),centerY=mil(p.y-pin.y),padAngle=0,hole=hole,defaultPad=lands,
            specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=True,padType="NORMAL",
            topSolderExpansion=mil(.04) if p.ref=="U2" else None,bottomSolderExpansion=None,
            topPasteExpansion=None,bottomPasteExpansion=None,
            locked=False,zIndex=i,connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0),"e"+str(i))
    if p.ref=="S1":
        for x,y,dia in b.holes:
            record(body,"FILL",dict(**common,netName="",layerId=12,width=.2,fillStyle="SOLID",
                path=[["CIRCLE",mil(x-p.x),mil(p.y-y),mil(dia/2)]],isBridgingCopper=False,
                networkList=[],preNet="",refs=None,specialColor=None))
    library.extend(document("FOOTPRINT",f,"PP_"+p.ref+"_"+p.package,body,description="C2",tags=[]))
    fields={"Name":p.value,"Channel ID":f"$1I{number}","Unique ID":cid,
            "DeviceName":js(dict(name=p.value,uuid=d,source=""))}
    k=record(pcb,"COMPONENT",dict(**common,layerId=1,x=mil(p.x),y=mil(b.h-p.y),angle=0,
             attrs=fields,specialColor=None,pinSwap=False,pinSwapInfo={},footprintPrimitives=True))
    for key,val in [("Footprint",f),("Designator",p.ref),("Device",d)]:
        record(pcb,"ATTR",dict(partitionId="",groupID=0,parentId=k,layerId=3,x=None,y=None,
            key=key,value=val,keyVisible=False,valueVisible=False,fontFamily="default",fontSize=35,
            strokeWidth=5,bold=0,italic=0,origin="LEFT_BOTTOM",angle=0,reverse=False,
            expansion=0,mirror=False,locked=False,zIndex=20,specialColor=None))
    for i,pin in enumerate(p.pins,1):
        record(pcb,"PAD_NET",dict(partitionId="",padNet=pin.net,padLen=None,
            propagationDelay=None,attrsMap={}),js(["PAD_NET",k,str(i),"e"+str(i)]))


def graphics(b,pcb):
    def label(x,y,name,size=.8,z=3):
        record(pcb,"STRING",dict(**common,layerId=z,x=mil(x),y=mil(b.h-y),text=name,
            fontFamily="default",fontSize=mil(size),strokeWidth=mil(.13),bold=0,italic=0,
            origin="CENTER_MIDDLE",angle=0,reverse=False,expansion=0,mirror=False,specialColor=None))
    # Assembly rectangles stay on the drawing layer.
    for part in b.parts.values():
        x0,y0,x1,y1=part.body.bounds
        poly(pcb,13,x0,b.h-y0,x1-x0,y1-y0)
        label(part.x,part.y,part.ref,.64,13)
    poly(pcb,13,3,6,14.5,6)
    label(10.25,19.60,"RF / NO COPPER",.7,13)
    label(10.25,1.00,"USB   /   GUARD",.71)
    label(17.66,1.02,"5V",.74)
    label(17.68,5.08,"G",.7)
    label(10.25,21.26,"POCKET  C2",1.45)
    label(10.25,23.43,"USB LOCK REQUIRED",.78)
    label(3.6,5.75,"T",.72)
    label(3.58,11.83,"+",.74)
    label(3.58,16.62,"-",.8)
    label(16.8,8.55,"K",.70)
    label(13.95,9.50,"1",.62)
    label(10.13,12.63,"1",.63)
    label(5.55,11.55,"1",.63)
    label(7.18,5.3,"1",.62)
    label(15.8,17.35,"1S 4V2",.81)


def generate(root):
    b=build()
    issues,summary=b.audit()
    if issues:
        raise ValueError(issues)
    make(root,json.loads((BASE/"config.json").read_text()))
    pcb,sch,library,symbols=[],[],[],[]
    for n in sorted({p.net for p in b.pins.values()}):
        record(pcb,"NET",dict(netType=None,specialColor=None,retLine=True,differentialName=None,
            isPositiveNet=False,equalLengthGroupName=None),js(["NET",n]))
    poly(pcb,11,0,b.h,b.w,b.h,1)
    loc=locations(sch)
    if set(loc)!=set(b.parts):
        raise ValueError(set(loc)^set(b.parts))
    for i,p in enumerate(b.parts.values(),1):
        f,d,cid=uid(),uid(),uid()[:8].upper()
        mount(b,pcb,library,p,f,d,cid,i)
        symbol(p,sch,symbols,library,f,d,cid,loc[p.ref])
    graphics(b,pcb)
    for net,width,layer,(x,y),(u,v) in b.tracks:
        record(pcb,"LINE",dict(**common,netName=net,layerId=layer,startX=mil(x),
            startY=mil(b.h-y),endX=mil(u),endY=mil(b.h-v),width=mil(width)))
    for n,x,y,od,hole in b.vias:
        record(pcb,"VIA",dict(partitionId="",groupId=0,netName=n,ruleName="",centerX=mil(x),
            centerY=mil(b.h-y),holeDiameter=mil(hole),viaDiameter=mil(od),viaType="NORMAL",
            topSolderExpansion=None,bottomSolderExpansion=None,locked=False,unusedInnerLayers=[],propagationDelay=0))
    record(pcb,"POUR",dict(**common,netName="GND",layerId=2,width=.2,name="GND",order=1,
           path=[["R",mil(1.1),mil(b.h-1.1),mil(b.w-2.2),mil(17.75),0,mil(.75)]],
           pourType=dict(pourType="SOLID",fineness=8),keepIsland=False))
    for path,lib,body in [(next(root.glob("pcb/*.epcb2")),library,pcb),
                          (next(root.glob("sch/*/*.esch2")),symbols,sch)]:
        head=path.read_text(encoding="utf8").splitlines()[:2]
        path.write_text("\n".join(lib+head+body)+"\n",encoding="utf8",newline="\n")
    with (root/"assembly.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["Ref","Value","Package","X_mm","Y_from_USB_mm","Pin_1_X","Pin_1_Y","Networks"])
        for r,p in b.parts.items():
            writer.writerow([r,p.value,p.package,p.x,p.y,*p.pins[0].pt,
                " ".join(pin.net or "-" for pin in p.pins)])
    print(len(b.parts),len(b.pins),summary)


if __name__=="__main__":
    generate(Path(sys.argv[1]))

