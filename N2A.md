# N2A 同面测温和共用焊位

2026-12-21  ·  工具生态赛道开发记录

这次在 [N2 版本](https://github.com/yqx404/PocketPower-EDA/tree/0c5149d1e14850632f4918402e9d39a1eca008cd) 上把 J4 温度排针换成顶层 0603 的 RT1。RT1 的两端接 TS 和 GND，J3 电池接口保持原位。对比前后两份 BOM，另外 13 个位号的料号、封装、层和坐标均不变。

| RT1 只装一颗 | 选料 | 作用 |
|---|---|---|
| 默认 NTC | 村田 NCP18XH103F03RB，C13564 | 25 °C 时 10 kΩ，感知 PCB 局部温度 |
| 台架固定电阻 | 厚声 0603WAF1002T5E，C25804 | 10 kΩ ±1%，禁用基于 TS 的高低温保护 |

贴合的电池会通过板材传热。元件自热和热传导延迟会影响读数，尚未实测板温能否跟踪电芯温度。N2A 仍是台架验证板，电池供电时 USB 口带电，请勿接电脑。温度输入参考 [TI BQ25170 第 16 页](https://www.ti.com/lit/ds/symlink/bq25170.pdf#page=16)，NTC 规格见 [C13564](https://item.szlcsc.com/14214.html)。

## 可复现过程

使用 [N2 记录](N2.md) 中的 CLI 版本和 Python 依赖，额外安装 openpyxl。先确认 doctor 返回的 connected 和 versionMatch 均为 true。新建的元件缓存使用仓库外的 ../design/work/n2a/Stage 目录，不依赖原 N2 的 J4 库缓存。只在首次创建缓存时运行 catalog。工程生成需要新目录。

```powershell
lceda-pro doctor | Out-String
python -B -m n2.catalog
python -B -m n2.project ../design/Pocket-N2A
python -B -m n2.check ../design/Pocket-N2A --views
python -B -m n2.cam ../design/Pocket-N2A
python -B -m n2.options ../design/Pocket-N2A
```

装配脚本先核对两份回读网表、顶层位置和立创库内的实际封装标识。RT1 与 R3 的 10 kΩ 电阻使用同一封装，脚本复用 R3 的物料属性生成第二份 BOM 和坐标表，随后重读两份表，确认只有 RT1 对应行变化且所有几何坐标不变。两套文件二选一，共用一份 Gerber。

重开检查 14 个器件、56 个焊盘、9 个命名网络，ERC、DRC 违规和飞线均为 0。原 J4 的两个通孔已移除，增加一个地过孔，钢网开口从 28 个变为 30 个。丝印未压窗，部分库丝印离阻焊窗不足 0.10 mm。详见 [N2A 检查结果](N2A-check.json)。
