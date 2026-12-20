"""C2. Full-size headers, outer component view, USB to north."""
from .board import Design

HEADERS=(("IO10","IO9","IO8","IO7","IO6","IO5","IO4","IO3"),
         ("VUSB","GND","3V3","RX","TX","IO2","IO1","IO0"))
SENSOR=(5.3,3.25)    # left body edge, button centreline
ROW0=2.54             # estimated from dimension drawing, verify on hardware
PIN_DIA=1.60
RF_END=19.0


def place():
    b=Design()
    for col,x in enumerate((1.36,19.14)):
        header=[(label,label if label in ('VUSB','GND') else '',0,round(i*2.54,4),PIN_DIA,
                 PIN_DIA,1,i!=0) for i,label in enumerate(HEADERS[col])]
        b.part("J"+str(1+col),"1x08 2.54","PTH-8",(x,ROW0+8.89),
               [(a,n,dx,dy-8.89,*other) for a,n,dx,dy,*other in header],(2.54,20.32))

    def pair(ref,value,x,y,nets,rot=0,kind='0603'):
        step,w,h,bw,bh={
            "0402":(.50,.55,.57,1,.5), "0603":(.8,.84,.9,1.6,.8), "0805":(.95,.95,1.28,2,1.25),
            "SOD123W":(1.45,1.2,1.2,3.6,1.8),
            "3030":(.975,1.05,3.0,3.1,3.1)}[kind]
        names=("K","A") if kind=="SOD123W" else ("1","2")
        b.part(ref,value,kind,(x,y),
               [(a,n,dx,0,w,h) for a,n,dx in zip(names,nets.split(),[-step,step],strict=True)],
               (bw,bh),rot)

    sx,sy=SENSOR
    b.part("S1","TQ-2514","NO detect",(sx+3.95,sy),
           [("A","RUN",-4.95,-.95,2,1.2),("B","KEY",4.95,.95,2,1.2)],(7.9,3.5))
    b.holes=[(sx+2.75,sy,1.25),(sx+6.95,sy,.85)]
    # Wires arrive from the inner face, solder on the outer face. No SMT pad under the pack.
    for ref,value,y,net in [("J3","1S PCM",14.2,"BAT"),("J4","103AT-2",8.35,"TS")]:
        b.part(ref,value,"WIRE P2.20",(3.58,y),
               [(net,net,0,-1.1,1.55,1.55,.8,False),("GND","GND",0,1.1,1.55,1.55,.8,True)],
               (1.5,3.75))

    # TI DSG0008A / DRL0006A / DBZ0003A. Dimensions in the package drawings.
    b.part("U1","BQ25170DSGR","WSON-8",(13.1,7.9),[
        (a,n,(-.95 if i<4 else .95),[-.75,-.25,.25,.75,.75,.25,-.25,-.75][i],.5,.25)
        for i,(a,n) in enumerate(zip("IN ISET TS GND STAT PG VSET OUT".split(),
                                     ["VUSB","ISET","TS","GND","","","VSET","BAT"]))]+
        [("EP","GND",0,0,.9,1.6)],(2,2),180)
    pair("C1","4u7 10V",15.20,10.0,"VUSB GND",90)
    pair("C2","4u7 10V",10.45,9.28,"GND BAT")
    pair("R1","5k76 1%",15.88,6.25,"GND ISET",90)
    pair("R2","27k 1%",10.91,7.3,"GND VSET",90)
    # Q1 forces TS to ground whenever the cover is closed. The NTC stays connected.
    def sot(ref,value,x,y,names,nets,rot):
        b.part(ref,value,"SOT23-3",(x,y),[(a,n,u,v,1.3,.60) for a,n,(u,v)
            in zip(names.split(),nets.split(),[(-1.05,-.95),(-1.05,.95),(1.05,0)],strict=True)],(1.45,2.95),rot)
    sot("Q1","AO3400A",8.42,7.41,"G S D","RUN GND TS",0)
    sot("U3","TLV809EA30DBZR",6.68,10.62,"GND RESET VDD","GND EN RUN",180)
    pair("R6","150R",9.70,5.46,"BAT KEY",0,"0402")
    pair("C6","100n 10V",5.52,6.72,"RUN GND",90)
    pair("R3","22k",5.44,8.70,"RUN GND",0,"0402")
    pair("R7","100k",9.32,11.18,"EN GND",0,"0402")

    b.part("U2","TPS61023DRLR","SOT563",(10.7,13.8),[
        (a,n,-.74 if i<3 else .74,[-.5,0,.5,.5,0,-.5][i],.67,.30)
        for i,(a,n) in enumerate(zip("FB EN VIN GND SW OUT".split(),
                                     "FB EN BAT GND SW BST".split()))],(1.2,1.6))
    pair("R4","750k 1%",11.98,11.35,"FB BST")
    pair("R5","100k 1%",7.42,12.70,"GND FB")
    pair("C3","10u 10V",7.6,15.3,"BAT GND",90,"0805")
    pair("C4","22u 10V",13.37,13.8,"BST GND",90,"0805")
    pair("C5","22u 10V",15.06,13.8,"BST GND",90,"0805")
    pair("D2","PMEG2010ER",16.8,11.4,"VUSB BST",90,"SOD123W")
    pair("L1","1u ZEMS303012",10.72,17.32,"BAT SW",0,"3030")
    return b


