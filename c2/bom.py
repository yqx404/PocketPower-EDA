"""Purchasing references for a single C2 carrier. This is not an automated placement file."""
from pathlib import Path
import csv
import sys
from .design import build

ROWS=[
("J1 J2","1×8 直排针","2.54 mm，方针 0.64 mm 待量","两板净距 7 mm，塑胶靠电源板。购前核对可焊长度和塑胶条高度 2.54 mm",""),
("J3","单节带保护锂聚合物成品电池","两根绝缘引线，焊孔 0.8 mm","3.7 V，满充 4.20 V。先用模拟器，正负绝不可反接",""),
("J4","103AT-2，10 kΩ NTC","两根绝缘引线，焊孔 0.8 mm","J4.1 接 TS，J4.2 接地。探头与电芯热接触并绝缘",""),
("S1","TQ-2514","常开检测开关，带两定位柱","核对柱距、平面方向、行程和实际按压位置","C669802"),
("U1","BQ25170DSGR","WSON-8，DSG，2 × 2 mm","9 脚散热焊盘接地。4.20 V，约 52 mA","C5208201"),
("U2","TPS61023DRLR","SOT-563，DRL","升压。反馈值对应 PWM 典型约 5.06 V，测量点在 D2 前","C919459"),
("U3","TLV809EA30DBZR","SOT-23-3，DBZ","必须是引脚 1 接地的低有效推挽版。3.08 V，200 ms",""),
("Q1","AO3400A","SOT-23-3","AOS。1 栅，2 源，3 漏。电池模式拉低 TS","C20917"),
("D2","PMEG2010ER,115","SOD-123W","肖特基二极管，20 V / 1 A。条纹朝 USB 端","C82288"),
("L1","ZEMS303012-1R0M","3.0 × 3.0 × 1.2 mm","1 µH，按峰值电流、饱和电流、温升和直流电阻核实","C49009159"),
("R1","5.76 kΩ ±1%","0603","ISET，充电电流设定",""),
("R2","27 kΩ ±1%","0603","VSET，4.20 V 档",""),
("R3","22 kΩ ±1%","0402","RUN 下拉",""),
("R4","750 kΩ ±1%","0603","反馈上臂",""),
("R5","100 kΩ ±1%","0603","反馈下臂",""),
("R6","150 Ω ±1%","0402","检测开关限流，核对脉冲额定值",""),
("R7","100 kΩ ±1%","0402","EN 下拉",""),
("C1 C2","4.7 µF 10 V","0603 X5R 或 X7R","输入、输出各一，核对直流偏压后有效值",""),
("C3","10 µF 10 V","0805 X5R 或 X7R","升压输入储能，核对直流偏压后有效值",""),
("C4 C5","22 µF 10 V","0805 X5R 或 X7R","升压输出两个并联，确认 5 V 下有效值和稳定性",""),
("C6","100 nF 10 V","0603 X7R","监控电源去耦","")]


def write(folder):
    data=build()
    refs=[r for group,*_ in ROWS for r in group.split()]
    if sorted(refs)!=sorted(data.parts):
        raise ValueError("BOM coverage")
    with (folder/"BOM.csv").open("w",encoding="utf-8-sig",newline="") as file:
        w=csv.writer(file)
        w.writerow(["位号","数量","型号或数值","封装或连接","备注","立创候选编号","参考链接"])
        for group,val,pkg,note,lcsc in ROWS:
            url="https://www.lcsc.com/product-detail/"+lcsc+".html" if lcsc else ""
            if group=="U3":
                url="https://www.ti.com/product/TLV809E/part-details/TLV809EA30DBZR"
            w.writerow([group,len(group.split()),val,pkg,note,lcsc,url])
    print(len(refs),"refs",len(ROWS),"BOM lines")


if __name__=="__main__":
    write(Path(sys.argv[1]))
