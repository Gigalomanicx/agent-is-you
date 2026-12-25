# Tile Pair Kit

[English](README.md)

给本机安装的《Baba Is You》编辑器添加物件和对应的名词。这个独立工具面向 Windows Steam 版 483，包内没有角色图、游戏原版脚本或关卡。请自备有权使用的素材。

1. 在 spec.example.json 里填入尚未使用的物件名、文件名前缀和起始编号。每组会用掉两个连续的编辑器编号，保存关卡后请保持编号稳定。
2. 在 JSON 文件旁新建 Sprites 文件夹。示例需要六张 24×24 透明 PNG，分别命名为 sprig_0_1.png 到 sprig_0_3.png 和 text_sprig_0_1.png 到 text_sprig_0_3.png。
3. 在 Python 3.10 或更新版本中执行 `python pack.py spec.example.json garden.zip`。工具会核对文件名和 PNG 尺寸，每次构建请使用新的输出文件名。
4. 关闭游戏，查看 ZIP 清单。确认没有同名文件后，将 Data 文件夹合并到游戏目录。在编辑器里搜索 sprig。添加物件或名词都会带上另一半。卸载时先关游戏，仅移除 ZIP 清单里的文件。

移动角色需要把 walking 设为 true。按 `名称_姿势编号_帧号.png` 准备图像，每个姿势三帧，帧号为 1、2、3。文字块仍然只需三帧。

| 朝向 | 睡姿 | 步态 |
| --- | --- | --- |
| 右 | 31 | 0 至 3 |
| 上 | 7 | 8 至 11 |
| 左 | 15 | 16 至 19 |
| 下 | 23 | 24 至 27 |

游戏会用调色板给图像着色。物件和生效的名词使用白色，未生效的名词使用灰色。使用这些物件的关卡需要配套安装生成的文件。出现编辑器编号或物件名冲突时，脚本会跳过注册。


Tile Pair Kit 属于 [Gigalomanicx 的 AGENT IS YOU 项目](https://github.com/Gigalomanicx/agent-is-you)，采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) 许可。自行提供的美术素材继续适用各自的许可条件。
