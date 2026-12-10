# Terminal Plant v0.1

一株以现实时间为土壤、以终端为花盆的植物。

> This is not a productivity tool.
>
> This is not a virtual pet.
>
> It is simply a plant that happens to live in your terminal.

**[下载源码 ZIP](https://github.com/NaMingshizume/terminal-plant/archive/refs/heads/main.zip)** · [第一次运行](#第一次运行) · [命令行](#命令行)

解压后，Windows 用户双击 `Start Plant.cmd` 即可启动。植物从一粒种子开始，关掉终端也会在下次打开时补算生长。输入 `w` 浇水，`l` 看记录，`c` 看树冠。使用 Python 3.12 或更新版本，存档保存在本机。

## 第一次运行

下载或克隆本仓库。Windows 用户安装 Python 3.12 或更新版本并启用 Python Launcher（`py`），然后双击 **`Start Plant.cmd`**。若项目内已有 `.runtime/`，启动器会使用那份便携运行环境。

也可以在项目目录运行 `python -m plant --data-dir ./data --interactive`。不需要额外的 Python 依赖。

第一次是一粒种子。约 1～3 天发芽，第三天起展开第一片叶子，约 3～5 周出现第一根侧枝。每天未必有明显变化，这是它的节奏。

窗口下方输入 `w` 浇水、`l` 看记录、`r` 刷新、`i` 看枝条、`s` 休眠或唤醒、`c` 看树冠、`h` 看帮助。**直接按回车关闭**。

可以随时关掉窗口或电脑。不需要后台程序，不要求每天浇水，也没有签到、任务、奖励或死亡惩罚。关闭期间的成长会在下次打开时补算。

## 文件位置与备份

解压后可以将整个项目放在你选定的位置：

```text
terminal-plant/
   ├─ LICENSE              MIT 许可证
   ├─ Start Plant.cmd      双击启动
   ├─ plant.cmd            命令行入口
   ├─ .runtime/            可选便携运行环境，源码包不包含
   ├─ plant/               程序代码
   ├─ tests/               自动化测试
   ├─ tools/               安装与验证工具
   ├─ docs/                原始开发计划
   └─ data/
      ├─ active/
      │  ├─ plant.json     你的植物
      │  └─ backup.json    上一份安全存档
      ├─ garden/           为未来的旧植物档案预留
      └─ config.json
```

存档采用临时文件写入、`fsync`、原子替换，另保留上一份备份。损坏时自动尝试备份，损坏原件另外保留。两份都损坏时会停止并保留文件，不会把植物重置成新种子。多个窗口保存时会互相等待，避免覆盖。

**备份整株植物时，关闭所有盆栽窗口，再复制整个 `data` 文件夹。** 复制整个项目文件夹也可以连同运行环境一起保留。

Windows 双击启动器使用香港时区 `+08:00`，存档放在项目的 `data/`。源码仓库不包含存档，第一次运行会建立自己的存档。

移动整个项目文件夹后，内部启动器仍能使用；原桌面快捷方式需重新创建。

## 命令行

在本目录打开 PowerShell：

```powershell
.\plant.cmd seed                       # 首次种植；已有植物不会被覆盖
.\plant.cmd                            # 查看
.\plant.cmd water                      # 浇水
.\plant.cmd log                        # 最近的成长记录
.\plant.cmd log --all                  # 完整记录
.\plant.cmd inspect                    # 枝条列表
.\plant.cmd inspect 1                  # 查看侧枝 1 的历史
.\plant.cmd sleep                      # 休眠，仍记住真实时间
.\plant.cmd wake                       # 唤醒（也可 sleep --wake）
.\plant.cmd --root                     # 根部
.\plant.cmd --canopy                   # 树冠
.\plant.cmd --branch 1                 # 指定枝条
.\plant.cmd prune 1                    # 先看永久操作提示
.\plant.cmd prune 1 --yes              # 确认永久修剪侧枝及其子枝
```

只有在尚未种植时，`seed --name "小芽"` 才会给第一株命名；现有植物不会因再次执行 `seed` 被替换。修剪保留历史记录，不删除存档中的枝条。主干不能修剪。

如果使用自己安装的 Python 3.12+，在项目目录运行：

```text
python -m pip install .
plant seed
plant
```

目前没有发布到 PyPI，所以安装这份源码应使用 `pip install .`。通用的 `plant` 命令默认存档位置是 Windows `%APPDATA%/TerminalPlant/`、Linux/macOS `~/.terminal-plant/`。如果要查看这份桌面植物，请使用 `plant --data-dir "本项目的 data 完整路径"`，或继续使用 `plant.cmd`。

## 时间、结构与随机性

每株保存独立种子、出生时间、基因、固定坐标、每根枝条和叶片的出生/脱落时间及成长事件。已发生的结构不会在重启时重新生成。

随机值由种子、固定事件序号和稳定标签派生。时间块由植物的绝对年龄决定：首月每 6 小时、一年内每天、之后逐步按周或更长时间块推进。**相同种子和相同照顾历史，每天打开或离线一年再打开会得到相同结果。** 浇水会轻微影响接下来几天的生长机会，重复浇水不会叠加；没有浇水也会继续活着。

时间向后调整时，保留上次的时间和结构，不倒着生长；只有再次超过上次记录时间才继续推进。多年时间跳跃采用固定的粗粒度时间块，不逐秒模拟。

## 验证

无需另装测试库：

```powershell
python -B -m unittest discover -s tests -v
```

测试覆盖 1 小时、1 天、7 天、30 天、1 年与 20 年离线推进，时钟回退、随机稳定性、重启恢复、备份恢复、写入中断、并发启动、休眠与唤醒、浇水、季节、永久修剪，以及宽度 40/80/120 下的渲染。

## 当前限制

- v0.1 只有一株植物；`garden` 目录和每年记录已预留，尚无花园或年轮界面。
- 使用北半球温带四季，不接真实天气；不开花，不模拟疾病或复杂植物学。
- 年龄很大时只采样较粗的时间块，季节细节会更简略。
- 字符画保持原坐标，不随窗口缩放；长大后会局部显示并提示查看树冠或枝条。
- 实际字形由终端字体决定，旧终端可能需要选择支持 Unicode 的等宽字体。
- 本地备份无法抵御整个文件夹或磁盘丢失；长期养育时可偶尔复制 `data` 留存。

它只是和你生活在同一台电脑里。
