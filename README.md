# PocketPower-EDA

#嘉立创EDA AI生态热身赛

拟投工具生态赛道。面向小型电池供电的叠板设计，计划将电流预算、禁布区域、板框生成和嘉立创 EDA 专业版回读放进同一套可重跑流程。

## 2026-12-20 需求记录

首个验证对象是随身携带的 ESP32-C3 0.42 英寸 OLED 钥匙扣。平时机械关机，偶尔联网。先约束平面尺寸，再选择满足无线峰值的最小电池。保留屏幕、按键、下载口，FDM 外壳等实板验证后设计。旧固件不属于本项目。

[活动说明](https://oshwhub.com/activities/ai-hardware-tool-ecosystem#l-faq)。此仓库记录开发过程，尚未报名或提交作品。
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

开发使用 AI 辅助，运行时无需模型。拟投工具生态赛道。保留从需求、反例、修改到复测的独立提交。活动页标明报名及提交于 2027-02-12 截止。后续需要完成赛前 CLI 练习核对、报名、授权许可选择、实测与演示视频。演示要从空目录复现，展示失败样例、参数修改、重开测量和适用边界，简介保留本页顶部完整话题。仓库公开不意味着已报名。
