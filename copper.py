from carrier import *
from shapely.geometry import box,LineString,Point
build()
items=[]
for k,(n,x,y,w,h,*dr) in pads.items():
    items.append((n,k,12 if dr else 1,box(x-w/2,y-h/2,x+w/2,y+h/2)))
for i,(n,w,z,x,y,u,v) in enumerate(tracks):
    items.append((n,f"L{i}",z,LineString([(x,y),(u,v)]).buffer(w/2)))
for n,x,y in vias:
    items.append((n,f"V{x}",12,Point(x,y).buffer(.3)))
def verify():
    issues=[]
    for i,(n,k,z,a) in enumerate(items):
        if not box(.25,.25,W-.25,H-.25).covers(a):
            issues.append((k,"edge"))
        for m,t,l,b in items[:i]:
            if (l==z or 12 in (l,z)) and (n!=m or (k.startswith("V") and "." in t)):
                if a.distance(b)<.14999:
                    issues.append((n,k,m,t,round(a.distance(b),3)))
    return issues
if __name__=="__main__":
    print(verify())

