"""Native document records shared by the two test boards."""
from layout import mil, js, uid
from time import time

stamp=int(time()*1000)
client=uid()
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

def attr(dst,k,v,parent,x=None,y=None,part=None,color="#194D50",size=9):
    a=dict(x=x,y=y,rotation=0,color=color,fontFamily="Arial",fontSize=size,fontWeight=False,italic=False,
           underline=False,align="LEFT_MIDDLE",value=v,keyVisible=False,valueVisible=x is not None,
           key=k,fillColor=None,parentId=parent,zIndex=None,yAxisDirection="up")
    if part:
        a.update(partId=part,locked=False)
    record(dst,"ATTR",a)

