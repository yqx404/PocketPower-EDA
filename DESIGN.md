# 钥匙扣供电底板 · 2026-12-20

## 实物与假设

已确认外观、两排引脚、天线和按键符合[实物及引脚图](https://michiel.vanderwulp.be/domotica/Modules/ESP32-C3-SuperMini-OLED/)，背面未见电池焊盘。原实机 OLED 为 72 × 40，SDA 5、SCL 6。保留 BOOT、复位和 USB。依据[引脚和板图](https://www.espboards.dev/esp32/esp32-c3-oled-042/)暂用 25 × 20.5 mm。具体批次、电源拓扑、板边、天线位置与高度均需量实物。天线端先悬空 6 mm，电池、铜和金属挂环避让，最终比较裸板与组装后的联网表现。挂环受力由后续外壳承受。

## 单口方案草案

~~~text
Type-C VBUS ─┬─ 板上隔离二极管 ────────────┬─ 板载 LDO → C3 + OLED
             ├─ BQ25170 → 带保护单节电池   │
             │                 ↓           │
             │              硬开关          │
             │                 ↓           │
             └─ 插电禁止升压 → TPS61023 → D2 ┘
~~~

5V 排针按 VBUS 处理，只取充电输入。升压经 D2 接板载隔离二极管之后的稳压器输入，需额外焊线。禁止接回 5V 排针或 3V3。必须先断开 USB 和电池，核实板上二极管方向、两端可焊性及 LDO 型号。如无隔离，暂停该接法。接 USB 时原板仍开机，关机指拔线后断开电池负载。保护电路及充电芯片仍有静态耗电。

|器件|候选参数|尚需验证|
|---|---|---|
|[BQ25170](https://www.ti.com/lit/ds/symlink/bq25170.pdf)|单节 4.20 V 版本电芯，VSET 27 kΩ，ISET 6.00 kΩ 对应标称 50 mA，预留至 56 mA|必须匹配电芯上限、温度检测 NTC、热耗散及 USB 总电流|
|[TPS61023](https://www.ti.com/lit/ds/symlink/tps61023.pdf)|升压目标 4.5 V，PWM 典型 0.595 V 基准，反馈上臂 657 kΩ、下臂 100 kΩ 初算|轻载电压、反馈容差、D2 压降、板载稳压器温升、欠压关闭与 USB 插拔互锁|
|电池与开关|1S 保护包，导线、保护板、开关均按至少 1.1 A 连续筛选|另核启动浪涌、短路保护、充放电温区和引线应力|

[乐鑫供电建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/esp-hardware-design-guidelines-en-master-esp32c3.pdf)给出 3.3 V、至少 500 mA 的供电能力。为屏幕和其他负载暂加 50 mA。按满预算、最低带载 3.2 V、效率 85%、余量 10% 折算，4.5 × 550 × 1.10 ÷ (3.2 × 0.85) 向上取整为 1001 mA。此为供电能力筛选值，不能据此估算日常续航。3.2 V 是设计边界，还需落实欠压关断。

## 选型和修改

1. [DNK 501520](https://www.fpbattery.com/wp-content/uploads/2024/06/fpbattery-501520-3.7V-150mAh-Lithium-Polymer-Battery-Specification.pdf) 的 150 mAh 规格仅给出 3C、10 ms 脉冲，连脉冲上限也只有 450 mA。排除该规格。
2. [Dinogy DLC-1S100APCM](https://dlm.center/en/products/li-pol-battery-for-rc-model-giant-power-dinogy-100-mah-3-7-v-20x16x7-5-mm-with-protection) 零售页列 100 mAh、15C，约 1.5 A，20 × 16 × 7.5 mm。页面显示无货，未取得原厂规格及整包限流证明。仅作体积和倍率参考，不把标称值写成验证通过。
3. A0 的 19 × 18 mm 放不下 20 mm 电池。A1 扩至 20 × 18 mm，宽度无装配余量。首次 CLI 快速重开时板列表尚未就绪，加入有界重试后成功。A2 修正概念页版本标记，重开再次成功。当前仅验证图元和预算，尚无元件封装、布线、ERC、DRC、制造文件或 FDM 模型。
4. 下一步核对实物电源节点，获取带保护电池完整规格。先用限流电源及模拟负载测试冷启动、掉电、反灌、USB 插拔和低压行为，再验证真实电池、Wi-Fi 发射及温升。记录关机漏电和每次联网消耗，再确定最小可用容量。

## 改为排针间夹电池后的约束

[ABrobot 资料目录](https://github.com/zhuhai-esp/ESP32-C3-ABrobot-OLED/tree/336cc562a9d3546eeb9fa53816b5f7f04b2c5c5d/Document)含尺寸图、引脚图和 PDF 原理图。[独立尺寸说明](https://learn.lonelybinary.com/manuals/c3oled/what-you-are-holding)给出相同的外形和排距。公开资料未确认具体生产批次。没有在该仓库找到可编辑的开发板 PCB 文件或明确的硬件开源许可证。

- PCB 外形 20.50 × 25.00 mm，不含 USB 伸出。两侧各 8 孔，排中心距 17.78 mm，同排孔距 2.54 mm，首末孔跨度 17.78 mm。若横向居中，两排中心离板侧边各 1.36 mm。首孔到 USB 侧板边的纵向尺寸未标注，不可默认纵向居中。
- 两条排针塑胶座若各宽 2.54 mm，中心对齐时净宽 15.24 mm。整包宽 14 mm 每侧仅余 0.62 mm，12 mm 每侧余 1.62 mm。A2 的 16 mm 宽样本无法放入，原有板框检查不能代表夹层可装配。优先查宽 12 至 14 mm、长 18 mm 以内的整包，另核引线、绝缘、厚度和天线净空。原先 20 mm 长的建议超出当前 18 mm 规划。
- A2 板长 18 mm 若覆盖首末孔，两端平均仅剩 0.11 mm 到孔中心，无法容纳完整 8 孔。短板可研究只连接 USB 端起前 6 位，跨度 12.70 mm，余下两位悬空。先核实纵向偏置、稳定性、孔径和板边余量。
- PDF 的 JP2 第 1 脚为 VUSB，经 D1 后才到 VCC5V，再由 ME6211 稳压。USB 插座的 VBUS 是引脚名，四个电源脚的网络标号均为 VUSB。仍需核对实物批次与二极管方向。排针没有单独引出 D1 后端。排针能解决机械连接，单口充放电电路仍待验证。OLED 接 SDA 5、SCL 6，与实测一致。

