from carrier import *
from copper import verify
from time import time

stamp=int(time()*1000)
client=uid()
pcb=[]
lib=[]
sch=[]
symbols=[]
common=dict(partitionId="",groupId=0,locked=False,zIndex=-1)
def record(dst,t,a,key=None):
    ident=key or uid()
    dst.append(js(dict(type=t,ticket=len(dst)+1,id=ident))+"||"+js(a)+"|")
    return ident

def document(kind,key,title,body,**meta):
    top=js(dict(type="DOCHEAD",ticket=len(body)+3))+"||"+js(dict(docType=kind,client=client,
        uuid=key,updateTime=stamp,version=str(stamp),editVersion="4.1.128",user={}))+"|"
    return [top,js(dict(type="META",ticket=len(body)+2,id="META"))+"||"+js(dict(title=title,source="",**meta))+"|",*body]

def poly(dst,z,x,y,w,h,r=0):
    record(dst,"POLY",dict(**common,netName="",layerId=z,width=mil(.1),
           path=["R",mil(x),mil(y),mil(w),mil(h),0,mil(r)],polyType="NORMAL",specialColor=None))

def label(x,y,txt,z=3,size=.8):
    record(pcb,"STRING",dict(**common,layerId=z,x=mil(x),y=mil(H-y),text=txt,fontFamily="default",
        fontSize=mil(size),strokeWidth=mil(.13),bold=0,italic=0,origin="CENTER_MIDDLE",angle=0,
        reverse=False,expansion=0,mirror=False,specialColor=None))

def footprint(ref,pins):
    body=[]
    for i,(_,n,(x,y,w,h,*dr)) in enumerate(pins,1):
        hole=dict(holeType="ROUND",width=mil(dr[0]),height=mil(dr[0])) if dr else None
        record(body,"PAD",dict(groupId=0,netName="",layerId=12 if dr else 1,num=str(i),
            centerX=mil(x),centerY=mil(-y),padAngle=0,hole=hole,
            defaultPad=dict(padType="OVAL" if dr and i!=1 else "RECT",width=mil(w),height=mil(h),radius=0),
            specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=True,padType="NORMAL",
            topSolderExpansion=None,bottomSolderExpansion=None,topPasteExpansion=None,bottomPasteExpansion=None,
            locked=False,zIndex=i,connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0),"e"+str(i))
    f=uid()
    lib.extend(document("FOOTPRINT",f,"PP_"+ref,body,description="PocketPower",tags=[]))
    return f

def component(ref,value,x,y,pins,f,d,cid):
    k=record(pcb,"COMPONENT",dict(**common,layerId=1,x=mil(x),y=mil(H-y),angle=0,
        attrs={"Name":value,"Channel ID":"$1I"+str(list(parts).index(ref)+1),"Unique ID":cid,"DeviceName":js(dict(name=value,uuid=d,source=""))},
        specialColor=None,pinSwap=False,pinSwapInfo={},footprintPrimitives=True))
    for key,v in [("Footprint",f),("Designator",ref),("Device",d)]:
        record(pcb,"ATTR",dict(partitionId="",groupID=0,parentId=k,layerId=3,x=None,y=None,key=key,value=v,
            keyVisible=False,valueVisible=False,fontFamily="default",fontSize=35,strokeWidth=5,bold=0,
            italic=0,origin="LEFT_BOTTOM",angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=20,specialColor=None))
    for i,(_,n,_) in enumerate(pins,1):
        record(pcb,"PAD_NET",dict(partitionId="",padNet=n if n!="-" else "",padLen=None,
            propagationDelay=None,attrsMap={}),js(["PAD_NET",k,str(i),"e"+str(i)]))

def attr(dst,k,v,parent,x=None,y=None,part=None,color="#194D50",size=9):
    a=dict(x=x,y=y,rotation=0,color=color,fontFamily="Arial",fontSize=size,fontWeight=False,italic=False,
           underline=False,align="LEFT_MIDDLE",value=v,keyVisible=False,valueVisible=x is not None,
           key=k,fillColor=None,parentId=parent,zIndex=None,yAxisDirection="up")
    if part:
        a.update(partId=part,locked=False)
    record(dst,"ATTR",a)

