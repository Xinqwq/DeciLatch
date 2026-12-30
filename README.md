<a name="top"></a>
<p align="center"><strong>● 简体中文</strong> &nbsp; · &nbsp; <a href="i18n/README.ja.md">日本語</a> &nbsp; · &nbsp; <a href="i18n/README.en.md">English</a></p>

<p align="center"><img src="docs/banner.svg" width="100%" alt=""></p>

<h1 align="center">DeciLatch · 德西拉奇</h1>

<p align="center">把 Codex、Antigravity 和 Claude Code 的会话放在同一张本地看板上，按项目查对话、分任务、验收成果。</p>

<p align="center"><a href="LICENSE"><img src="docs/badges.svg" width="580" alt="Windows · Python 3.12 · SQLite · Non-commercial"></a></p>
<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=zh#demo"><strong>在线体验</strong></a> &nbsp; · &nbsp; <a href="#setup">本机安装</a> &nbsp; · &nbsp; <a href="#privacy">数据与隐私</a></p>

https://github.com/user-attachments/assets/5d7ca97f-45f7-4af0-9c51-d2f7a831fbcc

<a name="demo"></a>

## 看板示例

在线演示无需登录，使用「动作游戏开发」和「Gemma 量化实验」等项目的[虚构数据](demo.json)，不会读取本机会话。

<p align="center"><a href="docs/board-zh.png?raw=1"><img src="docs/board-zh.png" alt="动作游戏开发项目的看板，按状态展示三家助手的会话和子任务验收进度。" width="100%"></a></p>

<a name="relations"></a>

## 整理会话

- **找原话**　按 <kbd>Ctrl</kbd> + <kbd>K</kbd> 搜索三家的本机对话。勾选「只搜我说的」，再按项目、来源、分组、状态和日期筛选。点击结果就能定位到原句，查看上下文。
- **看关系**　悬停卡片，相关会话会跨列高亮。在父任务里逐项或批量验收子任务。跨项目的会话可以放进同一组，互相参考的会话可以标为「关联」。
- **批量整理**　在「分组」里选「手动排序」，拖动六点手柄就能换组，按住 <kbd>Ctrl</kbd> 可保留原组。勾选多张卡片能一起移动、隐藏或恢复。

<a name="hitl"></a>

### HITL · 人机协同学习

