# Pixel Desktop Pet 桌面像素宠物

[English](#english) | [中文](#中文)

![preview](docs/preview.png)

**Pixel Desktop Pet** 是 DSH 插件 **Pixel Companion（像素伴侣）** 的 Windows 独立桌面版：把 Clawd、猫、龙、鲸鱼以及三只迷你螃蟹（cowboy / shades / wizard）变成一群自由行走、始终置顶的透明像素宠物，它们会在屏幕底部散步、互相碰撞、叠罗汉、被拎起来扔出去，还会自己做各种随机表演。

> 本项目是基于 **CryingCamel/Pixel-Companion** 的二次开发。Pixel Companion 又改编自 **RMvdesi/obsidian-prism**。完整来源、许可证与署名请见[许可证与来源](#许可证与来源) 一节。

---

## 中文

### 软件说明

- 7 种宠物：主宠物 `clawd`、`cat`、`dragon`、`whale`，迷你宠物 `cowboy`、`shades`、`wizard`。
- 透明、鼠标可穿透的置顶覆盖层（Windows 11 上会去除 1px 的 DWM 边框），只有宠物本体响应鼠标。
- 2D 小物理世界：重力、按显示器工作区落地的地面、边缘反弹；宠物之间通常只是擦肩而过，偶尔的迎面相撞才带质量权重的反冲小跳与表情/特效。
- **叠放**：宠物落到另一只头上会叠上去并跟随底座移动；堆叠可任意层；上方的重量会把下方宠物压扁（阻尼弹簧 squash）；叠在头上的宠物停几秒（4–8 秒）后会自己跳开。被压在中间的宠物若正处于互动/表情姿势，计时结束后会恢复待机，不会一直卡在互动状态。
- **拖拽 / 投掷**：按住拖动可以拎起宠物（悬挂姿势），松手带速度扔出；快速甩动撞到别的宠物会把它撞飞并进入眩晕（扁平、星星环绕），头上的乘客也会被甩落；从高处（约 450px 以上）落下或快速向下拖拽（约 950px/s 以上）砸到别的宠物上，会把下面的宠物砸扁（压到很扁、触发撞击特效并短暂定住），头上的乘客也会被震落。
- **随机表演**：空闲时宠物会从各自种类的动作池中随机挑选表演，和插件里的聊天宠物一致：Clawd 会打磨（polish）、吃东西、伸懒腰；小猫会理毛、吃鱼、追逐光点（chaseDot）、猫咪伸懒腰与打哈欠伸展（yawnStretch）；小龙会喷火（dragonFlame）；小鲸会喷水柱（whaleSpout）；所有宠物还共享挥手、挥手示意、深夜小酌、写字以及各类斜杠动作（plan/goal/boost/team/browser/compact/schedule/grill/learnBook/learnBulb）和彩蛋动作（onFire、cheerSticks、rickroll、siren）等，并伴随漂浮特效（音符/爱心/星星/青筋等）。深夜（23:00–05:00）打哈欠/伸懒腰类动作出现概率更高。
- **七彩彩虹猫**：小猫在空闲随机表演时有一定概率（约 16%）触发彩虹事件——身体与阴影变成流动的彩虹渐变色（眼睛等其它像素保持原样），耳尖冒白星，并播放转圈跳跃姿势，持续约 1.7 秒；彩虹期间小猫会继续正常活动（优先散步），不会停在原地不动。参考插件的随机表现（属于随机事件，不一定每次都会出现）。
- **眨眼**：主宠物和小螃蟹在待机/散步时会不时眨眼（眼睛半闭 → 全闭，两帧各约 50ms，偶尔连眨两次），与插件里聊天宠物的眨眼一致。
- **随机跳到邻居身上**：同一地面上近距离的宠物偶尔（约 16% 的随机动作机会）会跳上另一只的肩膀，落上去时轻轻压扁一下。
- **加速度倾斜**：叠在底座上的宠物会随底座的加速 / 减速左右倾斜（使用 `balance` 姿势），底座停下后慢慢回正。
- **活动锚点**：在右键菜单 / 托盘菜单勾选 `锚点限制活动范围` 后，屏幕上出现一个可拖动的栖息地道具（默认 `自动`：23:00–05:00 是台灯，其余时间是仙人掌；右键菜单 `锚点造型` 还可以选择仙人掌 / 小台灯 / 沙漏，选择保存在 `settings.json` 的 `anchor_prop`），宠物只能在该锚点左右各 360px 的范围内活动，拖拽宠物时也会被夹在范围内；`重置锚点位置` 把它放回当前屏幕中央。开关与位置保存在 `settings.json`（`anchor_enabled`、`anchor_x`，默认开启）。
- **AI**：空闲、散步（30% 概率朝另一只走；大多数相遇只是擦肩而过，只有偶尔的迎面相撞才会真正碰撞）、跳跃、表情；约 12 秒后会睡着；被拖动、碰撞或撞飞会打断当前动作。
- **全屏自动隐藏**：检测到前台窗口是无边框全屏应用（游戏、视频播放器等）时，宠物与覆盖层自动隐藏且完全透明，退出全屏后立即恢复；可在右键菜单 / 托盘菜单中勾选 `全屏时隐藏（游戏/视频）` 开启或关闭，设置保存在 `settings.json`（`hide_fullscreen`，默认开启）。
- **来点碰撞！**：触发时所有宠物解除叠放、高高跃起并朝屏幕中央相互对撞，伴随火花/惊叹特效，而不是仅仅聚拢在一起。
- **右键专属互动菜单**：右键点击某只宠物会弹出它自己的菜单——`喂甜甜圈`、`喝咖啡`、`抛起来`，以及 `伙伴互动` 子菜单：`随机互动`（按当前状态随机挑一个可行的团队动作）、`叠叠乐`（所有宠物从下到上叠成一座塔）、`落地集合`（解除叠放并在锚点/屏幕中央排成一排）、`伙伴小剧场`（随机演一段插件风格的双人/多人互动：对视点头、一起看书、互相打招呼、小猫蹭蹭）、`彩虹彩蛋`（触发彩虹猫，需有小猫在场）、`一起打盹`（所有宠物睡觉）、`醒醒啦`（唤醒睡觉的宠物）、`重置默认布局`。不可用的选项会置灰；迷你螃蟹不能使用主宠物专属喂食姿势，改为叼着咖啡杯/甜甜圈吃 2.2 秒（带道具）。宠物空闲时也会自动上演小剧场（约会动作、螃蟹排队挥手、追着小猫跑、爬到主宠头顶“骑大马”），每隔 8–14 秒随机触发一次。右键空白处或托盘仍打开全局菜单，其中也有 `伙伴互动`。
- **菜单**：右键宠物（空白处）或托盘图标：`宠物选择`（勾选启用的宠物，保存在 `settings.json`，默认 7 只全开）、`伙伴互动`（玩法见上）、`全部唤醒`、`全屏时隐藏（游戏/视频）`（默认开启，可勾选）、`锚点限制活动范围`（默认开启，可勾选）、`锚点造型`（仙人掌 / 小台灯 / 沙漏 / 自动）、`重置锚点位置`、`来点碰撞！`、`退出`。
- 单实例运行；空闲 CPU 约 1%；无网络请求，无数据收集；运行时数据只写入 `%LOCALAPPDATA%\PixelDesktopPet\`（`settings.json`、`error.log`）。
- 仅支持 Windows（使用 Win32 扩展样式实现点击穿透与光标轮询）。

### 运行

**方式一：运行单文件 exe（无需安装 Python）**

从本仓库的 [Releases](https://github.com/Gauss175/pixel-desktop-pet/releases) 页面下载 `PixelPet.exe` 并双击运行（或使用 `build\build.bat` 自行构建，见下文“构建 exe”）。它是自包含的（Qt 与精灵图已打包），启动时会解包到 `%TEMP%`；同时只会运行一个实例。若从网络下载后被 SmartScreen 提示"Windows 已保护你的电脑"，右键 exe → 属性 → 勾选**解除锁定** → 确定，或在 PowerShell 执行 `Unblock-File PixelPet.exe`。

**方式二：从源码运行**（需要 Python 3.10+ 与 PySide6）

```bash
pip install PySide6
python pet.py          # 或双击 run.bat（使用 pythonw，无控制台窗口）
```

`run.bat` 使用 `pythonw.exe`，不留下控制台窗口。程序没有主窗口：宠物画在透明点击穿透覆盖层上。退出请**右键任意宠物 → 退出**，或托盘图标 → 退出。

### 操作

- **单击宠物**（按下并原地松开）：不再只有单一的开心反应——第一次点击会按种类给出不同互动（小猫 45% 理毛、小龙 55% 喷火、小鲸 55% 喷水柱，其余为开心蹦跳 + 星星）；4.5 秒内连续点击会依次触发 jiggle（摆动 + 音符）→ tilt（歪头 + 问号）→ wow（惊讶 + 跳起 + 惊叹号）→ sulk（生闷气 + 青筋）并重置计数，类似插件里的连点互动。迷你螃蟹点击会随机冒出爱心/音符/星星并开心跳一下。每次互动起跳前有约 0.2 秒的预备下蹲，落地带压扁回弹，单只宠物时真的会跳起来。不会拎起，也不会撞到旁边宠物。并排站立的宠物会选中指针真正落在其身体上的那只。
- **按住左键拖动宠物**（移动超过几像素才算拖拽）：拎起（悬挂姿势），会随你的移动摆动；松手可抛出，落地有压扁与弹跳。用力/突然甩动撞到另一只宠物会把它**撞飞**（力度随拖动速度和加速度增大），并让它**眩晕**（扁平、星星绕圈）一两秒，它头上的宠物也会被甩下。拖走叠在别的宠物上的那只时会干净地分离。从高处（约 450px 以上）落下或向下猛拖（约 950px/s 以上）砸到下面的宠物会把它**砸扁**。
- **拖动锚点**：勾选 `锚点限制活动范围` 后，按住屏幕上的锚点道具（仙人掌/小台灯/沙漏）左右拖动即可移动锚点（宠物活动范围随之移动），松手位置会保存。
- **右键宠物**：打开这只宠物的专属菜单（`喂甜甜圈` / `喝咖啡` / `抛起来` / `伙伴互动` 子菜单），菜单其余部分如上；右键空白处与托盘图标打开全局菜单（也含 `伙伴互动`），即使一只宠物都没启用也可以切换。
- 空白桌面区域保持点击穿透。

### 物理 / 行为

所有宠物运行在 `pet.py` 的小型 2D 物理世界（`step()`）中：

- 重力 + 每个显示器工作区底部的地面；碰到屏幕边缘反弹；
- 宠物间碰撞：AABB 重叠按质量加权交换冲量，带反冲小跳、反应姿势（`pet` / `happy`）以及接触点的火花/惊叹/爱心/音符特效；
- 叠放：落到另一只头上即停留并随底座移动；可拖走、被侧面碰撞撞落，或底座走开；堆叠深度任意；点击重叠区域总是选中堆叠最上面的那只；每只宠物的 **squash** 是阻尼弹簧——撞击与上方重量会把它明显压扁，然后弹回；
- 投掷：松手保留拖动速度（有上限），之后由重力与碰撞接管；
- 随机表演与睡眠、随机跳上邻居（见上）；
- 叠放不会一直冻结：乘客 4–8 秒后自己跳下来，底座照常散步、表演、被撞。

精灵帧来自原始 Pixel Companion rig：`build/rig-extract.js` 抽取自已安装的 `dsh-pixel-companion` 包（未修改的 rig 模块），`build/gen_assets.js` 用无依赖的 PNG 编码器把每个姿势渲染到 `assets/*.png`。使用的姿势包括：idle、walk、happy、pet、sleep、dangle、spinHop、squash、flat，以及随机表演姿势 wave、yawn、stretch、cheerSticks、rickroll、angry、sulk、jiggle、salute、groom、nightSip、feedCoffee、feedDonut、peek、worry、tilt、wow、balance、carry、eat、eatFish、catStretch，以及与插件一致的新增姿势 dragonFlame、whaleSpout、chaseDot、yawnStretch、polish、letter、plant、butterfly、write、onFire、siren、slashPlan、slashGoal、slashBoost、slashTeam、slashBrowser、slashCompact、slashSchedule、slashGrill、slashLearnBook、slashLearnBulb。

### 文件结构

| 路径 | 说明 |
| --- | --- |
| `pet.py` | 全部应用逻辑：资源加载、物理世界、AI、Qt 透明覆盖层与托盘 |
| `assets/` | 生成的精灵 PNG 与 `meta.json` |
| `run.bat` | 双击启动（pythonw，无控制台） |
| `build/build.bat` | 用 PyInstaller 重新打包 `dist/PixelPet.exe` |
| `build/gen_assets.js` | 从 rig 重新生成 `assets/`（Node，无依赖） |
| `build/rig-extract.js` | 从 `dsh-pixel-companion/client.js` 抽取的 rig 模块（上游代码，GPL-3.0） |
| `build/make_icon.py` | 从 Clawd 精灵生成 `build/icon.ico` |
| `build/make_preview.py` | 生成 README 预览图 `docs/preview.png` |
| `build/version_info.txt` / `PixelPet.spec` | exe 版本资源与 PyInstaller 配置 |
| `build/test_*.py` | 离线（`QT_QPA_PLATFORM=offscreen`）自测：点击选择、下落、跳跃/叠放、跳上邻居 |

### 构建 exe

需要 `pip install PySide6 pyinstaller`（应用版本 1.8.0）：

```bat
build\build.bat
```

生成 `dist\PixelPet.exe`（onefile、windowed，内嵌 `assets/`、`build/icon.ico` 与 `build/version_info.txt`）。也可直接 `python -m PyInstaller PixelPet.spec`。

重新生成精灵（仅当修改 rig 或想改素材时需要 Node.js）：

```bash
node build/gen_assets.js
```

### 常见问题

- **SmartScreen 提示**：exe 未签名，从网络下载的副本带 Mark-of-the-Web，按上面的“运行”一节解除锁定即可。
- **杀毒软件误报**：PyInstaller onefile 构建偶尔会被启发式标记；可改为运行 `python pet.py` 或用 `build\build.bat` 自行重新构建。
- **高 DPI**：覆盖层支持 DPR，精灵按 1 CSS px 对应 1 像素绘制。
- **"Could not create temporary directory!"**：onefile exe 会解包到 `%TEMP%`；若 exe 放在受限/沙盒目录（例如带严格 NTFS ACL 的工作区），解包可能失败。请把 exe 复制到普通用户目录（如桌面），或在启动前把 `TMP`/`TEMP` 指向普通可写目录。
- **程序报错 / 日志**：若桌宠出现异常，完整错误堆栈会追加写入 `%LOCALAPPDATA%\PixelDesktopPet\error.log`；反馈问题时请附上该文件末尾的最新记录。

### 许可证与来源

- 本项目整体以 **GPL-3.0-only** 许可发布，全文见 [`LICENSE`](LICENSE)。
- **二次开发来源**：本项目基于 **CryingCamel/Pixel-Companion**（<https://github.com/CryingCamel/Pixel-Companion>，版本 1.1.0，许可 GPL-3.0-only）二次开发。该插件是 **Obsidian Prism（黑曜棱镜）**（<https://github.com/RMvdesi/obsidian-prism>，Copyright (C) 2026 RMvdesi，GPL-3.0-only）的 DeepSeek Harness 移植版；精灵 rig（`build/rig-extract.js`）与全部宠物美术素材来源于该项目。
- 本仓库是独立的衍生作品，不隶属于上述原作者，也不代表获得其背书；"Obsidian Prism"、"RMvdesi"、"Pixel Companion"、"CryingCamel" 等名称仅用于署名与说明来源。
- 上游的版权声明、[`NOTICE`](NOTICE) 与 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 已原样保留；`NOTICE` 第 5 节与 `THIRD_PARTY_NOTICES.md` 第 4 节记录了本衍生作品的修改内容与日期（2026-12-22）。
- 本项目同时保留了上游吸收的 MIT 许可组件的版权与许可文本（0DNANCY、AG Pulse contributors、月上寒/LLYSH-HANNARI、Antigravity Chinese Localization Contributors、chimney/@wp3171216237 等），详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。
- 运行时依赖：Qt for Python (PySide6, LGPL-3.0，与 GPL-3.0 兼容)、PyInstaller (GPL-2.0-or-later 带 bootloader 例外，仅用于构建)；详见 `THIRD_PARTY_NOTICES.md` 第 4 节。
- 原始插件 README 中说明上游作者未在应用内展示版权文字，但本衍生作品仍按 GPL-3.0 与 NOTICE 要求保留上述署名文件。若你进一步修改或分发，请继续遵守 GPL-3.0：整体开源、提供完整对应源码、保留全部声明并在修改文件中注明修改日期，不得暗示原作者背书。

---

<a id="english"></a>

## English

### About

**Pixel Desktop Pet** is a standalone Windows desktop version of the DSH plugin **Pixel Companion**: it turns the Clawd, cat, dragon and whale mascots plus the three mini crabs (cowboy, shades, wizard) into free-roaming, always-on-top transparent pixel pets that walk along the bottom of your desktop, collide with each other, stack up, get picked up and thrown, and put on random little shows.

> This project is a derivative of **CryingCamel/Pixel-Companion**, which is itself a port of **RMvdesi/obsidian-prism**. See [License & Provenance](#license--provenance) for full attribution and license terms.

### Features

- 7 pets: main pets `clawd`, `cat`, `dragon`, `whale`, and mini pets `cowboy`, `shades`, `wizard`.
- Transparent, click-through always-on-top overlay (removes the 1px Windows 11 DWM border); only the pets themselves receive the mouse.
- Small 2D physics world: gravity, ground at the bottom of each monitor's work area, screen-edge bounce; pet-vs-pet collisions with mass-weighted impulses, a small recoil hop, reaction poses and contact-point effects.
- **Stacking**: a pet landing on another pet's head perches there and rides along as the base moves; stacks can be any depth; the weight above visibly squashes the pets below with a damped spring; riders hop off by themselves after 4–8 seconds; a pet sandwiched in the middle leaves any interaction pose when its timer runs out.
- **Drag / throw**: pick a pet up with the left mouse button (dangle pose), throw it on release (velocity is kept); slamming into another pet with a fast/sudden drag knocks it away (power scales with drag speed and acceleration) and leaves it dizzy (flattened, circling stars) for a second or two while its riders are thrown off; a pet dropped from about 450 px or more, or dragged downward at about 950 px/s or faster, **crushes** the pet underneath flat (with impact effects and a brief freeze) and shakes riders loose.
- **Random shows**: idle pets pick a random performance from their kind's pool, matching the chat pets — Clawd polishes/eats/stretches; the cat grooms, eats fish, chases dots (`chaseDot`), does the kitty stretch and a yawning stretch (`yawnStretch`); the dragon breathes fire (`dragonFlame`); the whale spouts water (`whaleSpout`); all pets share wave, salute, midnight sip, `write`, the slash poses (plan/goal/boost/team/browser/compact/schedule/grill/learnBook/learnBulb) and the egg poses (`onFire`, `cheerSticks`, `rickroll`, `siren`), with floating fx (note, heart, spark, vein, …). Late at night (23:00–05:00) yawn/stretch poses are more likely.
- **Rainbow cat**: while picking a random show, the cat has a chance (about 16%) to trigger the rainbow event — its coat and shadow turn into a flowing rainbow gradient (eyes and other pixels stay untouched), white stars sparkle on its ears, and it plays the spin-hop pose for about 1.7 s while its normal behaviour continues (it prefers to keep walking, so it never freezes in place), mirroring the plugin's random moment (a random event, so it does not happen every time).
- **Blinking**: main pets and the mini crabs blink now and then while idle or walking (eyes half-closed → closed, two ticks of ~50 ms, occasionally a double blink), matching the chat pets in the plugin.
- **Leap onto a friend**: when another pet stands close on the same floor, a pet occasionally (about 16% of random-action chances) leaps onto its shoulders and lands there with a soft squash.
- **Acceleration lean**: riders on a base lean with the base's acceleration / deceleration (using the `balance` pose) and settle back once the base stops.
- **Activity anchor**: tick `锚点限制活动范围` in the right-click / tray menu to show a draggable habitat prop (default `自动`: a lamp from 23:00 to 05:00, otherwise a cactus; the `锚点造型` submenu also lets you pick cactus / lamp / hourglass, saved as `anchor_prop` in `settings.json`); pets roam only within ±360 px of the anchor and dragged pets are clamped inside the range; `重置锚点位置` puts it back at the centre of the current screen. The switch and position are stored in `settings.json` (`anchor_enabled`, `anchor_x`; enabled by default).
- **AI**: idles, walks (65% of the time toward another pet so collisions actually happen), hops, emotes; can fall asleep after about 12 s awake; dragging, collisions or a knock interrupt the current action.
- **Fullscreen auto-hide**: when a borderless fullscreen app (a game, a video player, ...) is in the foreground, the pets and the overlay hide themselves completely (fully transparent) and come back as soon as the fullscreen app loses focus; turn this off/on with `全屏时隐藏（游戏/视频）` in the right-click or tray menu (stored as `hide_fullscreen` in `settings.json`, enabled by default).
- **来点碰撞！**: releases every stack, launches all pets high and toward the center of their screen so they actually collide in mid-air, with spark/bang effects — not just crowding together.
- **Per-pet right-click menu**: right-click a pet to open its own menu — `喂甜甜圈` (feed donut), `喝咖啡` (coffee), `抛起来` (toss high in a spinning arc), plus the `伙伴互动` (buddy interactions) submenu: `随机互动` (random applicable team action), `叠叠乐` (stack every pet into one tower), `落地集合` (unstack and line everyone up on the floor at the anchor / screen centre), `伙伴小剧场` (plays one of the plugin-style partner routines: lookNod, readAlong, chatGreet, or the cat rubbing against a buddy), `彩虹彩蛋` (rainbow cat, needs a cat), `一起打盹` (everyone dozes off), `醒醒啦` (wake the sleepers), `重置默认布局`. Unavailable entries are greyed out; mini crabs nibble a visible coffee cup / donut prop for 2.2 s instead of using the main-only feeding poses. On their own the pets also perform mini routines every 8–14 s: partner duets (lookNod, readAlong, chatGreet, catRub), crabs waving in a staggered row, a crab chasing the cat, or a crab hopping onto a main pet's head for a ride. Right-clicking empty desktop or the tray icon still opens the global menu, which also includes `伙伴互动`.
- **Menu**: right-click a pet (or empty desktop) or the tray icon for `宠物选择` (pet selection checkboxes, remembered in `settings.json`; all seven enabled by default), `伙伴互动` (see above), `全部唤醒` (wake everyone up), `全屏时隐藏（游戏/视频）` (fullscreen auto-hide toggle, enabled by default), `锚点限制活动范围` (activity anchor toggle, enabled by default), `锚点造型` (anchor prop: cactus / lamp / hourglass / auto), `重置锚点位置` (reset anchor), `来点碰撞！` (send pets leaping and bumping into each other), `退出` (quit).
- Single instance; idle CPU around 1%; no network requests, no data collection; runtime data is written only to `%LOCALAPPDATA%\PixelDesktopPet\` (`settings.json`, `error.log`).
- Windows only (uses Win32 extended styles for click-through and cursor polling).

### Run

**Option 1: single-file exe (no Python needed)**

Download `PixelPet.exe` from this repository's [Releases](https://github.com/Gauss175/pixel-desktop-pet/releases) page and double-click it (or build it yourself with `build\build.bat`, see "Build the exe"). It is self-contained (Qt + sprites embedded) and unpacks to `%TEMP%` on start; only one instance runs at a time. If SmartScreen shows "Windows protected your PC" on a downloaded copy, right-click the exe → Properties → tick **Unblock** → OK, or run `Unblock-File PixelPet.exe` in PowerShell.

**Option 2: run from source** (Python 3.10+ with PySide6)

```bash
pip install PySide6
python pet.py          # or double-click run.bat (pythonw, no console window)
```

`run.bat` uses `pythonw.exe`, so no console window is left behind. There is no main window: the pets are drawn on a transparent, click-through overlay. To quit, **right-click any pet → 退出**, or use the tray icon → 退出.

### Controls

- **Click a pet** (press and release without moving): no longer a single happy reaction — the first tap varies by species (cat 45% groom, dragon 55% dragonFlame, whale 55% whaleSpout, otherwise a happy hop with sparks); repeated taps within 4.5 s cycle through jiggle (wiggle + note) → tilt (tilted head + question mark) → wow (surprised hop + bang) → sulk (fuming + vein) and then reset the counter, like the plugin's multi-tap interaction. Tapping a mini crab pops a random heart/note/spark and a happy hop. Each interaction has about a 0.2 s anticipation crouch before jumping and lands with a squash bounce, so a lone pet really hops. Nothing is picked up and no neighbour gets bumped. When pets stand side by side, the click picks the pet the pointer is actually on (closer to its body).
- **Drag a pet** with the left mouse button (starts after the pointer moves a few pixels): picks it up (dangle pose); it swings with your movement and can be thrown, landing with a squash and a bounce. Hitting another pet with a deliberate fast/sudden drag **knocks it away** (power scales with drag speed and acceleration; a fresh grab or a tiny nudge does not count — the pet must have been dragged a real distance and be moving toward the target) and leaves it **dizzy** (flattened, stars circling) for a second or two while anyone on its head gets thrown off. Dragging a pet that is perched on another detaches it cleanly.
- **Drag the anchor**: with `锚点限制活动范围` ticked, drag the anchor prop (cactus / lamp / hourglass) left and right to move the anchor (the pets' roaming range moves with it); the position is saved on release. A pet dropped from about 450 px or more, or dragged downward at about 950 px/s or faster, **crushes** the pets underneath it flat (with impact effects and a brief freeze), and stacked pets stay planted on their base as it walks or hops.
- **Right-click a pet**: opens that pet's own menu (`喂甜甜圈` / `喝咖啡` / `抛起来` / `伙伴互动` submenu); right-clicking empty desktop and the tray icon open the global menu (which also has `伙伴互动`), so pets can be toggled even when none are enabled.
- Empty desktop areas stay click-through; only the pets themselves catch the mouse.

### Physics / behaviour

All pets run on a small 2D physics world (`step()` in `pet.py`):

- gravity + ground at the bottom of each monitor's work area, screen-edge bounce;
- **pet-vs-pet collision**: AABB overlap resolution with impulse exchange weighted by mass (whales are heavy, minis are light), a small recoil hop, and a reaction pose (`pet` / `happy`) plus spark/bang/heart/note effects at the contact point;
- **stacking**: a pet landing on another's head perches on it and rides along as the base walks; drag it off, knock it off with a side collision, or let the base walk out from under it. Stacks can be any depth; the top pet in a stack is always the one picked when you click the overlap; **squash** is a damped spring per pet — impact + the mass resting on top compress it visibly and it springs back;
- **throwing**: drag velocity is kept on release, clamped, then gravity and collisions do the rest;
- **AI**: each pet idles, walks (30% of the time toward another pet; most meetings are a gentle pass-by and only an occasional head-on contact becomes a real bump), hops, emotes, and occasionally dozes off; after ~12 s awake they can fall asleep;
- **random show actions**: every few seconds an idle pet picks a random performance with the same mix as the chat pets; the action lasts its natural duration and then returns to idle; dragging, a collision or a knock interrupts it. Floating fx keep popping above the pet while the show runs;
- **leap onto a friend**: a pet sometimes randomly leaps onto a nearby pet's shoulders and lands there with a soft squash;
- **stacks never stay frozen**: a rider stays perched for 4–8 seconds, then hops off sideways on its own; the base keeps walking, acting and reacting to bumps while carrying the stack.

Sprite frames come from the original Pixel Companion rig (`build/rig-extract.js` is extracted from the installed `dsh-pixel-companion` package; `build/gen_assets.js` renders every pose to `assets/*.png` with a tiny dependency-free PNG encoder). Poses used: idle, walk, happy, pet, sleep, dangle, spinHop, squash, flat, plus the random-show poses wave, yawn, stretch, cheerSticks, rickroll, angry, sulk, jiggle, salute, groom, nightSip, feedCoffee, feedDonut, peek, worry, tilt, wow, balance, carry, eat, eatFish, catStretch, and the plugin-matching poses dragonFlame, whaleSpout, chaseDot, yawnStretch, polish, letter, plant, butterfly, write, onFire, siren, slashPlan, slashGoal, slashBoost, slashTeam, slashBrowser, slashCompact, slashSchedule, slashGrill, slashLearnBook, slashLearnBulb.

### Files

| Path | Purpose |
| --- | --- |
| `pet.py` | the whole app: asset loading, physics/world, AI, Qt transparent overlay window, tray |
| `assets/` | generated sprite PNGs + `meta.json` |
| `run.bat` | double-click launcher (pythonw, no console) |
| `build/build.bat` | rebuilds `dist/PixelPet.exe` with PyInstaller |
| `build/gen_assets.js` | regenerates `assets/` from the rig (Node, no deps) |
| `build/rig-extract.js` | rig module extracted from `dsh-pixel-companion/client.js` (upstream code, GPL-3.0) |
| `build/make_icon.py` | builds `build/icon.ico` from the Clawd sprite |
| `build/make_preview.py` | renders the README preview `docs/preview.png` |
| `build/version_info.txt` / `PixelPet.spec` | exe version resource and PyInstaller config |
| `build/test_*.py` | offscreen (`QT_QPA_PLATFORM=offscreen`) tests: click selection, drop, leap/stack, leap onto neighbour |

### Build the exe

Requires `pip install PySide6 pyinstaller` (app version 1.8.0):

```bat
build\build.bat
```

This produces `dist\PixelPet.exe` (onefile, windowed, embedding `assets/`, `build/icon.ico` and `build/version_info.txt`). Alternatively `python -m PyInstaller PixelPet.spec`.

To regenerate the sprites (only needed if you change the rig or want different assets, Node.js required):

```bash
node build/gen_assets.js
```

### Notes / limits

- Windows only (uses Win32 `WS_EX_TRANSPARENT` for click-through + cursor polling to re-enable input over pets).
- Windows 11 draws a 1px DWM border around every top-level window; the app removes it (`DWMWA_BORDER_COLOR = DWMWA_COLOR_NONE`, no DWM non-client rendering, no rounded corners) so no gray frame appears at the screen edge.

### Troubleshooting

- **SmartScreen warning**: the exe is not code-signed, so Windows blocks copies downloaded from the internet (Mark-of-the-Web). Unblock the file as described in "Run".
- **Antivirus flagged the exe**: PyInstaller one-file builds are sometimes heuristically flagged. Run `python pet.py` from source or rebuild with `build\build.bat`.
- **High-DPI**: the overlay is DPR-aware, sprites are drawn at 1 CSS px per pixel.
- **"Could not create temporary directory!"**: the one-file exe unpacks itself into `%TEMP%` (`_MEI*`). If it is launched inside a restricted/sandboxed folder (for example a workspace governed by restrictive NTFS ACLs), the unpack can fail. Copy the exe to a normal user folder (e.g. Desktop) or set `TMP`/`TEMP` to a normal writable directory before launching.
- **Errors / logs**: if the pet raises an exception, the full traceback is appended to `%LOCALAPPDATA%\PixelDesktopPet\error.log`; please attach the latest entry when reporting a problem.

<a id="license--provenance"></a>

### License & Provenance

- The project as a whole is released under **GPL-3.0-only**; see [`LICENSE`](LICENSE) for the full text.
- **Derived from**: **CryingCamel/Pixel-Companion** (<https://github.com/CryingCamel/Pixel-Companion>, version 1.1.0, GPL-3.0-only). Pixel Companion is a DeepSeek Harness port of **Obsidian Prism** (<https://github.com/RMvdesi/obsidian-prism>, Copyright (C) 2026 RMvdesi, GPL-3.0-only); the sprite rig (`build/rig-extract.js`) and all pet artwork come from that lineage.
- This repository is an independent derivative and is not affiliated with or endorsed by the original authors; the names "Obsidian Prism", "RMvdesi", "Pixel Companion" and "CryingCamel" are used solely for attribution and to describe provenance.
- Upstream copyright notices, [`NOTICE`](NOTICE) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) are retained verbatim; Section 5 of `NOTICE` and Section 4 of `THIRD_PARTY_NOTICES.md` record this derivative's changes and modification date (2026-12-22).
- The MIT-licensed components absorbed upstream are credited with their full copyright and permission texts in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) (0DNANCY; AG Pulse contributors; 月上寒 / LLYSH-HANNARI; Antigravity Chinese Localization Contributors; chimney / @wp3171216237; etc.).
- Runtime dependencies: Qt for Python (PySide6, LGPL-3.0, GPL-3.0 compatible) and PyInstaller (GPL-2.0-or-later with bootloader exception, build tool only); see Section 4 of `THIRD_PARTY_NOTICES.md`.
- If you modify or redistribute this work, keep complying with GPL-3.0: release the whole work under GPL-3.0, make the complete corresponding source publicly available, retain all notices, mark modified files with the change date, and do not imply endorsement by the original authors.