def stext(x,y,value,size=12):
    record(sch,"TEXT",dict(x=x,y=y,rotation=0,color="#135957",fontFamily="Arial",fontSize=size,fontWeight=True,
            italic=False,underline=False,align="LEFT_BOTTOM",value=value,fillColor="#135957",zIndex=1,yAxisDirection="up"))

def schematic(ref,value,pins,f,d,cid,x,y):
    sym=uid()
    part="PP_"+ref+".1"
    body=[]
    depth=len(pins)*20
    record(body,"PART",dict(BBOX=[0,-depth,60,0],title=part),part)
    record(body,"RECT",dict(partId=part,groupId="",locked=False,zIndex=1,dotX1=0,dotY1=0,dotX2=60,dotY2=-depth,
         radiusX=0,radiusY=0,rotation=0,strokeColor="#174669",strokeStyle="SOLID",fillColor=None,strokeWidth=1,
         fillStyle="NONE",yAxisDirection="up"))
    attrs={"Symbol":sym,"Device":d,"Unique ID":cid,"Add into BOM":"yes","Convert to PCB":"yes",
        "Footprint":f,"Designator":ref,"Name":value}
    inst=record(sch,"COMPONENT",dict(partId=part,x=x,y=y,rotation=0,isMirror=False,attrs=dict(
        Footprints="[]",Devices="[]",DeviceName=None,FootprintName=None,pinClass={},differentialPairClass={},Symbols="[]"),
        zIndex=len(sch)+1,yAxisDirection="up"))
    for key,val in attrs.items():
        attr(sch,key,val,inst,*( (x,y+10) if key=="Designator" else (x+26,y+10) if key=="Name" else () ))
    for i,(name,n,_) in enumerate(pins,1):
        yy=10-i*20
        p=record(body,"PIN",dict(partId=part,groupId="",locked=False,zIndex=i+2,display=True,x=-20,y=yy,
            length=20,rotation=0,color="#174669",pinShape="NONE",yAxisDirection="up"))
        attr(body,"Pin Name",name,p,5,yy,part)
        attr(body,"Pin Number",str(i),p,-16,yy+5,part,size=7)
        attr(body,"Pin Type","Passive",p,part=part)
        if n=="-":
            attr(sch,"NO_CONNECT","yes",inst+"-"+p,x-20,y+yy)
            continue
        wireid=record(sch,"WIRE",dict(zIndex=len(sch)+1))
        record(sch,"LINE",dict(fillColor=None,fillStyle=None,strokeColor="#147558",strokeWidth=1,strokeStyle=None,
            startX=x-20,startY=y+yy,endX=x-90,endY=y+yy,lineGroup=wireid,yAxisDirection="up"))
        attr(sch,"NET",n,wireid,x-88,y+yy+5,color="#99341A")
    symbols.extend(document("SYMBOL",sym,"PP_"+ref,body,description="",tags=[],docType=2))
    attrs.pop("Device")
    attrs.pop("Unique ID")
    symbols.extend(document("DEVICE",d,"PP_"+ref,[],tags=[],images=[],attributes=attrs))
    lib.extend(document("DEVICE",d,"PP_"+ref,[],tags=[],images=[],attributes=attrs))

