<a name="top"></a>
<p align="center"><strong>● 简体中文</strong> &nbsp; · &nbsp; <a href="README.ja.md">日本語</a> &nbsp; · &nbsp; <a href="README.en.md">English</a></p>

<h1 align="center"><img src="docs/banner.svg" width="100%" alt="AI Kanban"></h1>

<p align="center"><strong>一张看板，串起分散在不同项目和 AI 助手里的会话。</strong><br>在 Windows 上跟进 Codex 和 Antigravity 的进度，检索本机 Claude Code 存档。</p>
<p align="center"><a href="LICENSE"><img src="docs/badges.svg" width="580" alt="Windows · Python 3.12 · SQLite · Non-commercial"></a></p>
<p align="center"><a href="#demo">试用演示</a> &nbsp; / &nbsp; <a href="#setup">接入本机</a> &nbsp; / &nbsp; <a href="#relations">会话关系</a> &nbsp; / &nbsp; <a href="#privacy">隐私</a> &nbsp; / &nbsp; <a href="#license">许可</a></p>

<h2 align="center">一剑，两次伤害？</h2>
<p align="center">头上跳了两次 −18，是真扣了两次血，还是多画了一个数字？</p>

<p align="center"><a href="docs/game-zh.mp4?raw=1"><img src="preview.webp" alt="像素战斗中挥剑一次却扣血两次。Codex 和 Antigravity 分查判定与飘字，回放对照找到重复命中。" width="100%"></a></p>
<p align="center"><a href="docs/game-zh.mp4?raw=1"><strong>▶ 下载带音效的中文版</strong></a> &nbsp; · &nbsp; MP4 &nbsp; / &nbsp; 1080p &nbsp; / &nbsp; 16 s</p>

<a name="demo"></a>

## ⚡ 先试一局

装好 **Python 3.12**，在仓库根目录运行。演示只读，不需要 AI 账号或客户端，也不会读取你的会话。

```powershell
python -B board.py --demo
```

