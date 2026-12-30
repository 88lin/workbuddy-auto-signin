<div align="center">

<img src="assets/cover.jpg" alt="workbuddy-auto-signin —— WorkBuddy / Qoder CN 自动领取脚本" width="100%">

# 🤖 workbuddy-auto-signin

**每天自动领取 WorkBuddy 签到积分 + Qoder 每日 100 Credits 的小脚本**

[项目官网 · 安装指南](https://88lin.github.io/workbuddy-auto-signin/)

[![版本](https://img.shields.io/github/v/release/88lin/workbuddy-auto-signin?style=flat&logo=github&logoColor=white&label=%E7%89%88%E6%9C%AC&color=1F6FEB)](https://github.com/88lin/workbuddy-auto-signin/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-8B5CF6?style=flat&logo=opensourceinitiative&logoColor=white)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Win%20%7C%20macOS%20%7C%20Linux-F43F5E?style=flat&logo=windows&logoColor=white)]()
[![Stars](https://img.shields.io/github/stars/88lin/workbuddy-auto-signin?style=flat&logo=github&logoColor=white&color=F59E0B)](https://github.com/88lin/workbuddy-auto-signin/stargazers)
[![Author](https://img.shields.io/badge/Author-88lin-10B981?style=flat&logo=github&logoColor=white)](https://github.com/88lin)

</div>

> 两个自包含的 Python 脚本，每天分别帮你领取 **WorkBuddy**（腾讯 AI 编程助手）的签到积分和符合活动资格的 **Qoder** 账号的 100 通用 Credits。两者都只读取你自己机器上的登录态，零内置密钥，可安全分享。
>
> Qoder 每日领取可独立安装。Windows 支持 Qoder CN 与国际版，macOS 支持 Qoder CN。两版活动均面向试用期和个人付费订阅用户，Qoder CN 也支持有效会员卡用户。[活动规则与安装方法](#qoder-cn)
>
> 👤 作者：[88lin](https://dev.88lin.eu.org/) · 📦 仓库：[github.com/88lin/workbuddy-auto-signin](https://github.com/88lin/workbuddy-auto-signin)

> [!TIP]
> **⭐ 顺手点个 Star 再往下看**——签到接口是从桌面端逆向来的，腾讯改一版它就可能失效，修复都会第一时间推到这里。Star 一下，等哪天连签莫名其妙断了，你能一秒翻回这个仓库。

## 💖 赞助商

> 想出现在这里？联系 [bytevian@qq.com](mailto:bytevian@qq.com)

<table>
<tr>
<td width="180" align="center" valign="middle">
  <a href="https://www.sheapi.top/sign-up?aff=MvcR"><img src="https://raw.githubusercontent.com/88lin/picx-images-hosting/master/ScreenShot_2026-08-06_174058_726.webp" alt="SheApi" width="150"></a>
</td>
<td valign="middle"><b><a href="https://www.sheapi.top/sign-up?aff=MvcR">SheApi</a></b>&nbsp;是一家可靠高效的 API 中转服务提供商，主要提供 claude-opus-5.5、GPT-6.2 Astra、gpt-6.2-sol、deepseek-v4.1-flash、gpt-image-2.6 等主流模型的高稳定中转能力，Codex 倍率补贴低至 0.06，gpt-image-2.6生图每张0.04。受邀注册送$1 体验金，每日签到还可领取专属免费额度。</td>
</tr>
<tr>
<td width="180" align="center" valign="middle">
  <a href="https://agentrouter.org/register?aff=G5Sl"><img src="https://raw.githubusercontent.com/88lin/picx-images-hosting/master/90C5FAD072EA247822CB88BB32512A41.webp" alt="Agent Router" width="150"></a>
</td>
<td valign="middle"><b><a href="https://agentrouter.org/register?aff=G5Sl">Agent Router</a></b>&nbsp;是免费公益大模型API平台，支持gemini-4-carbon、gemini-4-neon、GPT-6.2 Sol、deepseek-v4.1-flash等主流模型，国内直连。注册送＄175（每日签到得＄25，被邀得＄50），支持GitHub/LinuxDo登录。</td>
</tr>
<tr>
<td width="180" align="center" valign="middle">
  <a href="https://www.workbuddy.cn/events/invite?inviteCode=zfq2zjs0sxqt"><img src="https://raw.githubusercontent.com/88lin/picx-images-hosting/master/workbuddy-logo.png" alt="WorkBuddy" width="150"></a>
</td>
<td valign="middle"><b><a href="https://www.workbuddy.cn/events/invite?inviteCode=zfq2zjs0sxqt">WorkBuddy</a></b>&nbsp;是腾讯出品的全能 AI 工作台，是中国最受欢迎的效率 AI 智能体服务，说出要求、开始执行任务、交付完整成果。其中Hy4 flash模型限时免费使用，注册即可获取2000积分，每月再赠送500积分，可用MiniMax-M4、Kimi-K3.1Pro、GLM-5.4、Deepseek-V4.1-Flash等模型。</td>
</tr>
<tr>
<td width="180" align="center" valign="middle">
  <a href="https://anyrouter.top/register?aff=woX5"><img src="https://raw.githubusercontent.com/88lin/picx-images-hosting/master/%E5%BE%AE%E4%BF%A1%E5%9B%BE%E7%89%87_20260907170036_114_2.webp" alt="Any Router" width="150"></a>
</td>
<td valign="middle"><b><a href="https://anyrouter.top/register?aff=woX5">Any Router</a></b>&nbsp;是免费公益大模型API平台，可用gemini-4-carbon、gemini-4-neon、gpt-6.1-sol等顶级模型。被邀得＄50，每日签到随机额度。</td>
</tr>
</table>

## ✨ 特性

| | 特性 |
|:---:|---|
| ✨ | **无需额外安装依赖** —— Python 标准库 + 本机 WorkBuddy 自带运行时，不用 `pip install` 或另装 Node；明文凭据只用 Python |
| 📦 | **单文件** —— 完全自包含 |
| ♻️ | **幂等安全** —— 先查状态，未签才领；重复运行不会多领 |
| 🐱 | **成长中心** —— 自动领旅行礼物、派 Buddy、领取新任务、领任务奖、多端任务去重、等级任务、礼包补偿、活动页达标领奖、断登自动补登、连登奖励兑换、开盲盒抽奖、能量开 Buddy 盲盒 |
| 🐾 | **成长中心轮询** —— 定时方案自带（Win 一键安装 / macOS 模板）：Buddy 一回来就领礼物并补派，把每日名额用满，不让礼物压到第二天 |
| ⏰ | **双定时模式** —— AI 自动化（跨平台）或系统级静默（Win / macOS，零 token） |
| 👥 | **多账号** —— 绑定多个账号后，一个账号跑完自动切下一个；任一账号失败不影响其余账号 |
| 📣 | **智能汇报** —— 一行 JSON，如 `成功领取 100 积分（连续 7 天，累计 700 积分）` |
| 💪 | **健壮** —— 兼容明文与受支持的加密凭据，区分格式错误、认证拒绝、权限限制及非签到季 |
| 🌍 | **跨平台** —— 自动探测 Windows / macOS / Linux 凭据文件 |
| 🔐 | **无密钥** —— 仓库不含任何密钥，只读取运行者本机登录凭据 |

---

## 📋 前置条件

- ✅ 已安装并**登录过 WorkBuddy 桌面端**（登录后自动写出凭据文件，脚本靠它鉴权；Windows 上的 **WorkBuddy AI 版**也会自动识别，见[工作原理](#workbuddy-ai)）；**Windows / Linux** 没装桌面端时，登录过 [CodeBuddy CLI](https://www.codebuddy.cn) 也可以，脚本会自动探测它的凭据
- ✅ 本机有 **Python 3**（任意版本，无需任何第三方包）
- ✅ Windows 用模式 B 定时（含 Qoder CN）需要 **Windows 8 及以上**：`.ps1` 依赖系统自带的 `ScheduledTasks` 模块，Windows 7 没有这个组件、升级 PowerShell 也补不上，`schtasks.exe` 不是同一套。实测环境是 Windows 10 22H2 + Windows PowerShell 5.1；Windows 11 只在 CI 里跑过，未做真机验证
- ⬜ 可选：装了 `git` 就能直接 `clone`；没有的话去仓库页面 **Code → Download ZIP** 解压，效果一样
- 🎁 自动领取 **Qoder** 每日 100 Credits 需要登录对应版本的桌面端，并符合活动资格。[Qoder 安装方法](#qoder-cn)

---

## ⏰ 每日定时自动化

本脚本依赖本机桌面端的登录态，因此定时必须跑在本机。提供**两种定时模式**，按需选择：

### 模式对比

| 对比项 | 模式 A：AI 自动化 | 模式 B：系统级静默 ⭐ |
|:---:|---|---|
| **平台** | 🌐 Win / macOS / Linux | 🪟 Win / 🍎 macOS |
| **原理** | WorkBuddy 自动化触发 → AI 模型跑脚本 → 模型汇报 | 系统定时器（Win 任务计划程序 / macOS launchd）直接跑脚本 → 写日志文件 |
| **Token 消耗** | 每次消耗一次模型调用 | **零** |
| **聊天记录** | 每次一条 | **零** |
| **弹窗** | 无 | 无 |
| **可靠性** | 依赖模型可用性 | 纯系统级，更可靠 |
| **日志** | 在聊天记录里 | 独立日志文件（Win `signin.log` / macOS `/tmp/*.out`） |
| **关机错过** | 错过就错过 | 可设「错过后下次启动时补跑」 |
| **设置难度** | 中（clone + 填绝对路径 + 建自动化） | Win 低（一条命令，全自动）／ macOS 中（改模板里的绝对路径） |

### 模式 A：AI 自动化（跨平台）

适合 macOS / Linux，或不想碰任务计划程序的人。由 WorkBuddy 的自动化定时触发，AI 模型跑一次脚本再汇报——**每次会消耗一次模型调用**。

**第 1 步 · 拿到脚本**

```bash
git clone https://github.com/88lin/workbuddy-auto-signin.git
cd workbuddy-auto-signin
```

记下 `signin.py` 的绝对路径，第 2 步要用，例如：

- macOS / Linux：`/Users/you/workbuddy-auto-signin/signin.py`
- Windows：`C:\Users\you\workbuddy-auto-signin\signin.py`

**第 2 步 · 新建自动化**

- **名称**：每日自动领 WorkBuddy 积分
- **计划**：每天 00:05
- **提示词**（自动化**每次触发时执行**的那一句）：

  ```text
  运行 <python> <signin.py 的绝对路径> auto，
  把命令输出的 JSON 里 report 字段的内容，直接一句话汇报给我。
  如果输出了 update_hint，也把更新和反馈建议告诉我。
  若 JSON 的 needs_attention 为 true 或命令退出码非 0，额外提醒我处理。
  ```

> [!NOTE]
> `<python>` 填你机器上的 Python 3 命令名：macOS / Linux 通常是 `python3`，Windows 通常是 `python`。拿不准就各跑一次 `python3 --version`、`python --version`，哪个有输出用哪个。

> [!TIP]
> **懒人一键**：上面两步都能省——直接把仓库链接丢给 WorkBuddy：
> `帮我把这个仓库跑起来并设置每天 00:05 自动签到：https://github.com/88lin/workbuddy-auto-signin`
> 它会自己 `clone`、建好自动化、把绝对路径和 Python 命令名一并填好。（这条是**一次性**的设置指令，和上面那条「每次触发时执行」的提示词不是一回事。）

**想要成长中心轮询？** 再建一条自动化即可：计划设为「每 4 小时」，提示词照抄上面那句（**仍然用 `auto`**）。它会先查签到状态、未签才补，再跑成长中心——所以这条轮询顺带兜住了「00:05 没跑成」的情况；已签过时只是一个查询请求，不会重复领取。

> [!NOTE]
> 模式 A 每次运行会消耗一次 AI 模型调用并产生一条聊天记录。签到逻辑本身是确定性代码，模型仅负责「跑命令 + 汇报」。

---

### 模式 B：系统级静默（推荐）

用系统自带的定时器直接运行脚本，**完全不经过 AI 模型**。Windows 走任务计划程序 + `pythonw.exe`（无窗口 Python），macOS 走 launchd，两边都是零 Token、无窗口。

**第 1 步 · 拿到脚本**（两个系统通用；本地已有仓库就跳过）

```bash
git clone https://github.com/88lin/workbuddy-auto-signin.git
cd workbuddy-auto-signin
```

拿到脚本后，按自己的系统往下看即可——**Windows 看下面这节，macOS 直接跳到再下面那节**。

#### 🪟 Windows · 任务计划程序

**第 2 步 · 一键设置**（在仓库目录下运行，`pythonw.exe`、`signin.py` 全都自动探测）：

```powershell
powershell -ExecutionPolicy Bypass -File .\install-windows.ps1
```

它会自动建好两个任务：

| 任务 | 频率 | 干什么 |
|---|---|---|
| `WorkBuddyAutoSignin` | 每天 00:05 | 签到 + 成长中心，静默写 `signin.log` |
| `WorkBuddyGrowthPoll` | 每 4 小时 | 补签（未签才签）+ 成长中心全套 |

两个任务都零 Token、无窗口、关机错过后下次开机自动补跑。装完后终端会打印结果和下次运行时间。

默认这两个任务都经过 `notify.py` 包一层，跑完用系统 Toast 通知你（见 [附加脚本](#-附加脚本系统通知与活跃地图点亮)）。加 `-NoNotify` 退回裸命令；加 `-WithLightup` 会另建一个 `WorkBuddyLightUp`（默认每天 6 次）——不开 WorkBuddy 也能续上活跃地图。

脚本仅在两个任务注册成功、且都能读取到任务和运行信息后显示「完成 / 两个定时任务已就位」。任一步失败都会报告出错阶段和任务名，并以退出码 `1` 结束；若已有部分任务注册成功，会列出并保留，解决问题后重跑即可更新同名任务。

> [!TIP]
> **注册时提示「拒绝访问 / 0x80070005」？** 使用登录 WorkBuddy 的**同一 Windows 账号**，以管理员身份打开 PowerShell，进入仓库目录后重跑安装命令。提权只用于安装，定时任务仍以该账号的普通权限运行。若设备策略禁止注册任务，请联系管理员，或使用上面的「模式 A：AI 自动化（跨平台）」；模式 A 无需 Windows 计划任务，但每次会消耗一次模型调用。

> [!NOTE]
> **为什么要两个任务**：签到一天一次就够了，成长中心却不是——Buddy 出去旅行 1~4 小时就带着礼物回来，礼物得手动领。只靠 00:05 那一次，礼物会压到第二天才到账；万一某天没跑成（关机），当天唯一的派出名额还会整个浪费掉。
>
> **轮询也会补签**：00:05 那次万一撞上关机、睡眠，或者刚开机网络还没就绪，当天就再也没有第二次机会、连签直接断。所以每次轮询都会先查一次签到状态，**未签才补**——已签的情况下只是一个查询请求，代价可以忽略，换来的是一天七次机会。接口幂等，不会重复领取。

> [!TIP]
> 探测不到 Python 时脚本会提示你手动填：编辑 `install-windows.ps1`，把顶部的 `$ManualPythonw` 改成 `pythonw.exe` 的完整路径即可（`$ManualSignin` 同理，一般不用动）。任意 Python 3 自带的 `pythonw.exe` 都行，不限于系统 Python。

**卸载**：

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall-windows.ps1
```

与 `install-windows.ps1` 同粒度：只注销 `WorkBuddyAutoSignin` 和 `WorkBuddyGrowthPoll`，不碰 `QoderDailyCredits`。每个任务删完都会回读确认，确实不存在才报「完成」；任一步失败会打印可复制的手动命令并以退出码 `1` 结束。不动脚本文件、不删日志，日志路径在结尾打印出来。

只想撤掉其中一个的话，手敲命令：

```powershell
Unregister-ScheduledTask -TaskName "WorkBuddyAutoSignin" -Confirm:$false
Unregister-ScheduledTask -TaskName "WorkBuddyGrowthPoll" -Confirm:$false
```

只要签到、不想要成长中心轮询的话，只删第二个就行。

**查看日志**：

```powershell
Get-Content signin.log -Tail 5   # 或用记事本打开
```

日志格式（每行一条 JSON）：

```text
[2026-08-30 10:34:04] {"result": "ALREADY", "report": "今日已签过（今日 +100，连续 16 天，累计 1600 积分）", ...}
```

> [!TIP]
> **懒人一键**：直接把仓库链接发给 WorkBuddy，让它帮你装好——
> `帮我 clone 这个仓库并运行 install-windows.ps1 完成自动签到设置：https://github.com/88lin/workbuddy-auto-signin`

> [!NOTE]
> Windows 侧用的是 `silent` / `silent-poll` 参数：结果写入 `signin.log` 而非 stdout，配合 `pythonw.exe`（无控制台窗口）实现完全静默。日志文件路径可用环境变量 `WORKBUDDY_SIGNIN_LOG` 覆盖。
>
> 轮询任务一天要跑好几轮，所以**只有真领到东西或出错时才写日志**；「已签过」「Buddy 还在路上」「今日名额已用完」这类空跑不落盘，免得有价值的记录被淹没。想逐轮查看就设 `WORKBUDDY_GROWTH_LOG_EMPTY=1`。

#### 🍎 macOS · launchd

**第 2 步 · 套用模板**——随仓库提供的 `workbuddy-auto-signin.plist.example`，改掉里面的占位路径就能用：

```bash
which python3                                    # 记下输出，编辑模板时要填
mkdir -p ~/Library/LaunchAgents                  # 首次使用时该目录可能不存在
cp workbuddy-auto-signin.plist.example ~/Library/LaunchAgents/workbuddy-auto-signin.plist
# 编辑该文件：把两处 /PATH/TO/workbuddy-auto-signin 改成脚本目录的绝对路径；
# 若 which python3 的输出不是 /usr/bin/python3，把 ProgramArguments 第一项也一并换掉。然后加载：
launchctl bootout gui/$(id -u)/workbuddy-auto-signin 2>/dev/null
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/workbuddy-auto-signin.plist
```

**查看日志**：正常输出在 `/tmp/workbuddy-auto-signin.out`；跑不起来时先看 `/tmp/workbuddy-auto-signin.err`（Python 报错、权限拒绝都在那儿）。

**卸载**：`launchctl bootout gui/$(id -u)/workbuddy-auto-signin`

> [!TIP]
> **懒人一键**：直接把仓库链接发给 WorkBuddy，让它帮你装好——
> `帮我 clone 这个仓库，并按 workbuddy-auto-signin.plist.example 配好 macOS launchd 定时任务：https://github.com/88lin/workbuddy-auto-signin`

> [!WARNING]
> macOS 上有两个坑，踩中都是「任务静默失败、日志空空如也」：
>
> 1. **别想当然地填 `/usr/bin/python3`**——没装 Xcode Command Line Tools 时它只是个占位壳子，命令行里跑会弹安装框，**launchd 里跑则是直接失败**，错误只进 `.err` 文件。Homebrew 装的通常在 `/opt/homebrew/bin/python3`，一律以 `which python3` 的实际输出为准。
> 2. **脚本不要放在 `~/Documents`、`~/Desktop`、`~/Downloads` 下**——macOS 的隐私保护（TCC）会拦截后台进程读取这些目录，报 `Operation not permitted`。推荐放 `~/Library/Application Support/` 或任意普通目录。

> [!NOTE]
> 模板内置三种触发：每天 00:05、每 4 小时、登录时各跑一次。三者跑的都是完整的 `auto`（签到 + 成长中心），所以「每 4 小时」那轮既做成长中心轮询，也顺带兜住「00:05 没开机」的情况。脚本幂等，重复触发不会重复领取。
>
> 日志由 launchd 重定向而来，`auto` 模式**每轮都会追加一行**（不像 Windows 的 `silent-poll` 会跳过空跑），且 launchd 不做轮转。介意体积就定期清空，或把模板里的 `StandardOutPath` 指到你自己管理的路径。

#### 🔁 成长中心轮询说明（两个系统通用）

> [!IMPORTANT]
> **Buddy 旅行有每日名额限制**（服务端返回 `daily_limit_reached`），实测一天只能派出一次。轮询的作用是「及时把礼物领回来 + 补上当天错过的那次派出」，**不是**让你一天刷好几趟——脚本读到名额已用完会直接收手，不会去撞那堵墙。
>
> **先领礼物和任务奖励，再开 Buddy，最后派出旅行**。开 Buddy 可能覆盖旅行记录，因此仍在旅行、礼物未领成功或状态不明时会跳过开盒；确认空闲后先使用本轮积累的能量，再派出，每天只运行一次也能兼顾两者。派出时，尚未领养 Buddy 的已知业务拒绝只记为跳过，其他 401 / 403 仍会提醒。
>
> 轮询同时兼任**签到兜底**：每轮先查一次签到状态，未签就补上（两个系统都是如此，Windows 的 `silent-poll` 与 macOS 的 `auto` 行为一致）。所以「00:05 没跑成」不再等于「这天断签」。

---

## 🛠️ 手动运行（调试用）

想先手动跑一次、确认脚本可用：

```bash
git clone https://github.com/88lin/workbuddy-auto-signin.git
cd workbuddy-auto-signin
python signin.py auto
```

看到 `今日已签过` 或 `成功领取 N 积分`，就说明跑通了。

> [!NOTE]
> 下文所有命令都以 `python` 为例。macOS / Linux 上若提示 `command not found`，把 `python` 换成 `python3` 即可。

<details>
<summary>📖 全部命令</summary>

```bash
python signin.py auto           # 签到 + 成长中心（礼物 / 任务 / 补登 / 连登兑换 / 抽奖 / Buddy）
python signin.py silent         # 同 auto，但输出写入日志文件而非 stdout（配合定时任务静默运行）
python signin.py growth         # 仅成长中心（不签到）
python signin.py silent-poll    # 轮询：补签（未签才签）+ 成长中心，空跑不写日志（配合模式 B 的轮询任务）
python signin.py silent-growth  # silent-poll 的旧名，行为完全相同（老计划任务仍可用）
python signin.py status         # 仅查签到状态（调试）
python signin.py doctor         # 离线检查凭据格式及运行时能力，不解密、不联网
python signin.py claim          # 仅领取签到（调试，幂等）
python signin.py all            # 查签到状态 + 领取（调试）

# 多账号（详见下面「多账号」一节）
python signin.py bind <账号名>              # 把客户端当前登录的账号绑定为这个名字
python signin.py accounts                   # 查看已绑定账号
python signin.py use <账号名>               # 切换当前账号（单账号命令默认用它）
python signin.py unbind <账号名>            # 解绑并删除该账号的凭据副本
python signin.py auto --account <账号名>    # 只跑指定账号
python signin.py auto --account current     # 只跑客户端当前登录账号，忽略已绑定账号
```

</details>

---

## 🔔 附加脚本：系统通知与活跃地图点亮

两个可选的附加脚本。`install-windows.ps1` **默认接上第一个**（不想要就加 `-NoNotify`），第二个需要显式开关 `-WithLightup`。两者都不改动 `signin.py` 一个字：`notify.py` 只读日志，`lightup.py` 靠 `import signin` 复用底层函数。

### notify.py · 把静默结果变成系统通知

`pythonw` 下 stdout 是黑洞，签到和轮询的结果只写进 `signin.log` —— 也就是说**跑失败了你根本不会知道**。`notify.py` 在子进程启动前记下日志文件的字节偏移，跑完读新增的行、解析 JSON，再用 Windows Toast 弹一条通知，最后原样透传退出码。

```powershell
# 手动试一条（会真的弹通知，签到幂等，重复跑只报「已签过」）
python notify.py 签到 signin.py silent --always
```

| 情况 | 是否弹通知 |
|---|---|
| 真的领到东西（`CLAIMED` / 成长中心有收益 / `LIT`） | 弹 |
| `needs_attention: true` 或子进程退出码非 0 | 弹，标题带「异常」、正文前缀「【需处理】」 |
| 空跑（`ALREADY`、轮询无事可做） | **静默**，一天正常只有 1~3 条 |
| 传了 `--always`（每日签到用） | 无论结果都弹一条，否则「没弹」分不清是没跑还是跑成功了 |

超时按命令分级，与上游预算和计划任务时限对齐：签到类 480 秒（`signin.py` 预算 420 / 任务时限 10 分钟）、轮询类 260 秒（预算 180~240 / 任务时限 5 分钟）。早先一刀切 300 秒会让签到在第 300 秒被掐死、每天误报一条异常。需要整体覆盖就设 `WB_NOTIFY_TIMEOUT`（30~1200 秒，非法值忽略）。

不想要通知：重跑安装脚本时加 `-NoNotify`，两个任务会退回裸 `signin.py`。

### lightup.py · 可选：点亮当天的活跃地图

活跃分本来靠你用客户端**真实产生**（正常用一天 WorkBuddy，热力图自己就涂上了）。`lightup.py` 只在「整天没打开 WorkBuddy」时兜底：先查今日活跃分，已点亮就直接返回、不发任何事件；未点亮才依次尝试上报一条「已完成的桌面对话」事件 → 换域名再报一次 → 仍不足则发一句真实短对话（`max_tokens=64`）。

```bash
python lightup.py status    # 只查今日活跃分，不写任何事件
python lightup.py           # 点亮，输出到 stdout
python lightup.py silent    # 点亮，结果写 signin.log（配合定时任务）
```

默认**不排期**（它要构造客户端埋点，属规则模拟，不该悄悄替你跑）。但如果你不是天天打开 WorkBuddy，就该让它定时兜底——装任务时带上开关：

```powershell
powershell -ExecutionPolicy Bypass -File .\install-windows.ps1 -WithLightup
# 只想跑一次也可以指定时间
powershell -ExecutionPolicy Bypass -File .\install-windows.ps1 -WithLightup -LightupAt "22:30"
```

三个任务最终都是同一个形状：**操作字段指向 `notify.py`，由它在子进程里拉起真正干活的脚本**。

```text
Windows 任务计划程序（taskschd.msc）
│
├─ WorkBuddyAutoSignin   每天 00:05
│    └─ pythonw notify.py 签到 signin.py silent --always
│
├─ WorkBuddyGrowthPoll   01/05/09/13/17/21 点
│    └─ pythonw notify.py 成长轮询 signin.py silent-poll
│
└─ WorkBuddyLightUp      01/05/09/13/17/21 点（+:10 分，见下）
     └─ pythonw notify.py 活跃地图 lightup.py silent
```

`WorkBuddyLightUp` 默认与轮询同频、一天 6 次，但**每个时间点晚 10 分钟**（01:10 / 05:10 / … / 21:10）。原因很实际：`lightup.py` 不参与 `signin.py` 的运行锁，两个任务同时起会并发打接口；更要紧的是两者同时往 `signin.log` 写，`notify.py` 靠「读本轮新增行」取结果，就会把对方的记录当成自己的，通知标题与内容对不上号。错开十分钟互不干扰，也不影响当天点亮的时效。

注意两点：

- 重跑安装脚本**不加** `-WithLightup` 不会删掉它，要撤掉得手敲 `Unregister-ScheduledTask -TaskName "WorkBuddyLightUp" -Confirm:$false`，或直接跑 `uninstall-windows.ps1`（它会顺带清理这个可选任务）。
- 点亮依赖构造客户端埋点、必要时还发一次真实模型调用，**属于对官方规则的自动化模拟**，有账号风险，也会消耗少量积分；开销只发生在「当天还没点亮」的那一轮，之后几轮都是纯查询。`python lightup.py status` 是纯只读的，可以先用它看看当天到底有没有点亮。

---

## 👥 多账号

> [!NOTE]
> WorkBuddy 桌面端同一时刻只保存一个账号的登录状态，切换账号要重新登录。所以「多账号」由脚本自己实现：`bind` 把当时的登录凭据**原样复制**一份存到脚本目录的 `accounts/` 下，之后每次运行按这份快照去请求，不需要在客户端里来回切登录。快照保留源文件格式：加密信封原样保存，旧版明文凭据也会原样复制；运行时解密得到的明文不落盘。

### 绑定账号

每登录一个账号，绑定一次：

```bash
# 1. 在桌面端登录账号 A
python signin.py bind work

# 2. 先完全关闭 WorkBuddy 桌面端（不要点客户端里的「退出登录」），
#    移走或删除本地凭据文件 workbuddy-desktop.info，再重新打开客户端登录账号 B
python signin.py bind home

# 3. 确认结果（uid 只显示前 8 位，方便区分即可）
python signin.py accounts
```

> [!WARNING]
> **切号绑定时不要点击客户端的「退出登录」**——主动退出登录会通知服务端直接吊销当前会话令牌，导致刚绑定的账号 A 快照立刻报 `401 (AUTH_REJECTED)`。先完全关闭客户端再移走/删除本地 `workbuddy-desktop.info`（5.13.1+ 位于 `~/.workbuddy/auth/workbuddy-desktop.info`，旧版位于 `CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info`）后重新登录，可避免触发注销接口。

输出类似：

```
已绑定 2 个账号：work（当前），home
```

`bind` 的规则：

| 场景 | 行为 |
|---|---|
| 更新已有账号名 | 同一 UID 刷新快照，或用尚未绑定的 UID 替换原身份，都需要 `--force` |
| 用已绑定的 UID 覆盖另一个已有账号名，且两者原本的 UID 不同 | **即使加 `--force` 也会拒绝**，账号清单和原快照保持不变。这条规则也适用于 `--from` |
| 给同一 UID 新建别名 | 加 `--force` 可以创建，轮转时同一 UID 只跑一次 |
| 账号名 | 中英文、数字、`.`、`_`、`-`，1–32 字符，不能以符号开头；`current` / `client` 是保留名（`--account` 选择器已占用） |
| 与已有账号只差大小写 | 拒绝，加 `--force` 才能同时保留（Windows 文件名不区分大小写，容易混淆） |
| 凭据不合法（不是 JSON / 没有 accessToken / 没有 uid） | 直接拒绝，不写入半份快照 |
| 想绑定已保存的凭据文件 | `python signin.py bind <名字> --from <凭据文件>` |

每次绑定都会生成独立版本的快照，清单更新成功后才清理旧版本。清单提交失败时，原有绑定和凭据保持不变。执行前会核对快照 UID 与清单中的绑定身份；不匹配时返回 `AUTH_ERROR` / `UID_MISMATCH`，不会使用这份凭据发请求。运行期间重新绑定同名账号，旧请求的结果也不会写进新绑定。

`--account` 和 `--from` 显式传入空值会报参数错误，不会改为运行全部账号或使用客户端凭据。

本地过期预判只适用于绑定快照。未绑定账号、`--account current/client` 以及清单损坏时回退到客户端的路径，继续由服务端判断当前登录凭据是否有效。

### 切换与轮转

绑定之后**不需要改定时任务**：`auto` / `silent` / `growth` / `silent-poll` / `silent-growth` 会自动按顺序跑完全部账号，一个账号结束再切下一个。

- **顺序**：按登录身份最近一次运行时间从早到晚，没跑过的身份优先（其中当前身份排最前）；同 UID 的多份快照合并计算最近运行时间，时间并列时保留清单中的身份顺序。被 `DEFERRED` 的身份这一轮没有更新时间，下一轮优先补跑。
- **互不影响**：某个账号凭据过期、被服务端拒绝、甚至脚本内部异常，都只记在该账号名下，其余账号照常继续。整轮退出码在**任一账号失败**时为非 0，方便计划任务提醒。
- **时间预算**：整轮共用一个预算（签到类命令默认 420 秒、轮询默认 180 秒，可用 `WORKBUDDY_BUDGET_SECONDS` 调大，上限见「配置」），按「剩余时间 ÷ 剩余账号数」分配，已启动的账号至少取得 30 秒。多账号时默认预算会按每个身份 30 秒适度增加，但仍受命令上限限制；总剩余时间不足 30 秒时，其余账号记 `DEFERRED` 留到下一轮，**不算失败**。
- **只跑一个**：`--account <名字>`；`--account current` 表示用客户端当前登录的凭据（忽略账号清单）。
- **积分汇总**：多账号输出顶层的 `credits_gained` 是**本次新领到**的积分合计（签到实发 + 成长中心实发）；`ALREADY` 里的历史积分不计入，避免每天重复累加。

`silent` 每次运行都会写日志；`silent-poll` / `silent-growth` 默认省略空跑日志：所有账号都「已签且成长中心无可领项」时不写日志，有失败、领取或推迟账号时会记录。设置 `WORKBUDDY_GROWTH_LOG_EMPTY=1` 可记录每轮轮询结果。

### 凭据过期与重新绑定

快照过期会返回 `EXPIRED`，服务端拒绝认证会返回 `AUTH_REJECTED`。重新登录客户端不会自动更新已绑定的快照。`python signin.py accounts` 显示的是快照里的过期时间。

多个账号需要恢复时，逐个登录并核对身份，在切换到下一个账号前更新当前账号的快照。例如，`work` 和 `home` 已绑定到不同 UID，客户端登录的是 `work`，此时执行 `bind home --force` 会被拒绝。**如果登录的是从未绑定过的新账号，`--force` 仍能替换原身份**，请先确认登录的是目标账号。

```bash
# 在桌面端登录目标账号并核对身份后执行
python signin.py bind <名字> --force
```

> [!IMPORTANT]
> `accounts/` 里的文件是本机登录凭据副本，**不要提交到 git、不要同步到网盘或分享**。脚本从不打印令牌；`accounts` 命令也只显示 uid 前 8 位。需要换位置时用 `WORKBUDDY_ACCOUNTS_DIR` 指定（例如加密盘）。

解绑时若快照被占用，脚本保留绑定并返回错误，解除占用后可重试 `unbind <名字>`。绑定或解绑已经提交、但旧文件最终清理失败时，输出会明确说明已完成的操作、残留文件路径，并设置 `needs_attention: true`、返回非零退出码；解除文件占用后按输出路径删除残留副本即可。

### 多账号命令一览

| 命令 | 作用 |
|---|---|
| `python signin.py accounts` | 列出已绑定账号、当前账号、凭据文件是否存在、过期时间、最近一次结果 |
| `python signin.py bind <名字> [--from <文件>] [--force]` | 绑定 / 更新账号 |
| `python signin.py use <名字>` | 切换当前账号（单账号命令默认用它；首次轮转时排最前） |
| `python signin.py unbind <名字>` | 解绑，并删除该账号的凭据副本 |
| `python signin.py <命令> --account <名字>` | 只跑指定账号 |
| `python signin.py <命令> --account current` | 只跑客户端当前登录账号 |

---

## ⚙️ 工作原理

<a id="workbuddy-ai"></a>

<details>
<summary>查看凭据兼容、WorkBuddy AI 版与签到流程</summary>

登录后，WorkBuddy 桌面端写出 JSON 会话文件 `workbuddy-desktop.info`。旧版本的 `accessToken` 是明文字符串，新版本可能为 `$wbEncrypted` 字段信封。脚本先校验格式；受支持的 `sym-v1 / suite 1` 信封由本机客户端自带的运行时在隐藏子进程中解密，只通过内存管道返回 access token。脚本不处理 refresh token，登录及续期仍由客户端负责。

| 凭据来源 | 支持情况 |
|---|---|
| Windows / macOS 旧明文、Windows / Linux CodeBuddy CLI 明文 | 保留原路径，无需客户端解密运行时 |
| Windows 新版字段加密 | 支持 `sym-v1 / suite 1`；5.6.2、5.7.3、5.8.3 已进行本机解密与只读认证验证，其他版本按格式与运行时能力检测 |
| macOS 新版字段加密 | 已实现 `.app` 可执行文件发现及同一管道协议；尚待客户端实机验证 |
| Linux · WorkBuddy 桌面端（官方 x64 `.deb`） | 自动查找凭据和可执行文件。加密凭据的解密与认证待实机验证 |
| Windows · WorkBuddy AI 版 | 凭据为 `workbuddy-desktop-ai.info`，后端为 `https://www.workbuddy.ai`；加密凭据用 AI 版自己的 `WorkBuddyAI.exe` 解密。5.9.4 已进行本机解密与只读认证验证 |
| 其他加密格式或不具备原生存储接口的运行时 | 明确返回 `AUTH_ERROR`，不发送无效令牌 |

**CodeBuddy CLI 国际站**：凭据未指定 `auth.endpoint` 且 `auth.domain` 为 `www.codebuddy.ai`（忽略大小写）时，使用 `https://www.codebuddy.ai` 查询和签到。可先用 `python3 signin.py status` 只读验证。

**企业版登录态**：凭据 `account.type` 为 `ultimate`、`exclusive` 或 `enterprise`（忽略大小写）时，请求不发送 `X-Enterprise-Id` / `X-Tenant-Id` 头，按个人身份领取（服务端会以「企业账号不支持该操作」拒绝企业身份签到，见 issue #17）；其他账号的请求头保持不变。

**WorkBuddy AI 版**的凭据结构与国内版相同，区别是文件名带 `-ai` 后缀、不写 `auth.endpoint`，只用 `auth.domain = www.workbuddy.ai` 标明后端。脚本据此把默认服务地址设为 `https://www.workbuddy.ai`，凭据里显式写了 `endpoint` 时仍以它为准。两版客户端各自持有解密密钥，所以运行时也按版本查找（`WorkBuddyAI\WorkBuddyAI.exe`、卸载项 `WorkBuddy AI <版本>`），不会拿另一版客户端去解密。两版都装且都登录时默认读国内版凭据；要跑 AI 版，用 `WORKBUDDY_AUTH_FILE` 指向 `workbuddy-desktop-ai.info`，或用 `bind <名字> --from <路径>` 把它绑定成一个账号。macOS 的 AI 版尚未适配。

客户端升级可能改变私有接口或格式。先运行 `python signin.py doctor` 检查本地能力，再运行只读的 `python signin.py status` 验证服务端认证；`doctor` 成功不表示解密或服务端认证已验证。

在 Linux 上，脚本从 XDG 数据目录（默认 `~/.local/share`）查找 `CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info`，运行时默认使用 `/opt/WorkBuddy/workbuddy`。桌面版和 CodeBuddy CLI 的凭据同时存在时默认用 CLI。`WORKBUDDY_AUTH_FILE` 可用来选择桌面版凭据，`WORKBUDDY_EXE` 可指定自定义安装的可执行文件。

Windows 按 `WORKBUDDY_EXE → 默认安装目录 → 注册表` 的顺序发现客户端。只有默认目录找不到时，才读取当前用户和本机的 32/64 位卸载注册条目，支持自定义安装目录、带空格或逗号的路径。注册表权限不足或条目失效会跳过；未登记的安装仍可用 `WORKBUDDY_EXE` 指定路径。注册表探测只读取信息，不修改注册表，也不执行卸载命令。

自 **WorkBuddy 5.13.1** 起，桌面端凭据迁移至 `~/.workbuddy/auth/workbuddy-desktop.info`（迁移后旧路径 `CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info` 仍会保留但不再生效）。脚本优先探测新路径，旧版或未迁移环境自动回退旧路径。

自 **WorkBuddy 5.12.1** 起，安装根目录的 `WorkBuddy.exe` 改为版本目录启动器（运行前会向标准输出打印 `activation-log`），真实 Electron 主程序位于 `versions/<版本>/WorkBuddy-app.exe`。自动发现优先从 `activation.record` 读取激活版本，再在对应目录寻找固定名称的客户端主程序（激活记录缺失或失效时按版本号降序回退），同时凭据助手支持从标准输出尾部逐行提取 JSON 回执以容忍启动器前缀日志；Windows 下 `WORKBUDDY_EXE` 指向安装根目录的 `WorkBuddy.exe` 时也会自动解析到当前激活版本的 `WorkBuddy-app.exe`，若直接指向具体版本的 `WorkBuddy-app.exe` 则原样保留。

签到流程：

1. 📂 **定位**凭据文件（自动探测，或用 `WORKBUDDY_AUTH_FILE` 覆盖）
2. 🔍 **查询** `POST /v2/billing/meter/checkin-activity-status` —— 今天是否已领？
3. 🎁 **领取** 若未领，`POST /v2/billing/meter/daily-checkin`
4. 🐱 **成长中心** 领旅行礼物 → 派 Buddy → 同步扫描桌面与小程序（`miniprogram`）成长任务并去重接单与领奖 → 检查等级任务、新手礼包与补偿状态 → 轮询官方横幅与 `/portal/activity/tasks` 已达标活动奖励 → 断登自动补登（有补登卡时，每轮最多补一天）→ 连登奖励兑换 → 开盲盒 → 能量开 Buddy 盲盒（零伪造埋点，仅领取已达标或开放的幂等奖励）
5. 📤 **输出** 一行 JSON，`report` 字段是人话汇报，并汇总当前剩余积分（`remaining_credits`）与未完成官方活动提醒（`pending_activities`）。多账号运行时，这两个字段在对应的 `accounts[]` 项中。

补登只从服务端活跃日历中选择**当月、今天之前、活动上线之后且活跃分数为零**的日期，优先补最近的断点，每轮最多用一张卡。`makeup_dates` 是**已补登记录**，这些日期会被排除；日历缺失或格式异常时停止补登并提醒，不推测缺失日期的状态。规则与验证依据见[补登兼容说明](docs/plans/makeup-compatibility.md)。

> [!NOTE]
> 查询请求按网络错误或服务端 5xx 退避重试，次数受时间预算限制；补登、抽奖、领奖等写操作**不**重试，避免超时发生在服务端处理完成之后造成重复提交。两个签到接口例外——状态查询是只读的，领取接口本身幂等（当天重复领取只会返回「已签」，不会再发一次积分），故允许重试。整个运行受时间预算约束，详见「配置」。
>
> 所有请求都打到官方客户端用的同一个 endpoint（国内版 `https://copilot.tencent.com`，CodeBuddy CLI 国际站 `https://www.codebuddy.ai`，AI 版 `https://www.workbuddy.ai`）。签到接口系从桌面端 `app.asar` 逆向得到，仅供个人自动化使用。

</details>

---

## 🔧 配置

<details>
<summary>查看 WorkBuddy 环境变量</summary>

| 环境变量 | 作用 |
|---|---|
| `WORKBUDDY_AUTH_FILE` | 自动探测失败时，手动指定凭据文件路径 |
| `WORKBUDDY_ACCOUNTS_DIR` | 多账号清单与凭据副本的存放目录（默认脚本同目录的 `accounts/`）。目录里是本机登录凭据副本，建议放在只允许自己访问的位置 |
| `WORKBUDDY_EXE` | 指定与加密凭据对应的客户端**可执行文件**；Windows 5.12.1+ 可直接指向安装根目录的 `WorkBuddy.exe`（自动解析到当前激活版本的 `WorkBuddy-app.exe`）或指定版本的 `WorkBuddy-app.exe`（旧版为 `WorkBuddy.exe`，AI 版为 `WorkBuddyAI.exe`），macOS 为 `.app/Contents/MacOS/` 内实际可执行文件。路径错误时直接报告，不静默回退 |
| `WORKBUDDY_SIGNIN_LOG` | `silent` 模式下日志文件路径（默认 `signin.log`） |
| `WORKBUDDY_ENV_FILE` | 自定义 `.env` 文件路径（默认读取脚本同目录的 `.env`，见「使用 `.env` 配置」） |
| `WORKBUDDY_SERVERCHAN_SENDKEY` | 可选：Server酱 Turbo / Server酱³ 的 SendKey；配置后，`auto` / `silent` 每次执行发送一条脱敏汇报 |
| `WORKBUDDY_FEISHU_WEBHOOK` | 可选：飞书（Lark）自定义机器人 Webhook 地址；配置后，`auto` / `silent` 每次执行发送一条脱敏汇报 |
| `WORKBUDDY_FEISHU_SECRET` | 可选：飞书自定义机器人开启「签名校验」时的密钥，配合 `WORKBUDDY_FEISHU_WEBHOOK` 使用 |
| `WORKBUDDY_BUDGET_SECONDS` | 单次运行的网络请求时间预算。签到类命令默认 `420`（7 分钟）、上限 `540`；`silent-poll` / `silent-growth` 轮询默认 `180`、上限 `240`。**Windows 上须为正数且小于对应计划任务的 `ExecutionTimeLimit`**（macOS launchd 无此限制）。非法值、`≤0` 或超上限都会夹到安全值，并在输出里附 `config_warning` |
| `WORKBUDDY_GROWTH_LOG_EMPTY` | 设为 `1`（或 `true`/`yes`/`on`）时，`silent-poll` 连空跑也写日志；默认只在领到东西或出错时记录 |
| `WORKBUDDY_CAMPAIGN_CODES` | 可选：逗号分隔的官方 `portal/activity/tasks` 活动码列表；未设时自动扫描横幅关联与内置活动码 |
| `WB_NOTIFY_TIMEOUT` | 仅 `notify.py`：覆盖子进程超时秒数（30~1200），默认按命令分级（签到 480 / 轮询 260）。非法值忽略 |

</details>

> [!NOTE]
> 时间预算须小于计划任务的 `ExecutionTimeLimit`。两个任务的时限不同，所以上限也分开算：签到任务 PT10M → 上限 `540`，轮询任务 PT5M → 上限 `240`，各留 60 秒给解释器启动和收尾。网络异常时单个请求最坏要耗 30 秒，若不设上限，接口逐个超时会把任务跑穿被系统强杀——而结果是在最后才写日志的，当天记录会整条丢失。预算耗尽时脚本主动收尾并如实记录，剩余项留到下次。
>
> 若你要调整某个任务的 `ExecutionTimeLimit`，须同步改 `signin.py` 顶部对应的 `MAX_BUDGET_SECONDS` / `POLL_MAX_BUDGET_SECONDS`（分别对应签到任务与轮询任务）。
>
> macOS 的 launchd **没有** `ExecutionTimeLimit` 这类外部时限，不会把跑久了的任务强杀，所以上面的上限只是 Windows 侧的约束；macOS 上脚本内置的时间预算就是唯一的兜底，保持默认即可。

### 使用 `.env` 配置（可选）

不想把变量写进 shell 配置或计划任务，可以在 `signin.py` 同目录创建一个 `.env` 文件（格式可参考仓库里的 `.env.example`）：

```dotenv
WORKBUDDY_FEISHU_WEBHOOK=https://open.feishu.cn/open-apis/bot/v2/hook/...
WORKBUDDY_FEISHU_SECRET=...
WORKBUDDY_SERVERCHAN_SENDKEY=...
```

- 脚本启动时自动读取，支持 `#` 注释、空行、`export KEY=VALUE`、单/双引号包裹的值
- 只加载 `.env.example` 列出的脚本配置。已有环境变量优先，设为空字符串也不会被覆盖
- 要指定其他路径，请在启动脚本前设置环境变量 `WORKBUDDY_ENV_FILE`。写在 `.env` 内不会生效
- `KEY= # 说明` 表示空值，`KEY=#内容` 保留开头的 `#`。Windows 文件路径可加引号，反斜杠按原样保留
- `.env` 可能包含 Webhook / SendKey 等敏感信息，仓库已忽略默认 `.env`；如指定其他配置文件路径，请确保该文件也不会被 Git 提交
- 使用 UTF-8 编码，文件最大 64 KiB。超限或读取失败时跳过整个文件，格式异常的行会单独跳过

---

## 📲 可选：Server酱每日签到通知

Linux 小主机可以用 cron 直接运行脚本，并通过 [Server酱 Turbo](https://sct.ftqq.com/) 或 [Server酱³](https://sc3.ft07.com/) 接收每日签到汇报。先在对应平台配置接收渠道并取得 SendKey，再将它设置到运行 `signin.py` 的环境中。无需安装额外 Python 包，脚本仍可单文件部署。

手动运行示例：

```bash
export WORKBUDDY_SERVERCHAN_SENDKEY='替换为你的 SendKey'
python3 /你的路径/workbuddy-auto-signin/signin.py auto
```

cron 不会自动继承终端里临时 export 的变量。可在 `crontab -e` 中给每日任务配置：

```cron
WORKBUDDY_SERVERCHAN_SENDKEY=替换为你的SendKey
5 0 * * * /usr/bin/python3 /你的路径/workbuddy-auto-signin/signin.py silent
```

- 不配置 SendKey 时不发送通知。`SCT...` 使用 Turbo，`sctp<用户编号>t...` 使用 Server酱³ 的官方接口。
- 仅 `auto` / `silent` 发送：成功、已签过、无活动或失败都会汇报；多账号轮转后汇总成一条。普通轮询、查询、自检和账号管理命令不推送。
- 每次执行发送一次，不做跨次去重。重复运行或用 `auto` 做成长轮询会增加消息数，请按渠道额度安排频率。
- 发送内容取自脱敏后的 `report`，可能含账号别名；不发送完整接口响应或认证请求头。SendKey 应保存在本机配置中，不要提交到仓库。
- 推送请求的超时为 5 秒，不重试。失败时在本地输出或日志里附 `notification_warning`，签到结果和退出码保持原有含义。

---

## 📲 可选：飞书每日签到通知

不想额外注册 Server酱，也可以直接把**飞书自定义机器人**的 Webhook 配到运行环境里，签到汇报会以文本消息发到机器人所在的群。无需安装额外 Python 包，脚本仍可单文件部署。

1. 飞书群设置 → 群机器人 → 添加机器人 → **自定义机器人**，复制 Webhook 地址（`https://open.feishu.cn/open-apis/bot/v2/hook/...`）；
2. 如果机器人开启了「签名校验」，同时复制签名密钥；
3. 配置到环境变量或脚本同目录的 `.env` 文件后运行 `signin.py auto`：

```bash
export WORKBUDDY_FEISHU_WEBHOOK='替换为你的 Webhook 地址'
export WORKBUDDY_FEISHU_SECRET='替换为你的签名密钥'   # 未开启签名校验可不设
python3 /你的路径/workbuddy-auto-signin/signin.py auto
```

如果不想写全局环境变量，把这两行写进 `signin.py` 同目录的 `.env` 即可（详见「使用 `.env` 配置」）：

```dotenv
WORKBUDDY_FEISHU_WEBHOOK=替换为你的Webhook地址
WORKBUDDY_FEISHU_SECRET=替换为你的签名密钥
```

cron 里同样可以直接写在任务行前：

```cron
WORKBUDDY_FEISHU_WEBHOOK=替换为你的Webhook地址
5 0 * * * /usr/bin/python3 /你的路径/workbuddy-auto-signin/signin.py silent
```

- 不配置 Webhook 时不发送通知；`WORKBUDDY_FEISHU_SECRET` 仅在机器人开启签名校验时需要
- 与 Server酱通知互不冲突：两者都配置时都会发送
- 仅 `auto` / `silent` 发送：成功、已签过、无活动或失败都会汇报；多账号轮转后汇总成一条；普通轮询、查询、自检和账号管理命令不推送
- 发送内容取自脱敏后的 `report`，可能含账号别名；不发送完整接口响应或认证请求头
- 推送请求超时为 5 秒，不重试。失败时在本地输出或日志里附 `notification_warning`，签到结果和退出码保持原有含义
- Webhook 与密钥应保存在本机配置中，不要提交到仓库；国际版 Lark 的 `https://open.larksuite.com/open-apis/bot/v2/hook/...` 同样支持

---

## 🧪 排错

需要处理的结果会在 `update_hint` 中附上更新和反馈链接。先核对计划任务或 AI 自动化实际运行的 `signin.py` 路径。通过 Git 克隆安装时，可在仓库目录运行 `git pull --ff-only`。直接下载脚本时，请从项目仓库下载最新版并替换对应文件。[项目仓库](https://github.com/88lin/workbuddy-auto-signin)

也可以把下面这段指令交给 AI 助手。

> 帮我确认 WorkBuddy 自动签到实际用的是哪份脚本，再把它更新到官方仓库最新版。保留本机的账号配置和定时任务，更新后运行 `python signin.py doctor` 和 `python signin.py status`，告诉我检查结果。[项目仓库](https://github.com/88lin/workbuddy-auto-signin)

<details>
<summary>查看详细错误码与处理方法</summary>

| 现象 | 处理 |
|---|---|
| `NO_AUTH / 未找到登录凭据` | 先登录一次 WorkBuddy 桌面端（Windows / Linux 也可用 CodeBuddy CLI）；或设置 `WORKBUDDY_AUTH_FILE` |
| `NO_AUTH / WORKBUDDY_AUTH_FILE 指向的文件不存在` | 环境变量路径写错了——核对 `looked_in` 字段里的实际路径 |
| `NO_SESSION` | 本地缺少登录会话或必要字段，请先登录客户端 |
| `AUTH_ERROR / INVALID_FORMAT` | 凭据结构或令牌格式无效；先检查凭据来源和客户端版本 |
| `AUTH_ERROR / UNSUPPORTED_ENVELOPE` | 加密格式尚不支持，请更新脚本；反复重新登录不会解决格式不兼容 |
| `AUTH_ERROR / RUNTIME_NOT_FOUND` 或 `INVALID_RUNTIME_PATH` | 检查客户端安装位置，设置正确的 `WORKBUDDY_EXE` |
| `AUTH_ERROR / RUNTIME_UNAVAILABLE` 或 `HELPER_PROTOCOL` | 所选运行时不具备所需能力或返回无效结果，请检查客户端和脚本版本 |
| `AUTH_ERROR / KEY_MISMATCH` 或 `DECRYPT_FAILED` | 检查所选客户端是否与凭据匹配，以及凭据是否完整；多版本安装可用 `WORKBUDDY_EXE` 明确选择 |
| `AUTH_ERROR / HELPER_TIMEOUT` | 凭据助手超时并已停止，稍后重试或检查运行时 |
| `AUTH_REJECTED / HTTP 401` | 服务端拒绝认证；检查客户端登录状态、凭据对应的服务地址及脚本版本，不能仅凭 401 断言过期 |
| `FORBIDDEN / HTTP 403` | 服务端拒绝操作，检查账号权限或活动条件。签到用 `step` 记录被拒步骤，日常任务中的成长中心拒绝用 `growth_step` 记录（如「查旅行状态」）。单独运行 `growth` 时使用 `step`。已知“兑换档位未解锁”按正常业务状态处理 |
| `INACTIVE / 签到活动未开启` | 非签到季，属正常，无需处理 |
| `NETWORK / 网络不可达` | 断网或服务端不可用，**非**登录问题。脚本内置退避重试（5/15/30/60/90 秒，受时间预算约束），跨得过"刚开机网络还没就绪"那几十秒；仍失败就等下一次运行 |
| `TIMEOUT / 时间预算不足` | 已领到的奖励照常记录。若领取请求已提交但来不及回查，下一轮会重新检查是否到账 |
| `ERROR / 登录凭据文件不是合法 JSON` | 本地凭据文件损坏——重新登录一次 WorkBuddy 桌面端即可重建 |
| `ERROR / 脚本运行异常（...）` | 异常不会静默丢失：`silent` 模式会写进 `signin.log`；可重跑 `python signin.py status` 看原始返回 |
| 00:05 那次失败，连签却没断 | 正常——轮询任务（01/05/09/13/17/21 点）会先查状态，未签就补上。补签那轮日志会带 `"trigger": "poll"` |
| `SKIPPED / 另一个签到进程正在运行` | 同一账号目录的进程共用运行锁。等待 30 秒仍未取得锁时跳过整轮，多账号轮转中的所有账号都留到下一次触发。是否到账以实际领取记录或查签结果为准 |
| 旧日志出现 `领取失败：请求处理中，请勿重复操作（HTTP 429）` | 服务端当时正在处理同一笔领取。查找同一时段的 `CLAIMED` 记录，或运行 `python signin.py status` 确认是否到账。新版会在收到该回执后自动回查 |
| 连登兑换「进阶」未解锁（连登天数不足） | 正常——三档分别要连登满 7 / 14 / 28 天，天数不够时服务端返回 403，脚本按常态处理，不记为失败 |
| 旧日志反复出现 `date is not broken, no makeup needed` | 旧版误把已补登记录当作待补日期；更新脚本即可。新版从活跃日历选断点；查询后日期已被补上的情况按正常状态跳过 |
| 查补登日历失败 / 补登模块异常 / 补登失败 | 本轮停止补登，失败原因写入 `report`，并返回非零退出码与 `needs_attention: true`；已领取的签到积分和其他奖励仍保留 |
| `signin.log` 里查不到轮询记录 | 正常——空跑（已签过 / Buddy 还在路上 / 今日名额已用完）默认不落盘。想逐轮查看就设 `WORKBUDDY_GROWTH_LOG_EMPTY=1` |
| 轮询任务一直显示「今日旅行名额已用完」 | 服务端每日只放行一次派出，当天已派过就会这样，属正常。第二天自动恢复 |
| 调试原始返回 | `python signin.py status` 或 `python signin.py all`。当 `claim` 或 `all` 收到处理中回执时，`http` 和 `body` 保留原始返回，`recheck` 记录回查结果 |
| `EXPIRED` / 多账号里某个账号 `AUTH_REJECTED` | 重新登录对应账号，核对身份后执行 `python signin.py bind <名字> --force`。多个账号需要逐个更新 |
| `AUTH_ERROR` / `UID_MISMATCH` | 快照里的 UID 与账号清单不一致。先检查清单和快照是否被替换。`doctor` 也会做这项检查，无法据此判断客户端当前登录了哪个账号 |
| `DEFERRED` / 多账号提示留到下一轮 | 时间预算不够再跑一个账号，属正常保护；账号数多时调大 `WORKBUDDY_BUDGET_SECONDS`（须小于计划任务时限） |
| `DEFERRED` / 服务端正在处理同一笔领取 | 领取接口返回 HTTP 429、业务码 10001 和「请求处理中」提示，回查成功且显示仍未签到。脚本留到下一轮确认。回查出错时记录实际错误 |
| `MISSING` / 凭据副本丢失 | `accounts/` 里的快照被删了：重新登录该账号后 `python signin.py bind <名字> --force` |

</details>

> [!IMPORTANT]
> 需要处理的结果会附 `needs_attention: true`；静默模式也会记录认证错误。成长中心部分步骤成功不会掩盖其他步骤的硬失败，失败原因会同时进入 `report`。`status` / `claim` / `all` 请求失败返回非零退出码，`all` 的状态查询失败时不会继续领取。

---

<a id="qoder-cn"></a>

## 🎁 可选：Qoder 每日 100 Credits

独立的 `qoder_signin.py` 为符合活动资格的个人账号自动领取每日 100 通用 Credits。Windows 支持两个版本，macOS 支持 Qoder CN。[Qoder CN 官方规则](https://docs.qoder.cn/events/100credits) · [Qoder 国际版官方规则](https://docs.qoder.com/events/100credits)

活动规则（以官方页面为准）：

- 每天 **10:00（UTC+8）** 刷新，每个窗口可领 **100 Credits**，领取后 **30 天**有效
- Qoder CN 面向**试用期用户、专业版/高级版/旗舰版个人付费订阅用户，以及有效会员卡用户**。
- Qoder 国际版面向 **Pro 试用期用户和 Lite / Pro / Pro+ / Ultra 个人付费订阅用户**。
- **免费体验版自 2026 年 11 月 19 日 10:00（UTC+8）起不再开放领取**；团队版及企业订阅用户也不适用
- 调整前已领取的 Credits 不会被收回，各笔奖励在原有 30 天有效期内继续可用；试用、订阅或会员卡失效后，从下一轮起不再符合领取条件
- **没有补领**，错过当天窗口就没了
- 领取接口幂等：同一窗口重复调用只返回已领取，不会多发

### 前置条件

- 账号符合对应版本的活动资格
- 已安装并**登录过对应版本的 Qoder 桌面端**
- 本机有 **Python 3**（与 WorkBuddy 共用即可，无第三方包）

> 自动读取登录态支持 **Windows** 与 **macOS**：
>
> - **Windows**：凭据由 DPAPI 保护，密钥从 `Local State` 解出，AES-256-GCM 解密。
> - **macOS**：密钥在登录钥匙串（`Qoder CN App Safe Storage`），凭据是 AES-128-CBC。
>   Python 标准库没有 AES，这一步交给客户端自带的 Electron 运行时（Node）完成，
>   所以同样不需要 `pip install`。
>
> Linux 暂无自动读取，可设 `QODER_TOKEN`，但令牌会过期，不推荐长期保存。

> [!NOTE]
> 免费体验版用户可使用本节下方的卸载命令停止 Qoder 每日领取任务。资格调整后反复重新登录不会恢复领取资格。`doctor` 只检查本地登录态和设备组件，不校验活动资格；资格以官方客户端及服务端当前返回为准。

### 一键安装（Windows）

```powershell
# Qoder CN
powershell -ExecutionPolicy Bypass -File .\install-qoder-windows.ps1

# Qoder 国际版
powershell -ExecutionPolicy Bypass -File .\install-qoder-windows.ps1 -International
```

两个版本共用 `QoderDailyCredits` 任务。重跑安装命令会将该任务切换到所选版本。

只创建一个任务，不碰 `WorkBuddyAutoSignin` / `WorkBuddyGrowthPoll`：

| 任务 | 触发 | 干什么 |
|---|---|---|
| `QoderDailyCredits` | 每天 10:05 起，另加 11:05 / 15:05 / 19:05 / 23:05 | 查询并领取，静默写 `qoder_signin.log` |

触发时间会按活动刷新时间（UTC+8 10:00）换算成本机时间；在国内时区就是上面这几个点。五次触发是为了兜住「10:05 时活动还没下发 / 刚开机网络没就绪」；领取本身幂等，已领过只会查询，不会重复领。

> [!NOTE]
> 登录有效期由客户端管理。若出现 `AUTH_REJECTED`，请打开对应版本的 Qoder 桌面端重新登录。输出中的 `token_expires_at` 是当前登录态的到期时间。

### 一键安装（macOS）

```bash
bash install-qoder-macos.sh
```

只创建一个 launchd 任务（`qoder-daily-credits`），不碰 WorkBuddy 的两个任务：

| 任务 | 触发 | 干什么 |
|---|---|---|
| `qoder-daily-credits` | 每天 10:05，另加 11:05 / 15:05 / 19:05 / 23:05 | 查询并领取，每轮一行 JSON 写入 `~/Library/Logs/QoderDailyCredits/out.log` |

安装脚本会先跑一次 `doctor` 自检（不联网、不领取），通过后才注册；注册失败会用备份自动回滚，不会把已有任务弄丢。
自检会忽略终端里的临时 `QODER_TOKEN`，确认桌面登录态可用；自定义的 `QODER_EXE` / `QODER_AUTH_DIR` 会按安装时的当前目录展开为绝对路径，用于自检并保存到后台任务。

> [!NOTE]
> macOS 上首次读取登录态时，系统可能弹出钥匙串授权框（`Qoder CN App Safe Storage`）。选「始终允许」，否则后台任务会卡在等待授权。
>
> Python 解释器优先取 `/opt/homebrew/bin/python3` 或 `/usr/local/bin/python3`（Intel 机），找不到才用 `PATH` 里的；`/usr/bin/python3` 在没有 Xcode Command Line Tools 时只是占位壳，装了 launchd 任务会静默失败。要强制指定可用 `QODER_PYTHON=/path/to/python3 bash install-qoder-macos.sh`。

### 手动运行 / 自检

```bash
python qoder_signin.py doctor          # 离线检查登录态和设备组件，不联网
python qoder_signin.py status          # 只查活动列表，不领取
python qoder_signin.py auto --dry-run  # 只报告会领到什么
python qoder_signin.py auto            # 真的领取（幂等）
```

Windows 国际版在命令后加 `--international`，例如 `python qoder_signin.py status --international`。该模式读取 `%APPDATA%\com.qoder.app*` 下的国际版登录态，连接 `https://openapi.qoder.sh`，自动领取范围为每天 10:00（UTC+8）刷新的 100 Credits 活动。

`doctor` / `status` / `auto` 都输出一行 JSON。`status` 的活动列表中，`title` 是活动名称，`auto_claimable` 表示脚本按当前版本和活动窗口是否会尝试领取。

领取成功时 `report` 形如 `成功领取 100 Credits（act-20261013-146，领取后 30 天有效）`；本窗口已领过则是 `本周期已领取 100 Credits（...）`。

**日志**：默认写在脚本同目录的 `qoder_signin.log`。和 WorkBuddy 轮询一样，只有**真领到、活动异常或出错**才落盘；「已领过」「没有活动」不写。想连空跑也记录，设 `QODER_SIGNIN_LOG_EMPTY=1`。

**卸载**：

Windows：

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall-qoder-windows.ps1
```

与 `install-qoder-windows.ps1` 同粒度：只注销 `QoderDailyCredits`，不碰 WorkBuddy 那两个任务。删完会回读确认，确实不存在才报「完成」；失败会打印可复制的手动命令并以退出码 `1` 结束。不动脚本文件、不删日志，日志路径在结尾打印出来。

只想手敲一条的话：

```powershell
Unregister-ScheduledTask -TaskName "QoderDailyCredits" -Confirm:$false
```

macOS：

```bash
bash uninstall-qoder-macos.sh
```

### 配置

登录态、服务地址和设备组件的环境变量覆盖项用于默认的 Qoder CN 模式。日志设置适用于两版。

| 环境变量 | 作用 |
|---|---|
| `QODER_AUTH_DIR` | 指定 Qoder CN 数据目录；Windows 默认扫描 `%APPDATA%\com.qodercn.app*`，macOS 默认扫描 `~/Library/Application Support/com.qodercn.app*` |
| `QODER_TOKEN` | 手动提供 access token（Linux 或调试用；优先于本地登录态） |
| `QODER_BASE_URL` | 覆盖 API 端点，默认 `https://openapi.qoder.com.cn` |
| `QODER_EXE` | macOS：指定 Qoder CN 可执行文件（默认 `/Applications/Qoder CN.app`） |
| `QODER_UMID_EXE` | 指定客户端自带的 `runtime-info.exe`（Windows；自动探测失败时） |
| `QODER_SIGNIN_LOG` | `silent` 模式的日志路径（默认 `qoder_signin.log`） |
| `QODER_SIGNIN_LOG_EMPTY=1` | 空跑也写日志 |

> [!TIP]
> 安装后可运行 `python qoder_signin.py doctor` 检查登录态，再运行 `python qoder_signin.py status` 检查服务端活动下发。国际版在两个命令末尾都加 `--international`。这两个命令只查询状态。

> [!WARNING]
> Credits 领取接口同样是从桌面端行为推导的，服务端改一版就可能失效。脚本只读取运行者本机对应版本的 Qoder 登录态。使用风险自负，请遵守 Qoder 的服务条款。

---

## 🔐 安全与隐私

- 脚本只读取**你自己本机**的 WorkBuddy 会话文件，不含、不内嵌、不传输任何第三方密钥
- 永远不会打印 `accessToken`，`Authorization` 头不会出现在日志里
- 加密路径的密钥只在短生命周期的客户端子进程内使用；不写临时密钥文件、不缓存明文 token、不改写原凭据
- 凭据助手有独立超时及管道大小限制，受本次运行总时间预算约束；原始助手输出不进入日志
- 可安全 fork、分享、在自己机器上运行——它只作用于**你自己的**登录态

---

## ⚠️ 免责声明

> [!WARNING]
> 本项目为**非官方**工具，与腾讯或 WorkBuddy 无任何隶属关系。签到接口系从桌面端 `app.asar` 逆向得到。使用风险自负；接口可能随时变动且不另行通知。请遵守相关服务条款。

---

## 📊 Star History

<p align="center">
<a href="https://trendshift.io/repositories/196490?utm_source=trendshift-badge&utm_medium=badge&utm_campaign=badge-trendshift-196490" target="_blank" rel="noopener noreferrer"><img src="https://trendshift.io/api/badge/trendshift/repositories/196490/daily?language=Python" alt="88lin%2Fworkbuddy-auto-signin | Trendshift" width="250" height="55"/></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/88lin/workbuddy-auto-signin/star-history/assets/my-star-history/star-history-dark.svg">
  <img alt="Star History" src="https://raw.githubusercontent.com/88lin/workbuddy-auto-signin/star-history/assets/my-star-history/star-history-light.svg">
</picture>

<div align="center">

**看到这儿了，说明这脚本大概率对你有用 —— 那就[点个 ⭐ Star](https://github.com/88lin/workbuddy-auto-signin) 吧**

一秒的事，却能在接口哪天变了、脚本悄悄失灵时，让你还找得到回来的路。

</div>

---

## 📄 协议

[MIT](LICENSE) © 2026 [88lin](https://dev.88lin.eu.org/) · 仓库：[github.com/88lin/workbuddy-auto-signin](https://github.com/88lin/workbuddy-auto-signin)