你确认过的分组会成为新会话的分类样例。拿不准的先放进「待确认」，手动分组不会被覆盖。分类在本机完成，无需 API Key，也不消耗大模型 Token。[试试拖动分组](https://xinqwq.github.io/DeciLatch/?lang=zh#hitl)

<a name="roles"></a>

### DECI 分工

分工灵感来自 **RACI** 职责矩阵。**D（决定）** 负责验收，**E（专家）** 执行任务，**C（询问）** 在遇到问题时提供建议，**I（关心）** 跟进进度。

<a name="setup"></a>

## 在 Windows 上使用

安装 **Python 3.12**，下载并解压本仓库。使用 Python 标准库和 SQLite，无需安装第三方包。

1. 首次使用时，在仓库内创建 `.local/data/`，将 [config.example.json](config.example.json) 复制为 `.local/data/config.json`。已有配置请保留。
2. 把 `project` 改成项目根目录，`name` 改成显示名。没有项目别名或验收表时，将 `aliases` 设为 `[]`，`reviews` 设为 `""`。
3. 双击 [打开看板.cmd](打开看板.cmd)，浏览器会打开[本机看板](http://127.0.0.1:47631/)。关闭浏览器后，托盘里的看板会继续同步。

只想试用示例数据？在仓库目录运行 `python -B board.py --demo`，即可打开[本地演示](http://127.0.0.1:47632/)，不会读取个人会话。

<details>
<summary>登录自启与托盘</summary>

用 <kbd>Win</kbd> + <kbd>R</kbd> 打开 `shell:startup`，创建快捷方式。将下方路径换成本机路径，起始位置设为仓库目录。

```text
"<Python 目录>\pythonw.exe" -B "<仓库目录>\launch.pyw" --quiet
```

悬停托盘图标可查看进行中、待验收数量和上次同步时间。双击打开看板，右键可重启或退出。

</details>

<details>
<summary>客户端接入与全文搜索</summary>

- Codex 和 Antigravity 同步主会话。要从卡片跳回 Antigravity 桌面端，将 [decilatch](decilatch) 目录复制到 `%USERPROFILE%\.gemini\config\sidecars\decilatch`，在「自动化」里启用 DeciLatch。
- Claude Code 从 `%USERPROFILE%\.claude\projects` 读取主会话和子代理。设置过 `CLAUDE_CONFIG_DIR` 时读取该目录下的 `projects`。查看已保存的日志无需启动 Claude Code。
- 全文搜索只查本机能读取的内容。首次建索引需要一些时间，之后在后台增量更新。选「全部项目」可跨项目查找，多个关键词用空格分隔，同一条消息须全部命中。

</details>

<details>
<summary>外部派发、导入与 Git 快照</summary>

选择具体项目后，可以先建派发卡，稍后再绑定同项目的 Codex、Antigravity 主会话或待认领会话。建卡只记录分工，不会代发消息。

导入 JSON 或 Markdown 清单时指定来源代号。只有符合目标项目的条目会进入「待认领」。将示例中的项目名替换成实际项目名。

```json
{
  "source": "peer-a",
  "project": "示例项目",
  "sessions": [
    {"id": "s1", "title": "检查灯光", "provider": "Codex", "assignee": "小林", "D": "小王", "E": "小林", "status": "待验收"}
  ]
}
```

每台机器只导出自己的快照。默认写入 `snapshots/`，也可用 `snapshot_dir` 指向合作项目的私有仓库。看板按项目只读合并其他来源，不会代你提交或推送。重新导入或读取新快照会保留本机确认的分工和验收结果。

</details>

<a name="privacy"></a>

## 数据与隐私

> [!IMPORTANT]
> 本机模式会索引当前 Windows 账户下的客户端记录。项目筛选只改变显示范围。搜索索引 `message-search.sqlite3` 含消息正文，请勿上传数据目录或打包整个工作区。

- **分享前**　源码可用 `git archive` 导出。快照可能包含已隐藏或已归档的会话，请逐条检查项目名、标题和 ID。
- **清理前**　隐藏不会更改客户端的归档状态。「操作记录」可以撤销隐藏等操作。永久删除无法撤销，删除 Claude Code 本机记录还可能移除原始日志。
- **升级前**　退出托盘服务，备份数据目录、原始日志和验收文件。`git clean -fdx` 会删除被忽略的 `.local/` 和 `snapshots/`。

<details>
<summary>旧版数据与迁移</summary>

默认数据目录为 `.local/data/`。指定目录时，`DECILATCH_DATA` 优先于旧变量 `AI_KANBAN_DATA`。看板也会检查盘根目录的 `DeciLatch-Data` 和 `AI-Kanban-Data`。迁移时先退出服务，再将整个数据目录移到空的目标目录并更新路径。

旧关系会在启动时自动迁移。也可停服后运行 `python -B migrate.py`。首次迁移前会在数据目录的 `Backups` 中备份数据库。

</details>

<a name="license"></a>

## 许可

本项目采用[非商用源码可用许可](LICENSE)（v1.0 草稿），不属于 OSI 认证的开源协议。商业使用需事先取得书面授权。来源图标使用 [Lobe Icons](https://github.com/lobehub/lobe-icons)（[MIT](icons/LICENSE.txt)）。

<details>
<summary>中文许可摘要，以英文原文为准</summary>

允许个人学习、非营利研究和非商用评估。在许可范围内可复制和修改，分享未经修改的副本时须附带原许可并保留署名。第三方组件适用各自的许可。软件按现状提供，不附带担保。

</details>
