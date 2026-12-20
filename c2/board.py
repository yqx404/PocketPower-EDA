"""Copper geometry for header carriers. Coordinates in mm from the USB-left corner."""
from dataclasses import dataclass
from itertools import combinations
import math

from shapely.geometry import Point, box, LineString
from shapely import union_all


def rounded(x, y, w, h, radius=0):
    if radius:
        return box(x+radius, y+radius, x+w-radius, y+h-radius).buffer(radius, quad_segs=64)
    return box(x, y, x+w, y+h)


@dataclass(frozen=True)
class Pin:
    name: str
    net: str
    x: float
    y: float
    w: float
    h: float
    drill: float = 0
    round_pad: bool = False

    @property
    def pt(self):
        return (self.x, self.y)

    @property
    def shape(self):
        if self.round_pad:
            return Point(*self.pt).buffer(self.w/2, quad_segs=64)
        return box(self.x-self.w/2, self.y-self.h/2, self.x+self.w/2, self.y+self.h/2)


@dataclass(frozen=True)
class Part:
    ref: str
    value: str
    package: str
    x: float
    y: float
    pins: list
    size: tuple
    rotation: int

    @property
    def body(self):
        w,h=self.size
        return box(self.x-w/2,self.y-h/2,self.x+w/2,self.y+h/2)


@dataclass(frozen=True)
class Copper:
    tag: str
    net: str
    kind: str
    layer: int
    shape: object


class Design:
    def __init__(self, width=20.5, height=25, rf=(3,19,17.5,25)):
        self.w, self.h = width, height
        self.edge = rounded(0,0,width,height,1)
        self.rf = box(*rf)
        self.parts = {}
        self.pins = {}
        self.holes = []
        self.tracks = []
        self.vias = []
        self.silk = []
        self.pours = []
        self.labels = []
        self.mechanics = []

    def part(self, ref, value, package, pos, pins, size, rot=0):
        if ref in self.parts:
            raise KeyError(ref)
        x,y=pos
        actual=[]
        if rot%90:
            raise ValueError(rot)
        swap=rot%180!=0
        for i,(name,net,dx,dy,w,h,*extra) in enumerate(pins,1):
            for _ in range(rot%360//90):
                dx,dy=-dy,dx
            if swap:
                w,h=h,w
            pin=Pin(name,net,round(x+dx,5),round(y+dy,5),w,h,*extra)
            actual.append(pin)
            self.pins[f"{ref}.{i}"]=pin
        self.parts[ref]=Part(ref,value,package,x,y,actual,size[::-1] if swap else size,rot)

    def point(self,n,p):
        if isinstance(p,str):
            if self.pins[p].net!=n:
                raise ValueError((p,self.pins[p].net,n))
            return self.pins[p].pt
        return tuple(round(k,5) for k in p)

    def line(self,n,w,*pts,z=1):
        points=[self.point(n,p) for p in pts]
        for p,q in zip(points,points[1:]):
            if p!=q:
                self.tracks.append((n,w,z,p,q))

    def via(self,n,x,y,od=.6,id_=.30):
        self.vias.append((n,x,y,od,id_))
        return x,y

    def copper(self):
        items=[]
        for k,p in self.pins.items():
            net=p.net if p.net else "NC_"+k
            items.append(Copper(k,net,"pth" if p.drill else "smd",12 if p.drill else 1,p.shape))
        for i,(n,w,z,p,q) in enumerate(self.tracks):
            items.append(Copper(f"L{i}",n,"track",z,LineString((p,q)).buffer(w/2,quad_segs=32)))
        for i,(n,x,y,w,h) in enumerate(self.vias):
            items.append(Copper(f"V{i}",n,"via",12,Point(x,y).buffer(w/2,quad_segs=32)))
        for i,(x,y,d) in enumerate(self.holes):
            items.append(Copper(f"H{i}",f"H{i}","npth",12,Point(x,y).buffer(d/2,quad_segs=32)))
        return items

    def audit(self, check_angles=True):
        errors=[]
        margin={}
        items=self.copper()
        def log(a,b,d):
            errors.append(f"{a} / {b}  {d:.4f} mm")
        for bit in items:
            a=bit.shape
            lim={"pth":.55,"track":1,"smd":1,"via":1,"npth":1}[bit.kind]
            d=self.edge.boundary.distance(a) if self.edge.contains(a) else -1
            if d<lim-1e-6:
                log(bit.tag,"edge",d)
            if a.intersects(self.rf):
                log(bit.tag,"RF",0)
            if bit.kind not in margin or d<margin[bit.kind]["mm"]:
                margin[bit.kind]=dict(mm=round(d,5),item=bit.tag,net=bit.net)
        for a,b in combinations(items,2):
            if a.layer!=b.layer and 12 not in (a.layer,b.layer):
                continue
            threshold=.16
            if "npth" in (a.kind,b.kind):
                threshold=.30
            elif a.net==b.net:
                if {a.kind,b.kind} & {"smd","pth"} and "via" in (a.kind,b.kind):
                    threshold=.12
                elif a.kind!=b.kind or a.kind=="track":
                    continue
            d=a.shape.distance(b.shape)
            if d<threshold-1e-6:
                log(a.tag+" "+a.net,b.tag+" "+b.net,d)
        for a,b in combinations(self.parts.values(),2):
            if a.body.distance(b.body)<.14999:
                log(a.ref,b.ref+" body",a.body.distance(b.body))
        if check_angles:
            for i,(n,w,z,p,q) in enumerate(self.tracks):
                dx,dy=map(abs,(p[0]-q[0],p[1]-q[1]))
                if min(dx,dy,abs(dx-dy))>1e-6:
                    errors.append(f"angle L{i} {n} {p} {q}")
        return errors,margin

