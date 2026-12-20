# C2 工具链和试验过程

先阅读[供电板说明](../C2.md)。这个示例只针对一个已知板型。自定义尺寸需要重新定义封装坐标、约束和走线。脚本能查出几何错误和导出差异，不会自动替任意板型完成电源设计。

## 从空目录复现

在仓库根目录运行 PowerShell。启动嘉立创 EDA 专业版，确保 lceda-pro 位于 PATH，doctor 中 connected 和 versionMatch 均为 true。验证过的编辑器版本是 4.1.128.eafc08c8。CAM 解析用 Python 3.11，工程生成和 PDF 导出也分别跑过 Python 3.14。图纸默认使用 Windows 已安装的微软雅黑、Arial 和 Consolas。项目目录必须是新目录。

~~~powershell
python -m pip install "shapely>=2.1,<3" "gerbonara==1.5.0" "pillow>=11" "pymupdf>=1.26"
python -B -m unittest -v
python -B budget.py c2/config.json
lceda-pro doctor | Out-String
python -B -m c2.project Pocket-C2
python -B -m c2.check Pocket-C2
python -B -m c2.cam Pocket-C2
python -B -m c2.stencil Pocket-C2
python -B -m c2.bom Pocket-C2
python -B -m c2.drawing Pocket-C2
python -B -m c2.guide Pocket-C2
~~~

预算命令应报告 1211 mA 和五项待确认，返回 1。模拟器和几何图不替代电池、隔离和实物尺寸的确认。check 会在本次打开的专用会话中铺铜保存，关闭并重开，比较设计表、原理图与 PCB，再导出生产层。不要在同一目录同时编辑。只回读已有工程可运行以下命令，仍会更新回读记录。

~~~powershell
python -B -m c2.check Pocket-C2 --read-only --no-export
~~~

[样例检查结果](../C2-check.json)只保留统计指标。供用户本地复核的原始 EDA 会话结果不提交仓库。Gerber 解析器限定在该版本的输出格式，须保留原始文件名。以原始顶层钢网的几何为基准验证可选替代文件。

## 设计记录

1. B1a 缩短板长，原板 D1 后需再焊一根供电线。旧版 VUSB 线中心到板边 0.515 mm，减去 0.35 mm 线宽的一半得 0.340 mm。将旧走线条件加入负向单测。
2. C2 将板长扩至 25 mm，中心留出 14.5 × 6 mm 双面无铜区。走线和地铜都以 1 mm 为最小边距。固定位置的排针按单独的 0.55 mm 规则检查。把线宽、圆角和孔径计入几何检查。
3. 第一轮编辑器回读发现 R3 地网未通。先接至 U3、R5 地回路，再将该支路接至 J4 地焊盘。铺铜保存后重开，飞线清零。按照导出的形状切掉钻孔并重建导电连通分量，检验每个信号的连通性和每个空脚的独立性。
4. 导出检查发现 U2 的 1 脚丝印距阻焊开窗只有约 0.055 mm。移动丝印后最小间距约 0.207 mm。实铜和钻孔复查同时通过。
5. 尝试在编辑器里设置散热焊盘助焊扩展，一键导出的默认开口仍在。独立生成双窗 GTP，要求改动范围恰好等于 0.9 × 0.2 mm 的中心条带。原始 Gerber 保持不变。
6. 将工程与报告打包后，在新目录解压回读，对照 73 个脚、91 个含过孔的 IPC 接点及全部实铜指标。预算和板级单测共通过 18 项。

## 独立互锁试验

guard.py 与 guard_view.py 是用于检查电源开关布置的夹具草模，未集成外壳。可选依赖为 CadQuery 2.8。以实物核准装配参数后再试制。夹具不会影响 PCB 工程生成。

~~~powershell
python -m pip install cadquery==2.8.0
python -B -m c2.guard Pocket-C2/guard
python -B -m c2.guard_view Pocket-C2
~~~

假设两排方针截面 0.64 mm，排针塑胶条高 2.54 mm 并紧靠电源板内面，原板厚度暂取 1.2 mm。[TQ-2514 图纸](https://atta.szlcsc.com/upload/public/pdf/source/20200619/C669802_0AC8B2B06E3BB16714740258C225B734.pdf)给出的开关动作高度为 4.70 mm，最深位置 3.45 mm。夹具参考面为电源板元件面。测试只比较名义实体和移动包络，不验证弹性、接点抖动、侧向推力、错位插拔、残余电压或耐久性。首次行程测试发现凸台与右侧导轨重叠，调整后标称包络通过。开关不能由使用者在插线状态直接触发。