def emit(folder,full=False):
    spec=json.loads(Path("stack.json").read_text())
    make(folder,spec)
    if full:
        parts.clear()
        tracks.clear()
        vias.clear()
        names=rows[0]+rows[1]
        add("M1","ABrobot outer view",1.36,2.54," ".join(names)," ".join(["-"]*16),header(8))
    for n in sorted({n if n!="-" else "" for _,_,_,pins in parts.values() for _,n,_ in pins}):
        record(pcb,"NET",dict(netType=None,specialColor=None,retLine=True,differentialName=None,
            isPositiveNet=False,equalLengthGroupName=None),js(["NET",n]))
    poly(pcb,11,0,H,W,25 if full else H,1)
    stext(20,960,"POCKET POWER    /    "+folder.name+"    /    ENGINEERING SAMPLE",18)
    stext(20,925,"USB north, outer component face. SYS to onboard D1 cathode by wire only. Confirm polarity and clearance.")
    stext(20,900,"J3 protected 1S only. J4 pack NTC. S1 remote mechanical switch. Verify hardware before use.")
    if full:
        sch.clear()
        stext(20,960,"ABROBOT    /    OUTER VIEW    /    MECHANICAL ONLY",18)
        stext(20,925,"USB north. Verify first row offset on actual PCB. Pin order mirrored relative to OLED face.")
    loc=[(130,810),(370,810),(610,810),(850,810)]
    for i,(ref,(v,x,y,pins)) in enumerate(parts.items()):
        d,cid=uid(),uid()[:8].upper()
        f=footprint(ref,pins)
        component(ref,v,x,y,pins,f,d,cid)
        sx,sy=loc[i] if i<4 else (130+(i-4)%4*240,560-(i-4)//4*130)
        schematic(ref,v,pins,f,d,cid,sx,sy)
    if not full:
        poly(pcb,13,4.25,18.5,12,18)
        poly(pcb,13,0,0,W,6)
        label(10.25,22,"ANTENNA / NO BOARD",13)
        for x,y,t in [(5,1.25,"USB ^"),(4,2.7,"OUTER"),(12,1.55,"1"),(14.7,2.86,"-"),
            (16.4,2.86,"+"),(3.6,9,"SW"),(4.85,6.1,"T"),(16,13.2,"D2"),
            (16,14.7,"K UP"),(8.35,12.65,"1"),(10.25,17.85,"POCKET  B1a  /   TEST"),
            (16.6,4.99,"SYS")]:
            label(x,y,t,size=.68)
    else:
        label(10.25,1.5,"USB / OUTER VIEW")
        for col,x in enumerate([4.2,16.15]):
            for i,t in enumerate(rows[col]):
                label(x,2.54*(i+1),t)
    for n,w,z,x,y,u,v in tracks:
        record(pcb,"LINE",dict(**common,netName=n,layerId=z,startX=mil(x),startY=mil(H-y),
            endX=mil(u),endY=mil(H-v),width=mil(w)))
    for n,x,y in vias:
        record(pcb,"VIA",dict(partitionId="",groupId=0,netName=n,ruleName="",centerX=mil(x),centerY=mil(H-y),
            holeDiameter=mil(.30),viaDiameter=mil(.60),viaType="NORMAL",topSolderExpansion=None,
            bottomSolderExpansion=None,locked=False,unusedInnerLayers=[],propagationDelay=0))
    if not full:
        record(pcb,"POUR",dict(**common,netName="GND",layerId=2,width=.2,name="GND",order=1,
            path=[["R",mil(.4),mil(H-.4),mil(W-.8),mil(H-.8),0,mil(.7)]],
            pourType=dict(pourType="SOLID",fineness=8),keepIsland=False))
    for path,ds,body in [(next(folder.glob("pcb/*.epcb2")),lib,pcb),(next(folder.glob("sch/*/*.esch2")),symbols,sch)]:
        head=path.read_text(encoding="utf8").splitlines()[:2]
        path.write_text("\n".join(ds+head+body)+"\n",encoding="utf8",newline="\n")
    with (folder/"assembly.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(["Ref","Part","X mm","Y mm from USB","Pin nets"])
        for ref,(v,x,y,p) in parts.items():
            writer.writerow([ref,v,x,y," ".join(n for _,n,_ in p)])

if __name__=="__main__":
    if verify():
        raise ValueError(verify())
    emit(Path(sys.argv[1]),"--full" in sys.argv)


