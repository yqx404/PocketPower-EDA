"""Printable fit sheet at 100%, no page scaling."""
import pymupdf as pdf
from carrier import *
from copper import verify
mm=72/25.4
doc=pdf.open()
page=doc.new_page(width=210*mm,height=297*mm)
ink=(.07,.18,.25)
green=(.02,.43,.41)
red=(.78,.25,.10)
wash=(.87,.95,.93)
def pt(x,y):
    return pdf.Point(x*mm,y*mm)
def rect(x,y,w,h,c=ink,f=None):
    page.draw_rect(pdf.Rect(pt(x,y),pt(x+w,y+h)),color=c,fill=f,width=.52)
def text(x,y,t,size=10,c=ink,font="helv"):
    page.insert_text(pt(x,y),t,fontname=font,fontsize=size,color=c)
def line(a,b,c=ink):
    page.draw_line(pt(*a),pt(*b),color=c,width=.5)
def holes(x,y,k,count):
    for j in range(2):
        for i in range(count):
            p=pt(x+(1.36+17.78*j)*k,y+(i+1)*2.54*k)
            page.draw_circle(p,k*.875*mm,color=ink,fill=ink)
            page.draw_circle(p,k*.5*mm,color=None,fill=(1,1,1))
text(16,17,"POCKET POWER    /    B1                                    MECHANICAL CHECK     01",10,green,"hebo")
text(16,32,"Header alignment & battery clearance",21,ink,"hebo")
text(16,41,"Print A4 at actual size. Check the 50 mm bar first. USB is at the top in every view.")
for x,n,s in [(20,8,"01   MODULE"),(78,6,"02   CARRIER"),(139,6,"03   PACK")]:
    text(x,55,s,9,green,"hebo")
    rect(x,62,W,25 if n==8 else H)
    rect(x+6,60,8.5,2,green,wash)
    if x==139:
        rect(x+4.25,62.5,12,18,green,wash)
    holes(x,62,1,n)
line((20,99),(70,99))
for x in range(20,71,10):
    line((x,97),(x,101))
text(75,100,"50 mm      /      1 : 1",10)
text(16,115,"04   STACK   /   OLED FACE UP",10,green,"hebo")
x,y,k=19,124,4
rect(x,y,W*k,25*k)
rect(x,y,W*k,H*k,green)
rect(x+3.25*k,y+.5*k,14*k,18*k,green,wash)
rect(x+4.25*k,y+.5*k,12*k,18*k,green)
rect(x,y+19*k,W*k,6*k,red,(1,.95,.9))
for j in range(2):
    rect(x+(.09+j*17.78)*k,y+1.27*k,2.54*k,15.24*k,ink,(.85,.88,.90))
holes(x,y,k,8)
text(45,156,"12 x 18 mm",14,green,"hebo")
text(44,164,"pack envelope",10,green)
text(40,178,"14 mm max. width",10,ink)
text(42,214,"Antenna reserve",10,red)
text(109,127,"05   OUTER FACE   /   USB UP",10,green,"hebo")
text(109,136,"Mirrored relative to the OLED face.",10)
for i in range(8):
    text(110,147+i*7,str(i+1),9,green)
    text(123,147+i*7,rows[0][i],10)
    text(150,147+i*7,rows[1][i],10)
    text(172,147+i*7,"fit" if i<6 else "omit",9,green if i<6 else red)
for i,s in enumerate(["Pitch 2.54 mm    /    rows 17.78 mm","PCB 20.50 x 19 mm    /    drill 1.00 mm","First hole 2.54 mm from USB edge*"]):
    text(109,207+7*i,s,10)
line((16,234),(194,234),green)
text(16,245,"* VERIFY BEFORE FABRICATION",11,red,"hebo")
for i,s in enumerate(["The USB-edge offset and hole diameter are assumptions. Align both rows against the actual board.",
"Allow for solder joints, insulating film, leads and the complete protection board. Never compress the cell.",
"Target board gap 7 mm. The thickness allowance is 5 mm after reserving 2 mm for clearance.",
"The 6 mm antenna band is a starting point. Confirm RF performance with the battery installed."]):
    text(16,255+i*7,s,9)
doc.save(sys.argv[1])
