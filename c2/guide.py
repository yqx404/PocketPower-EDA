"""Print-to-scale A4 fit check plus power-up notes."""
from pathlib import Path
import sys
import json
import pymupdf as pdf
from .design import build

MM=72/25.4


def col(s):
    return tuple(int(s[i:i+2],16)/255 for i in (0,2,4))


NAVY=col("132F44")
TEAL=col("087C74")
GREY=col("496170")
LINE=col("C2D4CF")
WARN=col("994022")
LIGHT=col("E8F2EE")
CREAM=col("FAEBDD")
WHITE=(1,1,1)


def pt(x,y):
    return pdf.Point(MM*x,MM*y)


def rect(x,y,w,h):
    return pdf.Rect(pt(x,y),pt(x+w,y+h))


def output(folder):
    doc=pdf.open()
    b=build()
    d=json.loads((folder/"cam.json").read_text())
    check=json.loads((folder/"eda.json").read_text())[-1]
    if d["errors"] or check["drc"]!="passed":
        raise ValueError("CAM or PCB problems")
    def sheet():
        page=doc.new_page(width=210*MM,height=297*MM)
        for key,font in [("YH","msyh.ttc"),("YHB","msyhbd.ttc")]:
            page.insert_font(fontname=key,fontfile=str(Path("C:/Windows/Fonts")/font))
        return page
    def txt(x,y,s,sz=9,c=NAVY,bold=False):
        p.insert_text(pt(x,y),s,fontname="YHB" if bold else "YH",fontsize=sz,color=c)
    def line(x,y,x2,y2,c=LINE,width=.55):
        p.draw_line(pt(x,y),pt(x2,y2),color=c,width=width)
    def bg(x,y,w,h,c):
        p.draw_rect(rect(x,y,w,h),fill=c,color=None)
    def foot(i):
        line(12,279,198,279)
        txt(12,286,"PocketPower-EDA     /     C2      •      设计复核稿，未打样、未通电",8,GREY)
        txt(181,286,f"0{i}   /   02",8,TEAL,True)
    p=sheet()
    p.insert_image(rect(9,8,192,133.2),filename=str(folder/"board.png"))
    txt(13,155,"孔位纸样    /    仅下方两块板框为 1∶1",15,NAVY,True)
    txt(13,164,"按 A4 原始大小 100% 打印，关闭适合页面。先量横纵两条标尺，再用排针对孔。",9.5,GREY)
    for ox,mirrored,title in [(22,False,"电源板外侧"),(77,True,"原板屏幕面")]:
        oy=188
        txt(ox-1,178,title,10,TEAL,True)
        txt(ox+5,185,"USB 端",7,GREY)
        p.draw_rect(rect(ox,oy,b.w,b.h),color=NAVY,width=.38,radius=1/b.w)
        for k,q in b.pins.items():
            if not q.drill or (mirrored and not k.startswith(("J1.","J2."))):
                continue
            x=ox+(b.w-q.x if mirrored else q.x)
            y=oy+q.y
            color=WARN if k=="J2.1" else NAVY
            p.draw_circle(pt(x,y),q.drill/2*MM,color=color,width=.35)
            if k=="J2.1":
                p.draw_rect(rect(x-.8,y-.8,1.6,1.6),color=color,width=.35)
                txt(x-8 if not mirrored else x+2.2,y+.75,"5V",6,WARN,True)
        if not mirrored:
            for x,y,dia in b.holes:
                p.draw_circle(pt(x+ox,y+oy),dia/2*MM,color=TEAL,width=.35)
        line(ox+3,oy+19,ox+17.5,oy+19,TEAL,.35)
        txt(ox+6.25,oy+22.8,"天线端",6,TEAL)
    x,y=34,226
    line(x,y,x+50,y,TEAL,1)
    for t in range(0,51,5):
        line(x+t,y-1.6 if not t%10 else y-.6,x+t,y+1,TEAL,.6)
    txt(48,233,"50.00 mm",8,TEAL,True)
    line(113,180,113,230,TEAL,1)
    for t in range(0,51,5):
        line(111 if not t%10 else 112,180+t,114.3,180+t,TEAL,.6)
    txt(118,206,"50 mm",7,TEAL,True)
    for i,s in enumerate(["外形 20.50 × 25.00 mm","排距 17.78 mm，节距 2.54 mm","首孔距 USB 边暂按 2.54 mm","排针成品孔暂按 1.00 mm","双层板，暂按厚 0.80 mm","名义板间净距 7.00 mm"]):
        txt(132,182+i*8.5,s,8.3,NAVY if i!=2 else WARN,i==2)
    bg(12,242,186,29,LIGHT)
    txt(16,251,"先量首孔，再确认叠板方向",11,TEAL,True)
    txt(16,259,"原板照片只能用来确认方向。首孔偏移、圆角、原板厚度和排针实际截面还需要实板确认。",9)
    txt(16,266,"电源板元件朝外，原板 OLED 朝另一侧。USB 边始终朝上，翻面后 5V 会从左上换到右上。",9)
    foot(1)
    p=sheet()
    txt(12,18,"POCKETPOWER    /    C2      ·      POWER & BRING-UP",9,TEAL,True)
    txt(12,33,"供电路径与上电前核对",19,NAVY,True)
    txt(12,43,"原开发板不拆件，不焊 D1 飞线。两排共 16 孔，仅 5V 和 GND 两孔承担电气连接。",9.5,GREY)
    for y,mode,colr,one,two in [
        (52,"USB 档",TEAL,"挡片让开，S1 断开。插线后 USB 直接给开发板供电，","并经 J2.1 和 U1 给电池充电。拔线后关闭升压，仍有静态耗电。"),
        (78,"电池档",WARN,"挡片先阻挡插线，再闭合 S1。Q1 拉低 TS 停充。U3 检查电压，","U2 升压，经 D2 和 J2.1 给原板供电。此时原板 USB 口也带电。")]:
        bg(12,y,186,23,LIGHT if colr==TEAL else CREAM)
        txt(16,y+13.5,mode,11,colr,True)
        txt(49,y+9,one,9.0)
        txt(49,y+16,two,9.0)
    txt(12,114,"焊盘速查",13,NAVY,True)
    tab=[("J2.1  /  J2.2","右上方孔 5V，下一孔 GND。J2.3 的 3V3 空置，J1 全排无信号。"),
         ("J3.1  /  J3.2","电池正极接上方方焊盘，负极接下方圆焊盘。禁止反接。"),
         ("J4.1  /  J4.2","温度探头 103AT-2 接 TS 和 GND，探头须绝缘并贴靠电芯。"),
         ("D2  /  U1","D2 条纹朝 USB 端。U1 的 1 脚在右下，中心 9 脚接地。"),
         ("U2  /  U3  /  Q1","U2 与 Q1 的 1 脚在左上，U3 的 1 脚在右下。核对 BOM 完整型号。")]
    for i,(ref,note) in enumerate(tab):
        y=121+i*10
        line(12,y,198,y)
        txt(13,y+6.5,ref,8.5,TEAL,True)
        txt(52,y+6.5,note,8.6)
    txt(12,184,"先用限流测试台验证，分阶段接入负载",13,NAVY,True)
    for i,(topic,body) in enumerate([
        ("01   断电","对孔并核实原板 5V 与 USB VBUS 的通断。查 J3 极性、焊桥和 D2 方向。"),
        ("02   互锁","不带电反复试插。在插头能进入的任何位置，S1 都应断开，插线后不能合闸。"),
        ("03   升压","用限流模拟电池和电子负载单独测试电池档。测 D2 前后、低压重启和停机余压。"),
        ("04   充电","用可吸收电流的电池模拟器验证充电、温度保护和禁止自充。检查 4.20 V 与电流。"),
        ("05   整机","以上通过后再装开发板。测无线发射时 3V3 谷值、USB 拔插、温升和装配前后信号。")]):
        y=196+i*10
        txt(13,y,topic,8.5,TEAL,True)
        txt(39,y,body,8.25)
    bg(12,245,186,26,CREAM)
    txt(16,254,"D2 隔不开 USB 插头与 J2.1，不能代替挡片。",10,WARN,True)
    txt(16,262,"互锁、供电和电芯规格未验证前，不接电脑 USB 或真实电池。严禁用手按住 S1 再插线。",8.7,NAVY)
    foot(2)
    doc.set_metadata({"title":"PocketPower C2 | 孔位纸样与供电核查","author":"PocketPower-EDA"})
    doc.subset_fonts()
    doc.save(folder/"C2-fit.pdf",garbage=4,deflate=True)
    doc.close()


if __name__=="__main__":
    output(Path(sys.argv[1]))