def route(b):
    l=b.line
    v=b.via
    # VUSB is both USB charge input and shutter-protected battery output.
    l("VUSB",.6,"J2.1",(17.02,2.54),(16.8,2.76),"D2.1")
    l("VUSB",.35,(16.8,9.2),"C1.1")
    l("VUSB",.23,"C1.1",(14.65,8.65),"U1.1")
    l("ISET",.18,"U1.2",(15.00,8.15),(15.88,7.27),"R1.2")
    l("VSET",.18,"U1.7",(10.96,8.15),"R2.2")
    l("BAT",.23,"U1.8",(11.88,8.65),(11.25,9.28))
    l("GND",.23,"U1.4",(13.1,7.15),"U1.9")
    l("GND",.45,(13.1,7.15),v("GND",13.1,6.55))
    l("TS",.18,"U1.3",(14.55,7.65),v("TS",14.95,7.25))
    l("TS",.18,(14.95,7.25),(14.95,6.00),(13.7,4.75),(6.65,4.75),(5.1,6.3),(5.1,7.25),"J4.1",z=2)
    l("TS",.18,"Q1.3",v("TS",8.34,7.41))
    l("TS",.18,(8.34,7.41),(9.35,6.40),(9.35,4.75),z=2)
    l("KEY",.2,"S1.2",(11.46,4.2),"R6.2")
    l("BAT",.2,"R6.1",v("BAT",8.38,5.46))
    l("BAT",.38,(8.38,5.46),(7.23,5.46),(6.22,6.47),(6.22,10.42),(3.58,13.06),"J3.1",z=2)
    l("BAT",.4,"C2.2",v("BAT",11.25,10.26))
    l("BAT",.4,(11.25,10.26),(6.38,10.26),(6.22,10.42),z=2)
    l("RUN",.22,"S1.1",(4.3,4.7),"C6.1",(6.83,5.92),"Q1.1")
    l("RUN",.22,"C6.1",(4.70,6.74),(4.7,8.46),"R3.1",(4.94,9.93),"U3.3")
    l("EN",.18,"U3.2",(8.82,9.67),"R7.1")
    l("EN",.18,"R7.1",(8.82,11.785),v("EN",9.045,12.01))
    l("EN",.18,(9.045,12.01),(9.045,13.515),v("EN",8.95,13.61),z=2)
    l("EN",.18,(8.95,13.61),(9.14,13.8),"U2.2")
    l("BAT",.68,"J3.1",(5.3,13.10),(6.55,14.35),"C3.1")
    l("BAT",.29,"C3.1",(9.91,14.35),"U2.3")
    l("BAT",.68,"C3.1",(8,14.35),(9.745,16.095),"L1.1")
    l("SW",.26,"U2.5",(12.1,13.8),(12.26,13.96))
    l("SW",.5,(12.26,13.96),(12.26,15.13),(11.695,15.695),"L1.2")
    l("GND",.28,"U2.4",(11.23,14.51),v("GND",11.23,15.13))
    l("BST",.28,"U2.6",(11.98,13.3),(12.43,12.85))
    l("BST",.6,(12.43,12.85),"C4.1","C5.1","D2.2")
    l("GND",.6,"C4.2","C5.2",v("GND",16.44,14.75))
    l("BST",.19,"C4.1",(13.37,11.94),"R4.2")
    l("FB",.18,"R4.1",(11.18,12.08),"U2.1")
    l("FB",.18,"R5.2",(9.36,12.70),"U2.1")
    for pin,x,y in [("R1.1",15.88,4.42),("R2.1",11.9,6.50),("C1.2",14.25,10.8),
                    ("C2.1",9.65,8.3),("Q1.2",7.37,7.58),("R7.2",9.82,12.07),
                    ("U3.1",6.62,11.57),
                    ("C3.2",7.6,17.32),("C4.2",13.37,15.86)]:
        l("GND",.25,pin,v("GND",x,y))
    l("GND",.25,"C6.2",(7.31,7.52),(7.37,7.58))
    l("GND",.18,"R3.2",(5.94,7.94),(5.52,7.52))
    l("GND",.20,"R3.2",(6.30,8.70),(6.65,9.05),(6.65,11.54),(6.62,11.57))
    l("GND",.24,"R5.1",(6.62,11.57),(4.73,11.57),(3.58,10.42),"J4.2")
    return b


def build():
    return route(place())


if __name__=="__main__":
    board=build()
    a,m=board.audit()
    for issue in a:
        print(issue)
    print(len(a),m)

