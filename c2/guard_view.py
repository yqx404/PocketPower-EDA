"""Front elevation and measured travel limits for the USB bench guard."""
import json
from pathlib import Path
import sys
from .guard import ON,OFF,FACE,LIP,HIGH
from .drawing import Art,TEAL,DARK,PAPER,MUTED,WARN

ORANGE="#DE6C29"
FRAME="#316578"
INK="#173446"
LIGHT="#BFD1D2"


def front(a,x0,y0,cx,scale=22):
    def rect(x1,x2,z1,z2,c,r=0):
        a.rect(x0+x1*scale,y0-z2*scale,(x2-x1)*scale,(z2-z1)*scale,c,r*scale)
    rect(0,20.5,FACE,FACE+1.2,"#524071",.13)
    rect(0,20.5,-.8,0,TEAL,.10)
    rect(5.25,17.25,-6.8,-1.80,"#C4D2D7",.38)
    rect(5.55,14.95,FACE-3.35,FACE,"#8295A1",.70)
    rect(6.0,14.5,FACE-3.03,FACE-.32,INK,.78)
    rect(7.1,13.4,FACE-1.97,FACE-1.35,"#C1B489",.17)
    for x in [1.36,19.14]:
        rect(x-.32,x+.32,FACE-.85,-3.34,"#C79346")
        rect(x-1.27,x+1.27,-3.34,-.80,INK,.09)
        rect(x-.32,x+.32,0,1.45,"#E0AF59")
    rect(-2.5,-.15,-5.55,5.6,FRAME,.06)
    rect(20.65,23,-5.55,5.6,FRAME,.06)
    rect(-3.85,-2.5,-5.45,-3.10,TEAL,.07)
    rect(23,24.35,-5.45,-3.10,TEAL,.07)
    rect(3.25,17.25,-.72,3.8,"#244D62")
    rect(5.3,13.2,0,3.2,"#1D3341",.12)
    rect(-2.5,23,3.5,5.60,FRAME,.04)
    rect(-2.5,7.85,5.60,7.62,"#244D62")
    rect(20.84,23,5.60,7.62,"#244D62")
    rect(7.85,20.84,5.60,7.62,"#112D3D")
    rect(-2.5,23,7.62,9.12,INK,.07)
    rect(cx-1.5,cx+1.5,9.12,10.75,ORANGE,.15)
    rect(max(cx-4.95,7.85),min(cx+2.60,20.84),HIGH,7.4,"#BE581E")
    rect(cx+LIP,cx+1.65,-14.35,7.4,ORANGE,.11)
    rect(cx+LIP+.15,cx+LIP+.26,-13.95,7.1,"#F69C5E")
    a.text(x0-1*scale,y0-8.41*scale,"BAT",17,"mono","white")
    a.text(x0+21.48*scale,y0-8.41*scale,"USB",17,"mono","white","rm")


def draw(root):
    proof=json.loads((root/"guard/checks.json").read_text())
    a=Art(1800,1320)
    a.text(68,55,"C2   /   MECHANICAL INTERLOCK      01",24,"mono",TEAL)
    a.text(68,122,"从 USB 口正面看挡片怎样联动",48,"bold")
    a.text(1726,122,"试装夹具   ·   标称尺寸",26,"cn",MUTED,"rm")
    a.line(68,178,1732,178,LIGHT)
    for i,cx in enumerate([ON,OFF]):
        x=70+864*i
        a.text(x,230,["左推到位   /   电池供电","右推到位   /   USB 或关机"][i],32,"bold",DARK)
        a.text(x,280,["先遮住插口，继续左推才压下 S1。","先松开 S1，再露出接口。拔线后关机。"][i],24,"cn",MUTED)
        front(a,x+160,553,cx,21.0)
        a.text(x+380,900,["插口仍带电，挡片必须阻止插头进入","确认升压已停止，再接入 USB"][i],23,"bold",WARN if not i else TEAL,"mm")
    a.line(68,958,1732,958,LIGHT)
    for x,num,label,note in [
        (68,"8.50 mm","滑块全行程","向左为电池档，向右为 USB 档。"),
        (630,f"{proof['nominal_min_sequence_margin_mm']:.2f} mm","挡住插口后的余量","依据 8.10 mm 插头金属段计算。"),
        (1190,"0.33 mm","USB 档插头侧隙","按 12.30 mm 包胶宽度，粗线另测。")]:
        a.text(x,1020,num,40,"num",TEAL)
        a.text(x,1080,label,26,"bold")
        a.text(x,1132,note,23,"cn",MUTED)
    a.rect(68,1192,1664,80,"#F7E5D7",12)
    a.text(90,1232,"先断电试装。夹具尺寸和开关动作必须实测，不能用手按 S1 代替互锁。示意图未包含完整外壳。",25,"bold",WARN)
    a.save(root/"guard/positions.png")


if __name__=="__main__":
    draw(Path(sys.argv[1]))
