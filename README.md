# PocketPower-EDA

#嘉立创EDA AI生态热身赛

已申请工具生态赛道。面向小型电池供电的叠板设计，计划将电流预算、禁布区域、板框生成和嘉立创 EDA 专业版回读放进同一套可重跑流程。

## 2026-12-20 需求记录

首个验证对象是随身携带的 ESP32-C3 0.42 英寸 OLED 钥匙扣。平时机械关机，偶尔联网。先约束平面尺寸，再选择满足无线峰值的最小电池。保留屏幕、按键、下载口，FDM 外壳等实板验证后设计。旧固件不属于本项目。

[活动说明](https://oshwhub.com/activities/ai-hardware-tool-ecosystem#l-faq)。此仓库记录开发过程，已提交报名立项申请，尚未提交最终作品。
## N2A 同面测温与替代装配

[同一块板的两种装配](N2A.md) · [重开及制造层检查](N2A-check.json) · [装配选项校验脚本](n2/options.py)

把 J4 两针温度接口换成顶层 0603 的 RT1，保留电池排针。工具验证两款物料共用同一封装，再分别导出 NTC 和固定电阻装配数据。仅供台架使用，电池供电时禁止接电脑。板温与电芯温度存在偏差，实物尚未验证。

## N2 台架样板

[系统库选型和制造层复核](N2.md) · [两次检查结果](N2-check.json) · [N2 原版工具源码](https://github.com/yqx404/PocketPower-EDA/tree/0c5149d1e14850632f4918402e9d39a1eca008cd/n2)

N2 验证双刀关断和无升压供电，尺寸 20.50 × 25.00 mm。电池供电会使开发板 USB 接口带电，限受控台架使用，禁止接电脑。尚未打样。

## 历史板型 C2

[同尺寸供电板与验证限制](C2.md) · [回读及实铜检查](C2-check.json) · [复现脚本与过程](c2/README.md)

C2 改用两排各八孔。电源板只接原板 5V 和 GND，保留开发板 D1。USB 插口与 5V 共网，使用电池必须配合实体互锁并实测。供电、互锁和射频尚未实测。A2、B1a 仅供查阅早期决策，不能混用它们的接线表。

![C2 顶层、底层和装配对照图](c2/board.png)

## 复现

Windows 上安装 Python 3.10 或更高版本和嘉立创 EDA 专业版，将 lceda-pro 加入 PATH，启动编辑器。在仓库根目录用 PowerShell 执行。预算与单测只用 Python 标准库。已测 Python 3.14、EDA 4.1.128.eafc08c8。生成时使用空闲的新目录名，已有目录不会覆盖。

~~~powershell
python -B -m unittest -v
python -B budget.py keychain.json
python -B layout.py keychain.json Pocket-A2
python -B verify.py Pocket-A2/Pocket-A2.eprj3 keychain.json
~~~

第二条命令对本案例预期退出 1，仍可独立生成机械研究稿。0 表示输入符合当前预算条件，1 表示存在问题，2 表示输入错误。工程需整目录保留。验证脚本检查 doctor、打开专用无窗口会话、读取说明页和 PCB 几何并关闭该会话。[回读样本](checked.json)与[设计记录](DESIGN.md)可供比对。

## 目标验收表

|目标|复现命令|预期结果|状态|
|---|---|---|---|
|合成参数恰好可装入|python -B -m unittest test_budget.Cases.test_synthetic_fit|1001 mA，无预算告警|通过|
|放电不足|python -B -m unittest test_budget.Cases.test_weak_even_using_pulse_as_upper_bound|出现 LOW_CONTINUOUS_MA|通过|
|板框侵入天线带且电池超宽|python -B -m unittest test_budget.Cases.test_antenna_and_cell|同时报告两种越界|通过|
|真实样例缺规格|python -B budget.py keychain.json|五项待确认|符合预期|
|原生工程重开|上述最后两条命令|20 × 18 mm，四区和 6 mm 天线参考带，六条说明|通过|
|硬件闭环|实物尺寸、供电、温升、射频和充放电测试|记录实测波形与数据|待做|

JSON 长度用 mm、电压用 V、电流用 mA。rf 为端部预留深度。pack_w、pack_h 应填含保护板和引线折弯的最大包络。电池和电源器件分层，允许电池在平面旋转 90°。工具只做二维矩形初筛，忽略厚度、圆角、装配公差与元件间距。板框外的参考带只在文档层显示。电源概念页按本案例生成，未建立电气网络。禁止据此投板。

## 参赛记录

开发使用 AI 辅助，运行时无需模型。已申请工具生态赛道。保留从需求、反例、修改到复测的独立提交。活动页标明报名及提交于 2027-02-12 截止。后续需要完成CLI 练习核对、授权许可选择、实测与演示视频。演示要从空目录复现，展示失败样例、参数修改、重开测量和适用边界，简介保留本页顶部完整话题。仓库公开不意味着已报名。


## 低成本选型与报名记录

2026-12-20 以「PocketPower-EDA 电池选型与叠板校验工具」申请工具生态赛道，提交后平台状态为审核中。表单的计划模型厂商显示 ChatGPT，当前命令行工具独立运行，尚未做模型兼容性验证。

电池优先按淘宝、拼多多常见成品包的尺寸和容量寻找，暂不绑定品牌。先比较约 100 至 150 mAh、平面尺寸在 20 × 18 mm 内的单节电池。电芯编码只用于搜索，需要另核含保护板和导线的最大外形。开发验证阶段优先易测、资料齐全的器件。后续按同一采购数量比较替代料、外围件和焊接费用。

~~~powershell
python -B compare.py keychain.json examples.json
python -B -m unittest -v
~~~

examples.json 是三个模拟输入，无真实报价。预期 A 待查，B 放电缺口 701 mA，C 尺寸越界。新样本填写整包长宽和厚度（mm）、容量（mAh）、含运费分摊单价（yuan），以及整包持续放电、最大允许充电电流（mA）和保护情况。未知电流或价格可留 null。结果按 fit、review、exclude 分组，组内先按价格再按体积排序。报价缺失排在组末。厚度只参与体积计算。容量不能代替放电能力，fit 只表示通过当前参数检查。实物隔离与尺寸未核实时仍会标为 review。

## B1a 夹层供电板

[装配与验证说明](B1.md) · [重开后的网表检查](B1-check.json)

B1 为固定板型的双层布线案例，与前面的 A2 参数化机械草图独立。运行目录为仓库根目录。先在 Python 环境装入 Shapely 和 PyMuPDF，再按顺序运行。输出目录必须不存在。验证脚本仅用于新生成的测试工程，带 --fill 的命令会保存工程，重开会更新本地报告和预览。

~~~powershell
python -m pip install shapely==2.1.2 pymupdf==1.28.2
python -B budget.py stack.json
python -B generate.py ABrobot-16 --full
python -B validate.py ABrobot-16
python -B generate.py Pocket-B1a
python -B validate.py Pocket-B1a --fill
python -B validate.py Pocket-B1a
python -B audit_b1.py Pocket-B1a
python -B fit.py Fit-B1.pdf
~~~

预算检查预期返回 1，五项未确认。参考工程应读到 16 个孔，B1 应读到 58 个焊盘且三份脚号网络一致。fit.py 输出 A4 实际尺寸比对图。不要将图形和网表检查通过当成实物验证完成。

