"""Arrange native catalog instances, keep symbols, pads, 3D, BOM and library links."""
from pathlib import Path
from copy import deepcopy
import csv, json, sys
from layout import make, mil, js
from native import record, poly, attr, common
from .design import build, Library, LAYOUT, objs, SUPPLY

ORDER="J1 J2 SW1 U2 C3 C4 U1 C1 C2 R1 R2 R3 J3 RT1".split()
def add_native(dst,src,lib,r,loc,sch):
    key,body,att=(lib.sch if sch else lib.pcb)[r]
    x,y,ang,*extra=loc
    body=deepcopy(body)
    if sch:
        body.update(x=x,y=y,rotation=ang)
    else:
        body.update(x=mil(x),y=mil(25-y),angle=ang)
        body["attrs"]["Channel ID"]="$1I"+str(ORDER.index(r)+1)
        body["attrs"]["Name"]=lib.value(r)
    record(dst,"COMPONENT",body,key)
    for k,v in objs(src,"ATTR"):
        if v["parentId"]!=key:continue
        v=v.copy()
        field=v["key"]
        if sch and field=="Name":v["value"]=lib.value(r)
        if sch and field=="PCB Layer":v["value"]="BottomLayer" if r in ("J1","J2") else "TopLayer"
        if sch and field in ("Designator","Name"):
            xx,yy=extra[0 if field=="Designator" else 1]
            v.update(x=x+xx,y=y+yy,fontSize=10 if field=="Designator" else 9,
                     align="LEFT_MIDDLE",color="#143961" if field=="Designator" else "#31526A",
                     fontWeight=field=="Designator",rotation=0)
        elif not sch and field=="Designator":
            xx,yy,size=IDS[r]
            v.update(x=mil(xx),y=mil(25-yy),angle=0,mirror=False,
                     origin="CENTER_MIDDLE",strokeWidth=mil(.126),fontSize=mil(size))
        record(dst,"ATTR",v,k)
    if sch:
        for i,(pp,name,data) in lib.pinlist(r).items():
            if LAYOUT[r][-1][i-1]:continue
            px,py=data["x"],data["y"]
            for _ in range(ang//90):px,py=-py,px
            attr(dst,"NO_CONNECT","yes",key+"-"+pp,x+px,y+py)
    else:
        for i,rec in objs(src,"PAD_NET"):
            _,owner,num,pad=json.loads(i)
            if owner==key:record(dst,"PAD_NET",dict(rec,padNet=LAYOUT[r][-1][int(num)-1]),i)
def wire(dst,net,points,label=None):
    group=net
    for (x,y),(u,v) in zip(points,points[1:]):
        assert (x==u) != (y==v),(net,points)
        record(dst,"LINE",dict(fillColor=None,fillStyle=None,strokeColor="#147558",strokeWidth=1,
                              strokeStyle=None,startX=x,startY=y,endX=u,endY=v,lineGroup=group,yAxisDirection="up"))

def text(dst,x,y,value,size=11,color="#165E61",bold=True):
    record(dst,"TEXT",dict(x=x,y=y,rotation=0,color=color,fontFamily="Arial",fontSize=size,
           fontWeight=bold,italic=False,underline=False,align="LEFT_MIDDLE",value=value,
           fillColor=color,zIndex=1,yAxisDirection="up"))
def sheet(dst,lib):
    ink="#18354D";muted="#3E596C";accent="#0B746A";warn="#AA3D20"
    def line(x,y,u,v,wide=1):
        record(dst,"RECT",dict(groupId="",locked=False,zIndex=1,dotX1=x,dotY1=y,dotX2=u,dotY2=v-.6,
             radiusX=0,radiusY=0,rotation=0,strokeColor="#A5BFC6",strokeStyle="SOLID",
             fillColor=None,strokeWidth=wide,fillStyle="NONE",yAxisDirection="up"))
    line(4,697,1112,2,1.3)
    line(25,635,1090,635)
    def title(x,y,tag,s,end):
        text(dst,x,y,tag,13,accent)
        text(dst,x+33,y,s,13,ink)
        line(x,y-15,end,y-15)
    def note(x,y,s,color=muted):text(dst,x,y,s,10,color,False)
    text(dst,24,660,"PocketPower   /   N2A",24,ink)
    text(dst,355,660,"1S     +     Shared VBUS     /     No boost",14,accent)
    text(dst,893,660,"BENCH ONLY    /    01",14,warn)
    title(25,605,"01","Host headers   /   Two-pole disconnect",532)
    title(580,605,"02","Battery to system   /   Ideal diode",1090)
    title(25,344,"03","Single-cell charger   /   4.20 V,  52 mA nominal",691)
    title(735,344,"04","Protected pack   /   TS option",1090)
    header=(0,(-10,58),(-32,-57))
    part=(270,(14,5),(14,-9))
    loc={"J1":(78,486,*header),"J2":(235,486,*header),
         "SW1":(397,486,0,(44,7),(44,-8)),
         "U2":(830,495,0,(-30,50),(-30,36)),"C3":(664,463,*part),"C4":(988,463,*part),
         "U1":(338,207,0,(-35,61),(-35,46)),
         "C1":(93,164,*part),"C2":(557,164,*part),"R1":(195,164,*part),"R2":(475,164,*part),
         "R3":(640,164,90,(14,5),(14,-9)),"J3":(842,232,0,(-10,29),(-36,-26)),
         "RT1":(945,235,270,(14,6),(14,-9))}
    assert loc.keys()==LAYOUT.keys()
    def grid(x):return 5*round(x/5)
    for r,(x,y,*cfg) in loc.items():add_native(dst,lib.q,lib,r,(grid(x),grid(y),*cfg),True)
    groups={}
    def w(n,*points,at=None):
        points=[(grid(x),grid(y))for x,y in points]
        if at:
            group=record(dst,"WIRE",dict(zIndex=len(dst)+1))
            attr(dst,"NET",n,group,*at,color="#96351A",size=9)
        else:
            ids={groups[(n,p)]for p in points if (n,p) in groups}
            assert len(ids)==1,(n,points)
            group=ids.pop()
        for p in points:groups[(n,p)]=group
        wire(dst,group,points)
    w("VBUS",(215,521),(145,521),at=(146,528))
    w("HOST_GND",(215,511),(145,511),(145,489),at=(146,482))
    w("VBUS",(377,516),(377,555),(315,555),at=(316,562))
    w("BUS",(397,516),(397,555),(478,555),at=(450,562))
    w("HOST_GND",(377,456),(377,425),(304,425),at=(305,432))
    w("GND",(397,456),(397,425),(478,425),at=(451,432))
    note(25,387,"J2.1 = USB VBUS     /     J2.2 = return     /     OFF opens both paths. Other pins float.")
    w("BAT",(606,505),(664,505),(747,505),(790,505),at=(608,512))
    w("BAT",(664,505),(664,483))
    w("BAT",(747,505),(747,485),(790,485))
    w("BUS",(870,505),(988,505),(1052,505),at=(1023,512))
    w("BUS",(988,505),(988,478))
    w("GND",(664,443),(664,424),(770,424),(988,424),(988,448),at=(785,431))
    w("GND",(790,495),(770,495),(770,424))
    note(580,387,"U2 blocks BUS to BAT. The host USB connector stays live on battery power.",warn)
    w("BUS",(45,217),(93,217),(293,217),at=(47,224))
    w("BUS",(93,217),(93,184))
    w("ISET",(293,207),(195,207),(195,184),at=(197,214))
    w("TS",(293,197),(260,197),(260,162),at=(268,161))
    w("GND",(93,144),(93,115),(195,115),(284,115),(475,115),(557,115),(557,144),at=(316,122))
    w("GND",(293,187),(284,187),(284,115))
    w("GND",(195,144),(195,115))
    w("GND",(475,144),(475,115))
    w("GND",(383,227),(407,227),(407,257),at=(413,257))
    w("BAT",(383,217),(557,217),(640,217),(640,184),at=(566,224))
    w("BAT",(557,217),(557,184))
    w("VSET",(383,207),(475,207),(475,184),at=(432,214))
    w("PG_N",(383,197),(407,197),(407,162),at=(414,161))
    w("PG_N",(640,144),(640,115),at=(647,115))
    note(25,83,"R3 pulls PG_N to BAT for probing only. Do not connect PG_N to a 3.3 V GPIO.")
    w("BAT",(820,235),(755,235),at=(759,242))
    w("GND",(820,225),(755,225),at=(759,218))
    w("TS",(945,255),(945,285),(1000,285),at=(966,292))
    w("GND",(945,215),(945,190),(1000,190),at=(966,197))
    note(735,158,"J3.1   +    /    J3.2   -       Protected 1S Li-ion, 4.20 V")
    note(735,134,"RT1    Fit one 0603 part only.    10 kOhm at 25 C.")
    note(735,111,"NTC   Senses PCB temperature. Verify cell tracking.")
    note(735,88,"FIXED   10 kOhm disables temperature sensing.",warn)
    line(25,58,1090,58)
    text(dst,25,29,"NO PC USB",13,warn)
    text(dst,141,29,"The shared 5 V pin can backfeed a cable. Use a reverse-blocked bench source.",11,ink)
    text(dst,932,29,"20.50 x 25.00 mm",11,accent)
IDS={"J1":(3.6,2.5,.72),"J2":(16.6,3.50,.72),"U1":(8.55,14.87,.72),"U2":(16.5,7.6,.70),
     "SW1":(5.0,7.10,.70),"C1":(6.45,8.55,.65),"C2":(9.04,8.50,.65),
     "C3":(16.50,12.95,.67),"C4":(8.42,7.12,.65),"R1":(5.00,13.2,.65),
     "R2":(12.25,10.68,.65),"R3":(12.20,14.85,.65),"J3":(15,18.96,.70),"RT1":(6.08,15.36,.72)}
def board(dst,lib,b):
    for n in sorted({p.net for p in b.pins.values()}):
        record(dst,"NET",dict(netType=None,specialColor=None,retLine=True,differentialName=None,
            isPositiveNet=False,equalLengthGroupName=None),js(["NET",n]))
    poly(dst,11,0,b.h,b.w,b.h,1)
    for r,loc in LAYOUT.items():add_native(dst,lib.p,lib,r,loc,False)
    def label(x,y,name,size=.8,z=3):
        record(dst,"STRING",dict(**common,layerId=z,x=mil(x),y=mil(b.h-y),text=name,
            fontFamily="default",fontSize=mil(size),strokeWidth=mil(.13),bold=0,italic=0,
            origin="CENTER_MIDDLE",angle=0,reverse=False,expansion=0,mirror=False,specialColor=None))
    poly(dst,13,3,6,14.5,6)
    label(10.25,19.65,"RF / NO COPPER",.63,13)
    label(10.25,21.10,"N2A   /   VBUS LIVE",1.04)
    label(10.25,23.15,"BENCH ONLY   -   NO PC USB",.76)
    label(3.56,1.05,"OFF",.67)
    label(16.9,1.05,"ON",.67)
    label(17.50,2.50,"5V",.68)
    label(17.48,5.08,"G",.68)
    label(11.59,16.90,"+",.95)
    label(17.79,18.86,"-",.85)
    label(6.08,18.56,"10K  0603",.70)
    label(10.25,22.18,"1S   /   4V2   /   52mA",.70,4)
    for n,width,z,(x,y),(u,v) in b.tracks:
        record(dst,"LINE",dict(**common,netName=n,layerId=z,startX=mil(x),
            startY=mil(b.h-y),endX=mil(u),endY=mil(b.h-v),width=mil(width)))
    for n,x,y,od,hole in b.vias:
        record(dst,"VIA",dict(partitionId="",groupId=0,netName=n,ruleName="",centerX=mil(x),
            centerY=mil(b.h-y),holeDiameter=mil(hole),viaDiameter=mil(od),viaType="NORMAL",
            topSolderExpansion=None,bottomSolderExpansion=None,locked=False,unusedInnerLayers=[],propagationDelay=0))
    record(dst,"POUR",dict(**common,netName="GND",layerId=2,width=.2,name="GND",order=1,
           path=[["R",mil(1.1),mil(b.h-1.1),mil(b.w-2.2),mil(17.75),0,mil(.75)]],
           pourType=dict(pourType="SOLID",fineness=8),keepIsland=False))
def generate(root):
    lib=Library()
    # The catalog's notched 0603 stencil extends 0.038 mm beyond the original mask toe.
    # Keep the native part, model, copper and paste. Expand only the local mask on R pads.
    for ref in ("R1","R2","R3","RT1"):
        fp=lib.pcb[ref][2]["Footprint"]
        for data in (lib.d,lib.s):
            for _,a in objs(data[fp],"PAD"):
                assert a["topSolderExpansion"] in (2,4)
                a["topSolderExpansion"]=4
    b=build(lib)
    errors,margins=b.audit()
    if errors:raise ValueError(errors)
    pcb=[];sch=[]
    board(pcb,lib,b)
    sheet(sch,lib)
    make(root,json.loads((Path(__file__).resolve().parents[1]/"c2/config.json").read_text()))
    for file in [*root.glob("*.eprj3"),*root.glob("sch/*/*.esch2"),*root.glob("sch/*/*.ecfg")]:
        file.write_text(file.read_text(encoding="utf8").replace("Concept","N2A-Power"),encoding="utf8",newline="\n")
        if file.name=="Concept.esch2":file.rename(file.with_name("N2A-Power.esch2"))
    used=set()
    for r in LAYOUT:
        used.update([lib.sch[r][2]["Device"],lib.sch[r][2]["Symbol"],lib.pcb[r][2]["Footprint"]])
    for path,docs,body in [(next(root.glob("pcb/*.epcb2")),lib.d,pcb),(next(root.glob("sch/*/*.esch2")),lib.s,sch)]:
        head=path.read_text(encoding="utf8").splitlines()[:2]
        catalog=[js(a)+"||"+js(v)+"|" for key,grp in docs.items() if key in used for a,v in grp]
        if path.suffix==".epcb2":
            record(body,"CANVAS",dict(originX=0,originY=0,unit="mm",gridXSize=5,gridYSize=5),"CANVAS")
        path.write_text("\n".join(catalog+head+body)+"\n",encoding="utf8",newline="\n")
    with (root/"BOM.csv").open("w",encoding="utf-8-sig",newline="") as f:
        wr=csv.writer(f)
        wr.writerow(["Ref","LCSC","Manufacturer","MPN","Display","Footprint","Side","Angle","X_mm","Y_from_USB_mm","Pin1_X","Pin1_Y","3D"])
        for r,a in b.parts.items():
            props=lib.sch[r][2]
            wr.writerow([r,SUPPLY[r],props["Manufacturer"],props["Manufacturer Part"],a.value,a.package,
                "Bottom" if r in ("J1","J2") else "Top",LAYOUT[r][2],a.x,a.y,*a.pins[0].pt,
                lib.d[props["Device"]][1][1]["attributes"]["3D Model Title"]])
    print(root,len(b.parts),len(b.pins),margins,flush=True)
if __name__=="__main__":generate(Path(sys.argv[1]))
