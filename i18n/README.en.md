<a name="top"></a>
<p align="center"><a href="../README.md">简体中文</a> &nbsp; · &nbsp; <a href="README.ja.md">日本語</a> &nbsp; · &nbsp; <strong>● English</strong></p>

<p align="center"><img src="../docs/banner.svg" width="100%" alt=""></p>

<h1 align="center">DeciLatch · 德西拉奇</h1>

<p align="center">One local board for Codex, Antigravity and Claude Code. Search conversations, assign tasks and review work by project.</p>

<p align="center"><a href="../LICENSE"><img src="../docs/badges.svg" width="580" alt="Windows · Python 3.12 · SQLite · Non-commercial"></a></p>
<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=en#demo"><strong>Try the demo</strong></a> &nbsp; · &nbsp; <a href="#setup">Install locally</a> &nbsp; · &nbsp; <a href="#privacy">Data and privacy</a></p>

https://github.com/user-attachments/assets/40e4a5d5-6221-4490-a880-68ae13ee2cbd

<a name="demo"></a>

## Sample board

The demo uses [fictional data](../demo.en.json) from projects including **Action Game Dev** and **Gemma Quantization**. It needs no sign-in and never reads your local sessions.

<p align="center"><a href="../docs/board-en.png?raw=1"><img src="../docs/board-en.png" alt="The Action Game Dev board showing sessions from all three agents by status, with review progress for subtasks." width="100%"></a></p>

<a name="relations"></a>

## Organize conversations

- **Find a message.** Press <kbd>Ctrl</kbd> + <kbd>K</kbd> to search across all three agents. Combine **My messages only** with filters for project, source, group, status and date. Select a result to read the highlighted message in context.
- **Follow the work.** Hover over a card to highlight related sessions across columns. Review subtasks from the parent, group sessions across projects or link two cards for reference.
- **Organize in bulk.** In **Groups**, choose **Manual** and drag the six-dot handle to move a card. Hold <kbd>Ctrl</kbd> to keep it in both groups. Select multiple cards to move, hide or restore them together.

<a name="hitl"></a>

### HITL · Human-in-the-loop learning

DeciLatch uses the groups you confirm as examples for new sessions. It leaves uncertain matches for review and respects your manual choices. Grouping runs locally without an API key or LLM tokens. [Try drag-and-drop grouping](https://xinqwq.github.io/DeciLatch/?lang=en#hitl)

<a name="roles"></a>

### DECI roles

The four roles draw on the **RACI** responsibility matrix. **D (Decision)** approves work or requests changes, **E (Expert)** does the work, **C (Consulted)** advises when needed, and **I (Interested)** follows progress.

<a name="setup"></a>

## Set up on Windows

Install **Python 3.12** and extract a copy of this repository. DeciLatch uses the Python standard library and SQLite. No extra packages are required.

1. For a new installation, create `.local/data/` in the repository and copy [config.example.json](../config.example.json) to `.local/data/config.json`. Keep any existing configuration.
2. Set `project` to your project’s root directory and `name` to its display name. If you have no project aliases or review file, set `aliases` to `[]` and `reviews` to `""`.
3. Double-click [打开看板.cmd](../打开看板.cmd) to open the [local board](http://127.0.0.1:47631/). Sync continues in the system tray after you close the browser.

To try the [local demo](http://127.0.0.1:47632/) without reading your sessions, run `python -B board.py --demo` from the repository root.

<details>
<summary>Start at sign-in and use the system tray</summary>

Press <kbd>Win</kbd> + <kbd>R</kbd>, open `shell:startup` and create a shortcut. Replace both paths below and set the shortcut’s working directory to the repository root.

```text
"<Python folder>\pythonw.exe" -B "<repository folder>\launch.pyw" --quiet
```

Hover over the tray icon to see the counts for work in progress and pending reviews, plus the last sync time. Double-click to open the board or right-click to restart or quit.

</details>

<details>
<summary>Connect clients and search local history</summary>

- DeciLatch syncs top-level Codex and Antigravity sessions. To open a session in Antigravity Desktop, copy [decilatch](../decilatch) to `%USERPROFILE%\.gemini\config\sidecars\decilatch` and enable DeciLatch under **Automations**.
- The board reads Claude Code sessions and subagents from `%USERPROFILE%\.claude\projects` or the `projects` folder under `CLAUDE_CONFIG_DIR` if set. You can read saved logs without starting Claude Code.
- Full-text search covers locally readable messages. The initial index takes time to build. Subsequent updates run incrementally in the background. Choose **All projects** to search across projects. Separate terms with spaces to require all of them in one message.

</details>

<details>
<summary>External assignments, imports and Git snapshots</summary>

Choose a project to create an assignment without a session ID. Later you can link it to a top-level Codex or Antigravity session or an unclaimed entry in that project. Creating a card records the assignment locally without sending a message.

Supply a source ID when importing JSON or Markdown. Only entries matching the target project appear in **Unclaimed**. Replace `示例项目` with your project name. Keep the Chinese status values and Markdown column names even when the interface is in English.

```json
{
  "source": "peer-a",
  "project": "示例项目",
  "sessions": [
    {"id": "s1", "title": "Check lighting", "provider": "Codex", "assignee": "Sam", "D": "Lee", "E": "Sam", "status": "待验收"}
  ]
}
```

Each machine exports its own snapshot to `snapshots/` by default. Set `snapshot_dir` to use a private collaboration repository. DeciLatch reads other machines’ snapshots for the selected project without committing or pushing changes. Reimports and snapshot updates preserve your local role assignments and review decisions.

</details>

<a name="privacy"></a>

## Data and privacy

> [!IMPORTANT]
> Local mode indexes client records under your Windows account. Selecting a project only filters the view. The search index `message-search.sqlite3` contains message text. Keep your data directory private and avoid sharing a zip of the working tree.

- **Before sharing**, use `git archive` to export committed source. Snapshots can include hidden or archived sessions. Review project names, titles and IDs first.
- **Before deleting**, consider hiding cards. You can undo hiding in **History**. The client’s archive status stays unchanged. Permanent deletion cannot be undone and may remove the original Claude Code log.
- **Before upgrading**, quit from the tray and back up the data directory, original logs and review files. `git clean -fdx` removes the ignored `.local/` and `snapshots/` folders.

<details>
<summary>Existing data and migration</summary>

Data defaults to `.local/data/`. The `DECILATCH_DATA` override takes precedence over the legacy `AI_KANBAN_DATA` variable. The board also checks `DeciLatch-Data` and `AI-Kanban-Data` at the drive root. To move an installation, quit the service, move the entire data directory to an empty destination and update your paths.

Relationships migrate automatically at startup. You can also run `python -B migrate.py` with the service stopped. The first migration saves a database backup in `Backups` under the data directory.

</details>

<a name="license"></a>

## License

The [Non-Commercial Source-Available License](../LICENSE) (draft v1.0) requires prior written permission for commercial use. It is not an OSI-approved open source license. See the [Chinese summary](../README.md#license). Agent icons come from [Lobe Icons](https://github.com/lobehub/lobe-icons) under the [MIT license](../icons/LICENSE.txt).