浏览器会打开[本地演示](http://127.0.0.1:47632/)，用 <kbd>Ctrl</kbd> + <kbd>C</kbd> 停止。

### 🎮 沿着一剑查下去

搜索 **一剑怎么扣了两次血**。点「往来」看命中判定，点「已发」看飘字。两条伤害都进了日志，血量从 100 降到 82，又降到 64。

打开「单次挥剑」全组，跨到 **逐帧回放器** 看第 12、13 帧。修复后同一目标只扣一次，横扫两只怪和三段斩需要分别复测。

### 🧪 换成大模型研究

搜索 **INT4**。为什么量化前后的 logits 完全相同？对照同进程正反两种顺序和独立进程的输出，再点「实验运行清单」看视觉评测项目共用的记录格式。

### 案例原型

[8 个项目、40 条会话](demo.json)全部为模拟数据。《星芽突围》和逐帧回放器是原创案例。以下 6 组取材于公开议题，模拟对话、实验记录与修复进度均不代表上游结论。点「查看示例」，再点议题编号，就能读到原帖。

| 公开议题 | 看板里的排查任务 |
| --- | --- |
| [Gemma #904](https://github.com/google-deepmind/gemma/issues/904) | 切换 NONE 和 INT4 的先后顺序，排查同一进程里的编译缓存复用。 |
| [Gemma 4 #896](https://github.com/google-deepmind/gemma/issues/896) | 沿图像预处理和视觉编码器核对 1120 与 280 两个长度设置。 |
| [Claude Code #120878](https://github.com/anthropics/claude-code/issues/120878) | 给不同工作树的同名会话做置顶、完成标记和分组原型。 |
| [Codex #71176](https://github.com/openai/codex/issues/71176) | 拆开 `/resume` 的环境筛选和目录筛选，检查云端与本机同名目录。 |
| [Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092) | 检查两个终端压缩历史后，旧链接是否仍指向各自的完整输出。 |
| [Google Gen AI SDK #3618](https://github.com/googleapis/python-genai/issues/3618) | 用两个字段复用同一份定义，检查 `$ref` 旁的说明是否丢失。 |

<a name="setup"></a>

## 🛠️ 启动

正式看板仅监听 [127.0.0.1:47631](http://127.0.0.1:47631/)，使用 Python 3.12 标准库、SQLite 和本地静态文件。

> [!IMPORTANT]
> 本机模式会索引当前 Windows 账户的客户端记录。请把配置、数据库和验收文件放在仓库外，限制数据目录的访问权限，避免放进公共共享目录。迁移时沿用原配置和数据库。

1. **建数据目录。** 在仓库所在盘的根目录创建 `AI-Kanban-Data`。也可以用环境变量 `AI_KANBAN_DATA` 指定其他专用目录。
2. **填项目配置。** 把[示例配置](config.example.json)复制到数据目录，改名为 `config.json`。将 `project` 改为项目根目录，`name` 改为显示名，按需填写下表中的字段。
3. **打开看板。** 双击 [打开看板.cmd](打开看板.cmd)。若服务已运行，会直接打开现有看板。

<details>
<summary>配置别名、工作树、验收表和 Antigravity 项目</summary>

| 字段 | 用途 |
| --- | --- |
| `aliases`、`worktrees` | 项目别名、额外工作树 |
| `reviews`、`scene_titles` | 验收表路径、会话标题映射 |
| `ag_project`、`ag_manager` | Antigravity 项目、总控会话 ID |
| `repository_folders` | 仓库父目录名列表 |
| `scene_prefix` | 编号场景的标题前缀 |
| `audit_prefix` | 审核对话的开头，留空可关闭识别 |

</details>

<details>
<summary>登录 Windows 后静默自启</summary>

1. 按 <kbd>Win</kbd> + <kbd>R</kbd>，输入 `shell:startup`，打开当前用户的启动文件夹。
2. 新建快捷方式，把下面两处路径换成本机路径，填入「目标」。

   ```text
   "<Python 目录>\pythonw.exe" -B "<仓库绝对路径>\launch.pyw" --quiet
   ```

3. 「起始位置」填仓库目录。只保留一个启动快捷方式。

下次登录时看板会在后台启动，不弹出浏览器。关闭浏览器或 Codex 后，看板仍会运行。

</details>

## 🖥️ 系统托盘

在 Windows 任务栏找蓝紫色叠卡图标。如果看不到，点「∧」展开隐藏图标，再把它拖到时钟旁。

| 操作 | 效果 |
| --- | --- |
| 悬停 | 查看全部项目的「进行中」「待验收」数量和上次成功同步时间 |
| 双击或右键选「打开看板」 | 打开主页 |
| 右键选「重启看板」 | 等当前请求结束后静默重启 |
| 右键选「退出」 | 停止本次服务和启动器，保留下次登录自启 |

托盘每 30 秒刷新一次，不受页面筛选或隐藏列影响。同步失败时会提示异常并保留上次成功的统计。退出后可双击 [打开看板.cmd](打开看板.cmd) 立即恢复。

<details>
<summary>异常重启、日志和前台调试</summary>

服务异常退出后，启动器依次等待 2、4、8 秒重试。稳定运行满一分钟后，重试次数重新计算。

数据目录的 `startup.log` 只记录异常退出时间、退出码和连续失败次数。前台调试可用 `python -B board.py`，这种启动方式没有托盘图标。

</details>

## ↔ 谁联系了谁

卡片按对方会话列出「→ 已发」「← 收到」「⇄ 往来」。发给多人时，每位接收者单独占一行。

- **悬停**看发出次数、收到次数和最近联系时间。
- **单击**定位到对方卡片，包括其他项目的会话。

次数只表示已发送或已入队，无法确认对方是否已读或完成任务。联系记录不会改变子任务、同组、关联或验收归属，也不会写入 Git 快照。

<details>
<summary>为什么有些联系看不到？</summary>

首次索引在后台进行。看板从本机发送工具的回执中提取双方标识和时间，只有双方都能匹配本机卡片才显示。仅在正文提到会话 ID、无法识别回执或另一端不在本机时，都不会生成联系记录。

</details>

<a name="relations"></a>

## 🗂️ 整理会话

左上角切换项目，选「全部项目」看总览。「全部会话」汇总 Codex、Antigravity 和本机 Claude 存档，已接续到 Codex 的会话只计一次。

默认的「看板」按状态分列，即使没有任务也会显示「进行中」列。手机上点列名切换。「已回复」只表示收到回复，完成、验收和归档另行显示。

| 想做什么 | 怎么操作 |
| --- | --- |
| 找到有关系的卡片 | 悬停或按 <kbd>Tab</kbd> 聚焦，关联卡片会高亮，列头显示数量 |
| 找父卡或子卡 | 在「全部会话 → 看板」点子卡标题或「↳ 父任务 · 定位」。回到父卡后点清单条目可跳回子卡 |
| 管理和验收子任务 | 点父卡标题打开子任务管理，点「验收」逐项或批量处理 |
| 打开客户端或读存档 | 单击「打开 Codex ↗」「打开 Antigravity ↗」或「查看原文」。在 Codex 来源页也可直接点卡片 |
| 隐藏、恢复状态列 | 在搜索框右侧点「显示列」，逐列开关或点「显示全部」 |
| 搜索 | <kbd>Ctrl</kbd> + <kbd>K</kbd> 跨分类查标题、ID、子任务和操作。分类搜索框可查归档正文 |
| 排序 | 切到「表格」，按项目、来源或更新时间排序 |

<details>
<summary>建立子任务、同组和关联</summary>

勾选卡片后点「整理已选」，也可点「整理会话」粘贴多个 ID，再选中匹配结果。解除关系时会保留原会话。

| 关系 | 规则 |
| --- | --- |
| 「子任务」 | 第一张为父卡，点「设为主」可更换。每张子卡最多一个父任务，改挂前先解除原关系。父任务统一验收 |
| 「同组」 | 自定义组名，跨项目共用同一名称 |
| 「关联」 | 第一张与其余每张分别建立双向关联 |

同列优先按手动关系排列，父卡在前，组间参考最近活动。跨列卡片保留各自状态。卡面显示最新摘要、父任务名、组名和直接关联。

父卡的子任务清单默认展开，优先显示进行中和未验收项。点子任务进度可收起或展开，清单不重复计数。

</details>

<details>
<summary>让两个项目复用同一组会话</summary>

1. 勾选当前项目的卡片，点「整理已选 → 同组」。
2. 勾选「跨项目选择」，搜索另一个项目或会话并添加。各会话保留原项目归属。
3. 切到「分组」，点组名展开或收起。默认只显示本项目成员，点「查看全组」查看其他项目的成员。

从来源页点「查看分组」可以定位到组，也可以在主页地址后加 `#group=主会话ID` 直达。

</details>

<details>
<summary>项目归属、筛选和显示偏好</summary>

- 正式看板首次打开配置中的主项目。侧栏、搜索、收藏、派发和看板随项目切换。
- 看板根据登记的项目根目录、工作树和会话工作区识别项目。临时目录等难以判断的记录放在「未归属」。切换项目不会改动原会话。
- 后台记录和空文件保留在各自分类。实时会话跟随本机状态。
- 浏览器会记住当前项目、「全部会话」视图、主题和展开状态。显示列按项目保存，使用原地址可沿用偏好。
- 定位时若目标列被隐藏，会临时显示该列，切换视图后恢复。若筛选挡住目标，会清除相应筛选。

</details>

<details>
<summary>从旧版迁移关系</summary>

启动时会自动合并旧关系。「下属」并入「子任务」，「协作」和「相关」并入「关联」。已有场景验收结果沿用实时结果，父任务手动验收后以本机决定为准。

也可在服务停止后运行 `python -B migrate.py`。首次迁移前，会在数据目录的 `Backups` 中保存 SQLite 备份。重复运行不会新增关系。

</details>

## 进阶配置与协作

<details>
<summary>🛰️ <strong>Antigravity 桌面会话</strong></summary>

使用安装在 Windows 默认位置的 Antigravity 桌面版及其自带的 `sidecar_sdk`，无需填写凭据。

1. 将仓库里的 [ai-kanban](ai-kanban) 目录复制到 `%USERPROFILE%\.gemini\config\sidecars\ai-kanban`。
2. 在 Antigravity 的「自动化」里启用 **AI Kanban**。
3. 回到看板，单击「打开 Antigravity ↗」。来源页可点卡片，表格可点标题，「场景总控」直达验收会话。

跳转只切换会话，不会发消息或续跑任务。扩展响应后，看板提示已请求切换。超时可重试或点「查看原文」。命令行记录仍用「查看原文」。

<details>
<summary>扩展如何工作、升级和停用？</summary>

扩展只在本机向看板请求短时有效的会话 ID，通过 `sidecar.ui.toggleConversation` 跳转。其他机器的 Git 快照无法触发本机跳转。

升级时同步更新两个扩展文件。在「自动化」里停用即可关闭跳转，仍可查看原文。

</details>

</details>

<details>
<summary>📨 <strong>外部派发</strong></summary>

切到具体项目，点「＋ 派发」，填写标题、承接人、D/E、状态和回传说明。无需会话 ID，稍后可以补链接或绑定本项目的真实会话。

**派发只在本机记账**，不会给承接人发消息或执行任务。PMP 角色为 D（决定/控制）、E（专家）、C（询问）、I（关心）。

<details>
<summary>导入 JSON 或 Markdown 清单，先进入「待认领」</summary>

1. 进入「外部派发」，点选目标项目，确定一个稳定、唯一的来源代号。
2. 导入不超过 4 MB 的清单。每条都要有项目、会话 ID 和标题。单项目 JSON 可将项目名放在顶层。
3. 到「待认领」核对新记录。主项目用 `ext:来源:会话ID` 标识导入项，其他项目还会把项目名编码进 ID。重复导入不会改写本机记录。

**只导入当前项目。** 主项目也接受配置中的别名或项目目录名，但不接受已单独登记为其他项目的名称。没有项目、归属冲突或格式错误的行会跳过，系统不会根据标题推断项目。

```json
{
  "source": "peer-a",
  "project": "示例项目",
  "sessions": [
    {"id": "s1", "title": "检查灯光", "provider": "Codex", "assignee": "小林", "D": "小王", "E": "小林", "status": "待验收"}
  ]
}
```

也可粘贴 JSON 数组或下列 Markdown 表格，并在导入时填写来源代号。

```markdown
| 项目 | 会话 ID | 标题 | 承接人 | D | E | 状态 | 回传说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 示例项目 | s2 | 检查贴图 | 小林 | 小王 | 小林 | 待验收 | 附截图 |
```

</details>

<details>
<summary>认领会话或绑定已有派发卡</summary>

- 尚未建卡时，直接认领，再到「全部会话」整理。
- 已有派发卡时，从待认领条目点「认领并绑定已有派发卡」，也可以从派发卡点「绑定真实会话」。

若两边都有父任务，须先处理冲突。绑定保留派发卡上的承接人、PMP、状态、回传和关系。

</details>

</details>

<details>
<summary>📦 <strong>Git 快照</strong></summary>

> [!WARNING]
> 快照中的会话标题和 ID 仍可能包含隐私。请使用合作项目的私有仓库，逐条检查后仅提交准备共享的 JSON。看板不会代你提交、拉取或推送。

1. 在「外部派发」点「导出快照」，选择当前项目。每台机器只写自己的文件，来源代号在首次导出后保存到本机。
2. 通过 Git 更新快照。看板自动读取同一项目的其他来源，未认领条目只读展示，移除文件后不再出现。
3. 需要跟进时在本机认领或绑定。后续快照的来源状态单独显示，不改变本机验收和 PMP 归属。

<details>
<summary>快照目录、文件名和导出字段</summary>

- 默认写入看板仓库的 `snapshots/<本机来源>.json`。`snapshots` 目录已加入 Git 忽略规则，其他项目的文件另带项目后缀，避免互相覆盖。
- 在本机 `config.json` 中设置 `snapshot_dir`，可将快照写入合作项目专用的私有 Git 仓库。
- 只导出来源、项目、本机 Codex 和 Antigravity 主会话的 ID、标题、平台和工作状态。排除正文、回传、本机路径字段、命令行、审核记录、联系记录和外部卡。

</details>

</details>

<a name="privacy"></a>

## 🔒 使用与隐私

- **刷新。** 页面在前台时每 5 秒读取一次进度，切回时立即刷新。「同步本机」会重新扫描 Claude 日志。客户端本地数据格式可能随版本变化。
- **存储。** 对话、备注、星标、关系与任务数据保存在独立数据目录中。Git 仅跟踪允许的代码、示例、说明和测试。
- **备份。** 先停止服务或用 SQLite 备份接口取得一致的数据库快照。完整恢复还需原始日志、索引和验收文件。请妥善保管数据目录和备份。

来源图标使用 [Lobe Icons](https://github.com/lobehub/lobe-icons) 的彩色 SVG（`@lobehub/icons-static-svg` 1.107.0，[MIT 许可](icons/LICENSE.txt)）。图标从本机加载，六套主题均保留原色。

<details>
<summary>🧪 <strong>验证</strong></summary>

在没有本机配置的干净副本中，执行以下命令检查示例隔离性。

```powershell
python -B tests/check_demo.py
```

<details>
<summary>运行完整集成测试</summary>

先启动正式看板。本机需要已有归档、项目索引、任务和验收记录。涉及改动的用例使用内存副本或临时数据。

```powershell
python -B tests/check_start.py
python -B tests/check_tray.py
python -B tests/check_contacts.py
python -B tests/check_ui.py
python -B tests/check_handoff.py
python -B tests/check_archive.py
python -B tests/check_tasks.py
python -B tests/check_live.py
```

</details>

</details>

<a name="license"></a>

## ⚖️ 授权与边界

本公开副本采用非商用源码可用声明（见 [`LICENSE`](LICENSE)，中文对照见 [`LICENSE_CN.md`](LICENSE_CN.md)），不属 OSI 开源协议。如需商业授权、企业内嵌或定制合作，请联系维护者获取书面授权。

<p align="center"><a href="#top">↑ 返回顶部</a></p>

<p align="center"><strong>● 简体中文</strong> &nbsp; · &nbsp; <a href="README.ja.md">日本語</a> &nbsp; · &nbsp; <a href="README.en.md">English</a></p>
