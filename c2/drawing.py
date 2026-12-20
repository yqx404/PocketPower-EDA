"""Engineering views plotted from the exported Gerbers, in the component-side reference frame."""
from functools import lru_cache
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont
from shapely import union_all
from shapely.geometry import Point
from .cam import layers
from .design import build

DARK="#102940"
MUTED="#466273"
PAPER="#F6F6F1"
TEAL="#007D73"
COPPER="#55BDAC"
LAND="#F8C562"
VIA="#A4C8C5"
WARN="#A24622"
SCALE=2


@lru_cache(maxsize=100)
def font(size,style="cn"):
    options={"cn":"msyh.ttc","bold":"msyhbd.ttc","mono":"consolab.ttf","num":"arialbd.ttf"}
    file=Path("C:/Windows/Fonts")/options[style]
    if not file.exists():
        raise FileNotFoundError("Set font paths to local Chinese-capable fonts")
    return ImageFont.truetype(str(file),round(size*SCALE))


class Art:
    def __init__(self,w,h,bg=PAPER):
        self.im=Image.new("RGB",(w*SCALE,h*SCALE),bg)
        self.d=ImageDraw.Draw(self.im)
    def text(self,x,y,txt,size=24,style="cn",color=DARK,align="lm"):
        self.d.text((x*SCALE,y*SCALE),txt,font=font(size,style),anchor=align,fill=color)
    def line(self,x0,y0,x1,y1,fill=MUTED,w=2):
        self.d.line((x0*SCALE,y0*SCALE,x1*SCALE,y1*SCALE),fill,width=max(1,round(w*SCALE)))
    def rect(self,x,y,w,h,c,r=0):
        self.d.rounded_rectangle((x*SCALE,y*SCALE,(x+w)*SCALE,(y+h)*SCALE),r*SCALE,fill=c)
    def save(self,path):
        self.im.resize(tuple(q//SCALE for q in self.im.size),Image.Resampling.LANCZOS).save(path)


def polys(g):
    if g.is_empty:
        return
    if g.geom_type=="Polygon":
        yield g
    elif hasattr(g,"geoms"):
        for s in g.geoms:
            yield from polys(s)


def board_view(page,b,d,offx,offy,unit,mode):
    # All three views retain the same X orientation. Bottom is seen through the board.
    def u(x):return offx+x*unit
    def v(y):return offy+y*unit
    def paint(g,c):
        ox,oy=round(offx*SCALE),round(offy*SCALE)
        mask=Image.new("L",(int(b.w*unit*SCALE+3),int(b.h*unit*SCALE+3)))
        ctx=ImageDraw.Draw(mask)
        def loop(r):
            return [(round(x*unit*SCALE),round(y*unit*SCALE)) for x,y in r.coords]
        for sh in sorted(polys(g),key=lambda s:-s.area):
            ctx.polygon(loop(sh.exterior),fill=255)
            for hole in sh.interiors:
                ctx.polygon(loop(hole),fill=0)
        page.im.paste(c,(ox,oy,ox+mask.width,oy+mask.height),mask)
    is_bottom=mode=="bottom"
    assembly=mode=="assembly"
    copper=union_all(d["GBL" if is_bottom else "GTL"])
    mask=union_all(d["GBS" if is_bottom else "GTS"])
    paint(d["outline"],"#D5DFDF" if assembly else "#0E313D")
    paint(d["outline"].buffer(-.075),"#EDF2EE" if assembly else "#123F4B")
    paint(copper,("#D1DBD9" if assembly else ("#338D88" if is_bottom else COPPER)))
    paint(copper.intersection(mask),"#E0B55E" if assembly else LAND)
    if not assembly:
        paint(union_all(d["GBO" if is_bottom else "GTO"]),"#FCF8E6")
    else:
        paint(b.rf.intersection(d["outline"]),"#D0E9E2")
        for ref,p in b.parts.items():
            if ref in ("J1","J2","J3","J4"):
                continue
            accent={"U1":"#106D6A","U2":"#106D6A","D2":"#963C20","Q1":"#375574",
                    "U3":"#375574","L1":"#106D6A","S1":"#17354B"}.get(ref,"#445965")
            w,h=p.size
            if ref=="S1":
                page.rect(u(5.30),v(1.50),unit*7.9,unit*3.5,accent,.22*unit)
                page.text(u(7.10),v(3.25),"S1",.89*unit,"num","white","mm")
                page.rect(u(9.45),v(2.30),unit*2.85,unit*1.9,"#406476",unit*.21)
                page.rect(u(9.80),v(2.65),unit*1.36,unit*1.20,LAND,unit*.13)
                continue
            page.rect(u(p.x-w/2),v(p.y-h/2),w*unit,h*unit,accent,min(w,h)*unit*.13)
            if ref=="D2":
                page.rect(u(p.x-.86),v(10.06),1.72*unit,.31*unit,LAND)
            size=min(w*.62,h*.75,.77)
            page.text(u(p.x),v(p.y),ref,size*unit,"num","white","mm")
            if ref in ("U1","U2","U3","Q1"):
                pin=p.pins[0]
                x=p.x+(w*.5-.15)*(1 if pin.x>p.x else -1)
                y=p.y+(h*.5-.17)*(1 if pin.y>p.y else -1)
                paint(Point(x,y).buffer(.118),LAND)
        for ref,txt,x,y in [("J4","T",3.58,5.88),("J4","−",3.58,10.75),
                              ("J3","+",3.58,11.82),("J3","−",3.58,16.80)]:
            page.text(u(x),v(y),txt,.85*unit,"bold",WARN if txt=="+" else DARK,"mm")
        for y,tag in [(8.35,"J4"),(14.20,"J3")]:
            page.text(u(3.58),v(y),tag,.49*unit,"num",DARK,"mm")
        page.text(u(19.14),v(1.02),"5V",unit*.65,"num",WARN,"mm")
        page.text(u(17.85),v(5.08),"G",unit*.60,"num",DARK,"mm")
        page.text(u(10.25),v(21.4),"天线投影预留区",.85*unit,"bold",TEAL,"mm")
        page.text(u(10.25),v(22.80),"14.50 × 6.00 mm",.65*unit,"mono",TEAL,"mm")
    if not assembly:
        paint(union_all([Point(x,y).buffer(.24) for x,y,_ in d["vias"]]),VIA)
    if is_bottom:
        page.line(u(3),v(19),u(17.5),v(19),"#AFEBE4",1.3)
        page.text(u(10.25),v(21.45),"中央双面无铜",.84*unit,"bold","#BCEEE7","mm")
        page.text(u(10.25),v(22.82),"USB  ↑   /   透视",.65*unit,"cn","#F1FBF9","mm")
    drills=([q for q in d["holes"] if q not in d["vias"]] if assembly else d["holes"]+d["npth"])
    paint(union_all([Point(x,y).buffer(dia/2,quad_segs=36) for x,y,dia in drills]),"#0F2735" if assembly else PAPER)


def render(root):
    b=build()
    d=layers(root)
    a=json.loads((root/"cam.json").read_text())
    if a["errors"]:
        raise ValueError("Review failed")
    w,h=2070,1436
    p=Art(w,h)
    p.text(66,62,"POCKETPOWER  /  C2      •      PCB REVIEW",26,"mono",TEAL)
    p.text(66,131,"ESP32-C3 钥匙扣供电扩展板",55,"bold")
    p.text(w-66,68,"20.50 × 25.00 mm",39,"num",DARK,"rm")
    p.text(w-66,130,"双层板    /    USB 端朝上    /    三图左右一致",25,"cn",MUTED,"rm")
    p.line(66,188,w-66,188,"#AEC6C2",2)
    for i,(mode,title,caption) in enumerate([
        ("top","01   顶层铜与丝印","金色为焊盘，浅绿为走线。"),
        ("bottom","02   底层透视","地铜距板边 1.10 mm，走线不穿过天线预留区。"),
        ("assembly","03   外侧装配图","金点标出芯片 1 脚，D2 金色横线为阴极。")]):
        x=66+i*659
        p.text(x,238,title,31,"bold")
        p.text(x,285,caption,22,"cn",MUTED)
        board_view(p,b,d,x,330,30,mode)
    p.line(66,1120,w-66,1120,"#AEC6C2",2)
    for i,(text,title,info) in enumerate([
        (f"{a['tracks_to_edge_mm']:.2f} mm","走线最小退距","已扣除线宽，B1a 为 0.34 mm。"),
        (f"{a['all_copper_to_edge_mm']:.2f} mm","排针焊盘最小退距","排距 17.78 mm，孔中心距侧边 1.36 mm。"),
        ("5V + GND","原板连接","右上角 J2 一、二脚。3V3 不接。")]):
        x=66+i*659
        p.text(x,1185,text,45,"num",TEAL)
        p.text(x+252,1188,title,26,"bold")
        p.text(x,1255,info,25,"cn",MUTED)
    p.rect(66,1312,1934,82,"#F7E5D7",12)
    p.text(92,1353,"试装限制     电池档会使原板 USB 口带电。必须先装机械挡片并验证互锁，禁止插线时按下 S1。",27,"bold",WARN)
    p.save(root/"board.png")


if __name__=="__main__":
    render(Path(sys.argv[1]))
