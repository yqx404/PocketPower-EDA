"""N2A. Two-pole disconnect, unboosted 1S, shared host VBUS. Bench only."""
from pathlib import Path
import json
from c2.board import Design
STAGE=Path(__file__).resolve().parents[2]/"design"/"work"/"n2a"/"Stage"
SUPPLY={"J1":"C124381","J2":"C124381","J3":"C124375","RT1":"C13564",
        "U1":"C5208201","U2":"C2649430","R1":"C23070","R2":"C22967","R3":"C25804",
        "C1":"C19666","C2":"C19666","C3":"C15849","C4":"C23630","SW1":"C963199"}
def read(p):
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():continue
        a,b=line.rstrip("|").split("||",1)
        yield json.loads(a),json.loads(b) if b else {}
def docs(rows):
    d={}
    for h,b in rows:
        if h["type"]=="DOCHEAD":g=d.setdefault(b["uuid"],[])
        g.append((h,b))
    return d
def objs(rows,t):return [(h.get("id",""),b) for h,b in rows if h["type"]==t]
def attrs(a,id):return {b["key"]:b["value"] for i,b in objs(a,"ATTR") if b["parentId"]==id}
def byref(a):return {attrs(a,id)["Designator"]:(id,b,attrs(a,id)) for id,b in objs(a,"COMPONENT")}
class Library:
    def __init__(self,root=STAGE):
        self.d=docs(read(next(root.glob("pcb/*.epcb2"))))
        self.s=docs(read(next(root.glob("sch/*/*.esch2"))))
        self.p=list(self.d.values())[-1]
        self.q=list(self.s.values())[-1]
        self.pcb=byref(self.p)
        self.sch=byref(self.q)
        for r,num in SUPPLY.items():
            a=self.sch[r][2]
            assert a["Supplier Part"]==num and a["Device"]==self.pcb[r][2]["Device"], r
            assert self.d[a["Device"]][1][1]["attributes"].get("3D Model"),r
    def symbol(self,r):
        return self.s[self.sch[r][2]["Symbol"]]
    def footprint(self,r):
        return self.d[self.pcb[r][2]["Footprint"]]
    def pinlist(self,r):
        sym=self.symbol(r)
        return {int(attrs(sym,i)["Pin Number"]):(i,attrs(sym,i)["Pin Name"],b) for i,b in objs(sym,"PIN")}
    def value(self,r):
        a=self.sch[r][2]
        return a.get("Value") or a["Manufacturer Part"]
# mm measured from USB-left corner, looking at the OUTER face. CCW angles.
LAYOUT={
"J1": (1.36,11.43,270,(20.32,2.54),[""]*8),
"J2": (19.14,11.43,270,(20.32,2.54),["VBUS","HOST_GND"]+[""]*6),
"SW1":(10.25,3.18,180,(10,6),["HOST_GND","GND","","","BUS","VBUS","",""]),
"U1": (8.55,12.15,0,(2.0,2.0),["BUS","ISET","TS","GND","","PG_N","VSET","BAT","GND"]),
"U2": (13.9,8.45,0,(2.9,1.65),["BAT","GND","BAT","","BUS"]),
"R1": (5.345,11.9,180,(1.6,.8),["ISET","GND"]),
"R2": (11.75,11.9,0,(1.6,.8),["VSET","GND"]),
"R3": (11.75,13.65,0,(1.6,.8),["PG_N","BAT"]),
"C1": (6.90,9.88,180,(1.6,.8),["BUS","GND"]),
"C2": (10.20,9.88,0,(1.6,.8),["BAT","GND"]),
"C3": (16.50,10.30,270,(1.6,.8),["BAT","GND"]),
"C4": (11.05,7.65,180,(1.6,.8),["BUS","GND"]),
"J3": (14.94,16.9,0,(5.08,2.54),["BAT","GND"]),
"RT1":(6.077,16.90,180,(1.6,.8),["TS","GND"])}
def build(lib=None):
    lib=lib or Library()
    b=Design()
    for ref,(x,y,a,size,nets) in LAYOUT.items():
        fp=lib.footprint(ref)
        pins=lib.pinlist(ref)
        pad={int(bb["num"]):bb for _,bb in objs(fp,"PAD")}
        assert set(pad)==set(pins)==set(range(1,len(nets)+1)),ref
        pp=[]
        for i,net in enumerate(nets,1):
            v=pad[i]
            sh=v["defaultPad"]
            dx,dy,w,h=[round(q*.0254,3) for q in [v["centerX"],-v["centerY"],sh["width"],sh["height"]]]
            if v["padAngle"]%180:w,h=h,w
            pp.append((pins[i][1],net,dx,dy,w,h,round((v.get("hole") or {}).get("width",0)*.0254,4),sh["padType"]=="ELLIPSE"))
        b.part(ref,lib.value(ref),fp[1][1]["title"],(x,y),pp,size,-a)
    route(b)
    return b
def route(b):
    line=b.line
    def g(pin,xx,yy,width=.32):
        line("GND",width,pin,b.via("GND",xx,yy))
    line("HOST_GND",.46,"SW1.1",(13.1,1.33),(16,1.33),(17.45,2.78),(17.45,4.07),(18.46,5.08),"J2.2",z=2)
    line("VBUS",.48,"SW1.6",(13.47,5.4),(16.1,5.4),(17.45,4.05),(17.45,3.26),(18.17,2.54),"J2.1")
    line("BUS",.52,"SW1.5",(10.25,5.25),(11.75,6.75),"C4.1",(12.602,7.65),"U2.5")
    line("BUS",.35,(10.25,5.25),(7.6,7.9),"C1.1")
    line("BUS",.24,"C1.1","U1.1")
    g("C1.2",5.18,9.88)
    g("C4.2",10.35,6.72)
    line("GND",.24,"SW1.2",(9.25,3.18),(9.25,5.25),z=2)
    line("GND",.44,(9.25,5.25),(10.35,6.35),(10.35,6.72),z=2)
    line("BAT",.46,"U2.1",(12.95,8.70),(13.2,8.45),(14.6,8.45),(14.85,8.70),"U2.3")
    line("BAT",.46,"U2.3",(16.50,9.598))
    line("BAT",.46,"U2.3",(14.85,14.32),(13.67,15.5),"J3.1")
    g("C3.2",16.50,12.0)
    g("U2.2",13.9,10.72)
    line("BAT",.34,(12.95,8.70),(10.68,8.70),"C2.1")
    line("BAT",.24,"C2.1","U1.8")
    g("C2.2",10.90,10.84)
    line("ISET",.2,"U1.2","R1.1")
    g("R1.2",3.58,11.90)
    line("VSET",.2,"U1.7","R2.1")
    g("R2.2",13.47,11.9)
    line("PG_N",.20,"U1.6",(9.98,12.4),(10.997,13.417),(10.997,13.65))
    line("BAT",.24,"R3.2",(14.85,13.65))
    line("TS",.2,"U1.3",(7.0,12.40),(6.83,12.57),"RT1.1")
    g("RT1.2",4.29,16.90,.22)
    g("U1.4",7.6,13.77,.24)
    g("U1.9",8.55,13.77,.46)
    line("GND",.3,(7.6,13.77),(8.55,13.77))
if __name__=="__main__":
    b=build()
    print(b.audit())
    print([(i,p.x,p.y) for i,p in b.pins.items() if i[0] not in "J"])
