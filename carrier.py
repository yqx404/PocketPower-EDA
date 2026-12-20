"""Pocket B1. Coordinates in mm, looking at the outer component face, USB north."""
from pathlib import Path
import csv
import json
import sys
from layout import make, mil, uid, js

W,H=20.5,19
rows=[["IO10","IO9","IO8","IO7","IO6","IO5","IO4","IO3"],
      ["VUSB","GND","3V3","RX","TX","IO2","IO1","IO0"]]
parts={}
pads={}
tracks=[]
vias=[]


def add(ref,value,x,y,names,nets,geometry):
    pins=list(zip(names.split(),nets.split(),geometry,strict=True))
    parts[ref]=(value,x,y,pins)
    for i,(_,n,(dx,dy,w,h,*hole)) in enumerate(pins,1):
        pads[ref+"."+str(i)]=(n,x+dx,y+dy,w,h,*hole)


def pair(ref,value,x,y,nets,vertical=False,step=.8,w=.85,h=.9):
    add(ref,value,x,y,"1 2",nets,[(0,d,h,w) if vertical else (d,0,w,h) for d in (-step,step)])


def wire(n,w,*points,layer=1):
    p=[]
    for item in points:
        if isinstance(item,str):
            name,x,y,*_=pads[item]
            if n!=name:
                raise ValueError((n,item,name))
            p.append((x,y))
        else:
            p.append(item)
    for a,b in zip(p,p[1:]):
        if a!=b:
            tracks.append((n,w,layer,*a,*b))


def via(n,x,y):
    vias.append((n,x,y))
    return (x,y)


def header(count):
    return [(x,2.54*i,1.75,1.75,1.0) for x in (0,17.78) for i in range(count)]


def build():
    for i in range(2):
        add("J"+str(i+1),"1x06",1.36+17.78*i,2.54," ".join(rows[i][:6]),
            ("- - - - - -" if i==0 else "VUSB GND - - - -"),header(6)[:6])
    add("U1","BQ25170DSGR",12,4.5,"IN ISET TS GND STAT PG VSET OUT EP",
        "VUSB ISET NTC GND - EN VSET BAT GND",
        [(x,y,.5,.25) for x in (-.95,.95) for y in ([-.75,-.25,.25,.75] if x<0 else [.75,.25,-.25,-.75])]+[(0,0,.9,1.6)])
    pair("C1","4.7u 10V",10,2.42,"GND VUSB",True)
    pair("C2","4.7u 10V",14,2.42,"GND BAT",True)
    pair("R1","5.76k 1%",8.85,4.32,"GND ISET")
    pair("R2","27k 1%",15.2,4.32,"VSET GND")
    pair("J3","1S PCM",16,1.65,"GND BAT",False,1.25,1.55,1.55)
    pair("J4","AT103-2",5.5,4.9,"GND NTC",False,1.05,1.35,1.45)
    pair("S1","SPST leads",4,10,"BAT VIN",True,2.8,1.6,1.6)
    add("U2","TPS61023DRLR",9.5,11,"FB EN VIN GND SW OUT","FB EN VIN GND SW BST",
        [(x,y,.67,.30) for x in (-.74,.74) for y in ([-.5,0,.5] if x<0 else [.5,0,-.5])])
    pair("C3","10u 10V",7,12.85,"VIN GND",True,.95,1.0,1.25)
    for i,x in enumerate([12,13.75]):
        pair("C"+str(4+i),"22u 10V",x,10.5,"BST GND",True,.95,1.0,1.25)
    pair("L1","1uH 3030",12,14.5,"SW VIN",True,1.25,1.05,2.7)
    pair("R3","100k",5.45,11.3,"EN VIN",True)
    pair("R4","649k 1%",7.5,8.5,"BST FB",True)
    pair("R5","100k 1%",5.7,8.5,"GND FB",True)
    pair("D2","Schottky SOD123",16,9,"SYS BST",True,1.65,1.15,1.35)
    add("TP1","To LDO IN",16.8,5.97,"SYS","SYS",[(0,0,1.6,1.45)])
    route()


def route():
    wire("VUSB",.35,"J2.1",(19.14,.515),(11.15,.515),(11.15,2.25),(10.18,3.22),"C1.2")
    wire("VUSB",.22,"C1.2","U1.1")
    wire("ISET",.18,"U1.2",(10,4.25),"R1.2")
    wire("VSET",.18,"U1.7",(14,4.25),"R2.1")
    wire("NTC",.18,"U1.3",(10.45,4.75),(9.8,5.4),(7.05,5.4),"J4.2")
    wire("BAT",.22,"U1.8","C2.2")
    wire("BAT",.32,"C2.2",(16.9,3.22),(17.25,2.57),"J3.2")
    wire("BAT",.55,"J3.2",via("BAT",17.25,2.95))
    wire("BAT",.55,(17.25,2.95),(16.15,3.7),(6.25,3.7),via("BAT",3.42,5.95),layer=2)
    wire("BAT",.55,(3.42,5.95),"S1.1")
    wire("GND",.23,"U1.4",(12,5.25),(12,4.5))
    wire("GND",.4,(12,5.25),via("GND",12,5.98))
    wire("EN",.17,"U1.6",(13.48,4.75),(13.93,5.2),via("EN",13.93,5.75))
    wire("EN",.18,(13.93,5.75),(13.93,6.5),(9.43,11),via("EN",7.65,10.85),layer=2)
    wire("EN",.17,"U2.2",(7.65,10.85),(6.25,11),"R3.1")
    wire("VIN",.55,"S1.2",(4.45,12.8),"R3.2","C3.1")
    wire("VIN",.26,"C3.1",(7.4,11.5),"U2.3")
    wire("VIN",.6,"S1.2",(4,14.5),(5.25,15.75),"L1.2")
    wire("SW",.24,"U2.5",(10.92,11),(10.98,11.16))
    wire("SW",.37,(10.98,11.16),(10.98,12.23),"L1.1")
    wire("GND",.27,"U2.4",via("GND",10.24,12.13))
    wire("BST",.28,"U2.6",(10.75,10.5),(11.7,9.55),"C4.1")
    wire("BST",.54,"C4.1","C5.1",(14.9,9.55),"D2.2")
    wire("GND",.45,"C4.2","C5.2",via("GND",14.85,11.45))
    wire("BST",.19,"C4.1",(10.15,7.7),"R4.1")
    wire("FB",.17,"R5.2","R4.2",(7.56,9.3),(8.76,10.5))
    wire("SYS",.5,"D2.1",(16,6.77),"TP1.1")
    for pin,x,y in [("C1.1",9,2.15),("C2.1",13,2.15),("R1.1",7.05,2.9),
                    ("R2.2",17,4.45),("J4.1",4.45,3.68),("R5.1",6.48,6.92),
                    ("C3.2",8.2,13.6),("J3.1",16,1.65)]:
        wire("GND",.27,pin,via("GND",x,y))







