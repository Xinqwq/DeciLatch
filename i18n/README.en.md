<a name="top"></a>
<p align="center"><a href="../README.md">简体中文</a> &nbsp; · &nbsp; <a href="README.ja.md">日本語</a> &nbsp; · &nbsp; <strong>● English</strong></p>

<p align="center"><img src="../docs/banner.svg" width="100%" alt=""></p>

<h1 align="center">DeciLatch · 德西拉奇 — A board for assigning and reviewing work across AI agents</h1>

<p align="center">Organize Codex, Antigravity and Claude Code sessions by project on one Windows board.</p>

Review subtasks individually or in bulk from the parent task. When you reimport a list or load a new Git snapshot, the board keeps the role assignments and review decisions you confirmed locally. The board shows the source status from the snapshot separately.

<p align="center"><a href="../LICENSE"><img src="../docs/badges.svg" width="580" alt="Windows · Python 3.12 · SQLite · Non-commercial"></a></p>
<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=en#demo"><strong>▶ Try the board online</strong></a> &nbsp; / &nbsp; <a href="#demo">Screenshot &amp; demo</a> &nbsp; / &nbsp; <a href="#hitl">HITL</a> &nbsp; / &nbsp; <a href="#roles">Roles</a> &nbsp; / &nbsp; <a href="#setup">Setup</a> &nbsp; / &nbsp; <a href="#relations">Relationships</a> &nbsp; / &nbsp; <a href="#privacy">Privacy</a> &nbsp; / &nbsp; <a href="#license">License</a></p>

<h2 align="center">One swing. Two hits?</h2>
<p align="center">In the Action Game Dev sample project, one sword swing makes two −18s pop up. Did the enemy lose health twice, or did the UI draw the same number twice?</p>

https://github.com/user-attachments/assets/85e6cc71-61c2-480f-ab06-a9a129ed2955

<p align="center">Original video · Use the volume icon to unmute &nbsp; · &nbsp; <a href="https://xinqwq.github.io/DeciLatch/?lang=en#film">Updated video with chapters</a> &nbsp; · &nbsp; <a href="https://raw.githubusercontent.com/Xinqwq/DeciLatch/main/docs/game-en.mp4">Download MP4</a> &nbsp; · &nbsp; 1080p &nbsp; / &nbsp; 33 s</p>

<p align="center">Follow the bug across linked sessions and groups. At 10 s, the replay holds each hit in frames 12 and 13 for 1.8 seconds, then shows both frames side by side with the fix for 2.8 seconds. The second half brings all three agents onto one board and shows DECI roles and the Windows tray tooltip.</p>

<a name="demo"></a>

## ⚡ Try the demo

**[Open the live demo](https://xinqwq.github.io/DeciLatch/?lang=en#demo)** No installation or sign-in required. Press <kbd>Ctrl</kbd> + <kbd>K</kbd> to search the public examples or hover over a card to highlight related tasks. Click **View example** to read the conversation. The demo is read-only and never connects to your local board.

The site and live demo start in Carbon Violet, a black and purple theme. Your browser remembers which of the six themes you choose. Use the language dropdown to follow your system settings or pick Simplified Chinese, Japanese or English. Scroll down or back up to watch the five icons fall. Fling one into the others, or return to the top to reset them.

**Hide or restore several cards at once.** Check the cards, then drag any selected card to the monster or tap **Hide selected**. Click the monster to change its look or restore selected sessions. When you search, **Select matches** only selects the results. Hiding leaves the original sessions’ archive status untouched.

Open **History** in the bottom right to review the last 50 changes. Even after the notification disappears or the page reloads, you can undo a batch, edit, review, assignment or other recorded change. Undo newer changes to the same item first. Board history stays in the local database. Display preferences and demo history stay in this browser. Undoing an export only affects the unchanged local snapshot. Copies already shared stay with their recipients.

<p align="center"><a href="../docs/board-en.png?raw=1"><img src="../docs/board-en.png" alt="DeciLatch demo with four status columns showing the Codex parent task, an Antigravity damage display check and a Claude Code save for reproducing the bug." width="100%"></a></p>
<p align="center">The cube icon marks the project name. Start with “Why did one swing deal damage twice?” in Action Game Dev. Of the four subtasks, the save file is approved and the retest is still in review. <a href="../docs/board-en.png?raw=1">View full-size screenshot</a></p>

To try the demo locally, run this command from the `DeciLatch` repository root with **Python 3.12**. The read-only demo needs no AI account or client and never reads your own sessions.

```powershell
python -B board.py --demo
```

The [local demo](http://127.0.0.1:47632/) opens in your browser. Stop it with <kbd>Ctrl</kbd> + <kbd>C</kbd>.

**Language on the local board.** Click the globe at the top right to choose English, Simplified Chinese, Japanese or **Use system language**. By default, the board follows the Windows display language and falls back to English for other languages.

Your browser saves the choice in `localStorage`. Changing languages reloads the page and keeps your current project and hidden columns. On the local board, the Windows tray menu and tooltip switch languages too. The demo has its own settings.

### 🎮 Trace a double hit

Choose **All projects** and search **All sessions** for **Why did one swing deal damage twice?** On the Codex card, follow **⇄ Both ways** to the Antigravity session on hit detection and **→ Sent** to the one on damage popups. The log shows two hits. HP fell from 100 to 82 to 64.

Clear the search, switch to **Groups** and expand **Single swing**. In **Frame Inspector**, compare frames 12 and 13. Both show the same attack hitting the same enemy. After the fix, the enemy has 82 HP left. Return to **Board**, search for **Keep a save that reproduces the bug** and click **View example** to see where the Claude Code session saved the game for the retest.

With **All projects** selected, look under **Other records**. Open **Codex CLI** to find “Can one swing still hit two enemies?” Under **Subagents**, “Trim the replay to the swing” belongs to the parent session “Check the hits frame by frame.” **Background logs** holds the retest notes, and **Empty files** shows a retest log with no entries yet.

[Why work together?](https://xinqwq.github.io/DeciLatch/?lang=en#collaboration) Hiding the second −18 could still leave the enemy at 64 HP. Claude Code traces the hit logic, Codex writes a regression test for 82 HP, and Antigravity checks the replay frame by frame. Review all three results under one parent task.

<a name="hitl"></a>

### 🧩 HITL · Human-in-the-Loop Learning

**[Try grouping a card](https://xinqwq.github.io/DeciLatch/?lang=en#hitl)** One swing, two −18s. Where would you look first? Drag the fictional session to **Hit detection** or **Damage popups** and see how the suggested groups change for the Antigravity and Claude Code sessions. The demo leaves your local board untouched.

On your PC, DeciLatch uses your confirmations and corrections to group new sessions and reassess pending cards. It compares text using **TF-IDF** and **cosine similarity**. Only assignments you confirm count as examples. Grouping runs locally and uses no LLM calls or extra tokens.

### 🧪 Investigate an LLM experiment

Search **All projects** for **INT4**. Why are the logits identical before and after quantization? Compare both run orders in one process with results from separate processes. Clear the search and expand **Run manifest** in **Groups** to see how the vision team records the same experimental controls.

### Where the examples came from

[All 40 sessions across 8 projects](../demo.json) are fictional. That count includes Codex CLI and subagent sessions. The background log and empty file are two additional records. See the [English sample data](../demo.en.json) for the translated examples. Action Game Dev and Frame Inspector are original sample projects. Six more cases draw on the public issues below. The simulated investigations and fixes do not represent the upstream teams’ findings. Click **View example**, then the issue number to open the original discussion.

| Public issue | What to investigate |
| --- | --- |
| [Gemma #904](https://github.com/google-deepmind/gemma/issues/904) | Reverse the order of NONE and INT4 to check for trace reuse in a single process. |
| [Gemma 4 #896](https://github.com/google-deepmind/gemma/issues/896) | Trace the 1120 and 280 token settings through image preprocessing and the vision encoder. |
| [Claude Code #120878](https://github.com/anthropics/claude-code/issues/120878) | Prototype pins, completion states and groups for sessions with the same title in different worktrees. |
| [Codex #71176](https://github.com/openai/codex/issues/71176) | Separate environment and directory filters in `/resume` when local and cloud folders share a name. |
| [Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092) | Check whether output links still resolve to the right files after two terminals compress their histories. |
| [Google Gen AI SDK #3618](https://github.com/googleapis/python-genai/issues/3618) | Check whether descriptions beside `$ref` survive when two properties share a definition. |

<a name="roles"></a>

## Roles and inspiration

The **RACI** responsibility matrix inspired the **D / E / C / I** roles. We adapted them for teams working with multiple AI agents.

- **D (Decision)** decides whether to approve the work and explains any changes needed.
- **E (Expert)** completes subtasks or contributes specialist expertise.
- **C (Consulted)** advises before an assignment or when work stalls.
- **I (Interested)** tracks progress and reviews snapshot history.

<a name="setup"></a>

## 🛠️ Run the local board

DeciLatch runs on Windows with Python 3.12, SQLite and the static files in this repository. It uses only the Python standard library and listens on [127.0.0.1:47631](http://127.0.0.1:47631/).

> [!IMPORTANT]
> Local mode indexes conversations under your Windows account. Git ignores `.local/`, but zipping the entire project includes private data. Use `git archive` to share source code. Back up `.local/` before deleting the project or running `git clean -fdx`.

**Upgrading from an earlier version.** DeciLatch automatically recognizes the old `AI_KANBAN_DATA` environment variable and `AI-Kanban-Data` folder. Keep your existing configuration and database. DeciLatch also recognizes an Antigravity extension already installed under `ai-kanban`. If you move the repository, update the target and working directory of your startup shortcut.

1. Create `.local/data/` in the project and restrict access to your Windows account. Existing `DeciLatch-Data` folders at the drive root still work. To migrate, exit the board from the tray and move the entire data folder to `.local/data/` while the destination is empty. The `DECILATCH_DATA` environment variable takes precedence.
2. Copy [config.example.json](../config.example.json) into that folder as `config.json`. Set `project` to your project root and `name` to its display name. Keep the other keys in the file.
3. Double-click [打开看板.cmd](../打开看板.cmd). If the board is already running, the launcher opens the existing instance.

<details>
<summary>Configure projects, worktrees and reviews</summary>

| Key | What to enter |
| --- | --- |
| `aliases` | Other names for the main project |
| `worktrees` | Paths to additional Git worktrees |
| `repository_folders` | Names of parent folders that contain repositories |
| `reviews` | Path to the review table |
| `scene_titles` | A map from session IDs to display titles |
| `scene_prefix` | Title prefix for numbered scenes |
| `audit_prefix` | Opening text that identifies a review conversation. Leave it empty to disable detection. |
| `ag_project` | Antigravity project ID |
| `ag_manager` | Antigravity session ID for the lead reviewer |

Keep configuration and review files in your private data folder.

</details>

<details>
<summary>Start silently when you sign in to Windows</summary>

1. Press <kbd>Win</kbd> + <kbd>R</kbd>, enter `shell:startup` and press <kbd>Enter</kbd>.
2. Create one shortcut in this folder. Replace the placeholders in the **Target** field with absolute paths.

   ```text
   "<Python folder>\pythonw.exe" -B "<repository folder>\launch.pyw" --quiet
   ```

3. Set **Start in** to the repository folder. Remove any duplicate shortcuts for DeciLatch.

At your next sign-in, the board starts in the background without opening a browser. Closing Codex or your browser leaves it running.

</details>

### How Claude Code sync works

Every 30 seconds, the local service checks `%USERPROFILE%\.claude\projects` for new or modified JSONL files from main sessions and subagents. If you set `CLAUDE_CONFIG_DIR`, it checks the `projects` subfolder there. Sync continues with the browser closed.

- **Read a transcript.** In **All sessions**, click **Transcript** to read a conversation saved on this PC, even after a subscription lapses. Sync and browsing leave Claude Code files intact. The board never calls the Claude CLI, opens the Claude client or runs past commands.
- **Remove unwanted entries.** Open a standalone prompts-only or empty entry and review the local log named in the deletion dialog. Without an individual log, the board only removes the entry and prevents reimport. Deletion is permanent. Shared history, backups and cloud records stay untouched. Choose **Hide** to keep the original.
- **Fill in gaps.** Click **Sync local data** to also check desktop session metadata, `history.jsonl` and prompts and summaries retained by `claude-mem`. A summary alone cannot recover a missing reply.
- **Organize the archive.** Subagents appear under their original session. Sessions interrupted by a subscription error start in **To resume**. Stars, notes, relationships and manual edits stay on the local board.

## 🖥️ Use the system tray

Hover over the blue and purple stack of cards. The Windows tooltip shows **DeciLatch · All projects** on the first line, **In progress** and **In review** counts on the second, and **Last sync** on the third.

Counts refresh every 30 seconds across all projects, regardless of filters or hidden columns. If a sync fails, the tooltip flags the error and keeps the last successful counts.

Double-click the icon to open the board. If it's hidden, click **∧** on the taskbar and drag the icon next to the clock.

| Right-click menu | What happens |
| --- | --- |
| **Open board** | Opens the board in your browser. |
| **Restart board** | Waits for active requests to finish, then restarts silently. |
| **Exit** | Stops the service and launcher for this session. Sign-in startup stays enabled. Double-click [打开看板.cmd](../打开看板.cmd) to start again now. |

<details>
<summary>Crash recovery and debugging</summary>

After an unexpected exit, the launcher retries after 2, 4 and 8 seconds. A minute of uninterrupted operation resets the retry count. The data folder's `startup.log` records only the exit time, exit code and number of consecutive failures.

Run `python -B board.py` for foreground debugging. This mode has no tray icon.

</details>

## ↔ See which sessions contacted each other

Each card groups contacts by the other session, even across clients. **→ Sent** means this session sent a message, **← Received** means it received one, and **⇄ Both ways** indicates an exchange in both directions.

Hover over a contact for sent and received counts and the last contact time. Click it to jump to the other card. If one session contacted several others, each recipient appears separately.

The board indexes local send receipts in the background and matches the session IDs to cards on this machine. An ID mentioned in a transcript won't create a contact. If the receipt is missing or unrecognized, or either card is unavailable locally, the exchange won't appear.

**Counts indicate sent or queued messages.** They don't confirm that anyone read the message or finished the work. Contacts leave task relationships and review ownership unchanged and stay out of Git snapshots.

<a name="relations"></a>

## 🗂️ Organize sessions

Click the project name at the top left. The first visit opens your configured main project. The board remembers your project and view under **All sessions**. The sidebar, search, favorites and assignments follow the project selection.

Choose **All projects** for an overview or **Unassigned** for sessions with no clear project, such as temporary workspaces. The board uses registered roots, worktrees and session workspaces to identify projects. Switching projects leaves the original sessions untouched.

| View under **All sessions** | Use it to |
| --- | --- |
| **Board** | Track live status by column, including **In progress**. **Replied** means a reply arrived. Completion, approval and archiving are separate. On mobile, tap a column name to switch. |
| **Groups** | Browse relationships. Click a group name to collapse or expand it. Use **View group** from a client view or append `#group=<lead-session-id>` to the board URL. |
| **Table** | Sort by project, client or last update. |

**All sessions** brings together local sessions from Codex, Antigravity and Claude Code. A Claude conversation continued in Codex counts once. Background records and empty files stay in their own categories.

### Find related work on the board

On the local board, select **All projects**. The top row of each card shows the agent and status icons, project name and link count. Hover over an icon or focus it with <kbd>Tab</kbd> to see its label. Next to the timestamp, you can star, hide or pin the card. Choose **Manual** to drag it by the six-dot handle.

Cards in the same column sit together by relationship. Manually organized relationships take priority, and recent activity helps order groups. Parents precede their subtasks. Cards in different states keep their own columns.

- Hover over a card or focus it with <kbd>Tab</kbd> to highlight its parent, subtasks, group members and direct links. Column headers show matching counts. Move the pointer or focus away to clear the highlight.
- Read the latest summary, parent, group and links on the card. Parent cards list active and unreviewed subtasks first. The list starts expanded and adds nothing to the totals. Click the progress indicator to toggle it.
- Use **Columns** to the right of search to hide columns, or **Show all** to restore them. The browser remembers your choices per project. Jumping to a hidden card temporarily reveals its column and clears any blocking filters. Switching views restores your column choices.

| Single click in **All sessions → Board** | Destination |
| --- | --- |
| The **↳ Parent task** link or a child card's title | Parent card |
| A subtask in the parent's list | Child card in its status column |
| Parent card's title | Subtask manager |
| **Review** | Review panel |
| **Open ↗** | Original session in Codex or Antigravity |
| **Transcript** | Locally saved conversation, shown on the board |

### Set up relationships

Select cards and click **Organize selected**. You can also open **Organize**, paste several IDs and click **Select matches**. Removing a relationship keeps the conversations.

| Relationship | How it works |
| --- | --- |
| **Subtasks** | The first card is the parent. Use **Set as parent** to choose another. Each child has one parent at most, so detach it before reassigning it. Click the parent’s title to review subtasks individually or in bulk. |
| **Same group** | Give related sessions a shared group name, even across projects. |
| **Related** | Creates a two-way link between the first session and each of the others. |

**Auto-grouping.** Every 30 seconds, the board compares titles, early and recent prompts, projects and working folders with group names and your manual examples. In **Groups → Needs input**, cards with the same top choice appear together. Click one of up to three group names on a card to confirm it. When the text gives no clues, the board labels frequent project groups separately. You can also choose a group yourself. Manual choices take priority, even when you remove a session from its last group.

**Group several cards.** Check cards or click **Select all** next to a heading, then click **Choose group** at the bottom. With **Keep originals** selected, pick an existing group or create one. To move cards, choose **Move out**, select the groups to leave, then pick the destination. Other manual groups stay intact. **Confirm top choices** sends each card to its first suggested group. Only visible, checked cards are affected. Undo the batch in **History**.

**Drag between groups.** In **Groups**, select **Manual**. Press and hold a card’s six-dot handle, then drag it to another group. The card leaves the current group and joins the destination. Hold <kbd>Ctrl</kbd> while dragging to keep it in both. To move several cards from one group, check them and drag any selected card.

**Organize and filter.** In **All sessions**, pin groups or cards to the top. Groups also have **Pin to bottom**. They appear in the order you pin them, with the latest one last. In **Manual** mode, move groups with ↑ and ↓ in the header, including **Needs input**. You can also drag the handle or focus it and use the arrow keys. Related cards in one column move together. Inside a group you can reorder individual cards. **Sort and filter** lets you sort by project or update time and filter by date. Switching back to manual restores the order for this project.

**CLI relays.** The board, groups and table collapse recognized CLI hand-offs and batch reviews. Click **CLI relays** next to the heading to expand them. Starred, pinned and parent or child cards remain visible. Client views and contact history stay intact.

**Empty Antigravity CLI entries.** If only an empty index entry exists, open its details and click **Remove permanently from board…**. Review the entry, then click **Remove permanently**. This removes the card and its group memberships from the local board and skips it on future syncs. You can’t undo this. The Antigravity client’s index and files stay unchanged.

To group work across projects, select cards in the current project, choose **Organize selected → Same group** and check **Select across projects**. Search for the other project or session and add the matches. The group name is shared. Each session keeps its project. Click **Show whole group** to include members from other projects.

<details>
<summary>Migrate relationships from earlier versions</summary>

At startup, the board migrates the old subordinate relationship to **Subtasks** and merges the collaboration and reference relationships into **Related**. Existing scene reviews follow live results until someone records a manual decision on the parent. That local decision then takes precedence.

To migrate manually, stop the service and run `python -B migrate.py`. The first migration saves a SQLite backup in `Backups` under the data folder. Repeating the migration won't duplicate relationships.

</details>

## Integrations and collaboration

<details>
<summary>🛰️ <strong>Open Antigravity desktop sessions</strong></summary>

To open desktop sessions from the board, use the default Windows installation of Antigravity Desktop and its bundled `sidecar_sdk`.

1. Copy the [decilatch](../decilatch) folder to `%USERPROFILE%\.gemini\config\sidecars\decilatch`. Update both extension files when upgrading.
2. Enable **DeciLatch** under **Automations** in Antigravity. No credentials are required.
3. In **All sessions**, click **Open ↗** on an Antigravity card. You can also click a card in the Antigravity view or a title in the table. **Scene lead** opens the lead review session. For command-line sessions, click **Transcript** in **All sessions**.

The extension fetches a short-lived session ID from the local board and calls `sidecar.ui.toggleConversation`. Switching sessions sends no message and starts no work. The board confirms the switch request once the extension responds. If it times out, try again or click **Transcript** in **All sessions**.

Disable the extension under **Automations** to turn off switching. Local transcripts remain available. Snapshots from other machines can't trigger a local switch.

</details>

<details>
<summary>📨 <strong>Track external assignments</strong></summary>

Choose a specific project, click **＋ Assign**, then enter the title, assignee, D/E roles, status and **Report back** instructions. Click **Save assignment**. You can add a link or bind a session from this project later. No session ID is required to create a card.

Assignments are local records. Creating one sends no message and runs no task. See [DECI roles](#roles) for the labels.

### Import and claim sessions

1. Open **External assignments → Import list** and confirm the target project.
2. Paste JSON or Markdown, supply a stable, unique source ID such as `peer-a` and click **Import as unclaimed**. The list must fit within 4 MB.
3. Open **Unclaimed**. Choose **Claim locally** to organize a session under **All sessions**. If you already have an assignment card, choose **Claim and link to an existing assignment** or start from that card with **Bind to a session**.

Each entry needs a project, session ID and title. A single-project JSON file can specify the project once at the top level. The project must match the selected project. The main project also accepts configured aliases and its folder name unless another registered project uses that name. The importer skips invalid, missing or conflicting project information and never guesses from titles.

<details>
<summary>Copy a JSON or Markdown example</summary>

Replace `示例项目` with your project name. Keep the Chinese status values and Markdown headers shown here, even when the interface is in English. For example, `待验收` appears as **In review**.

```json
{
  "source": "peer-a",
  "project": "示例项目",
  "sessions": [
    {"id": "s1", "title": "Check lighting", "provider": "Codex", "assignee": "Sam", "D": "Lee", "E": "Sam", "status": "待验收"}
  ]
}
```

You can also paste a JSON array or a Markdown table. Include the project on each row and enter the source ID in the import dialog.

```markdown
| 项目 | 会话 ID | 标题 | 承接人 | D | E | 状态 | 回传说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 示例项目 | s2 | Check textures | Sam | Lee | Sam | 待验收 | Attach screenshots |
```

</details>

Imported IDs include the source to prevent collisions. The main project uses `ext:<source>:<session-id>`. For other projects, the ID also includes a project identifier to keep matching session IDs separate. Importing the list again leaves local records intact.

Binding preserves the assignment's owner, DECI roles, status, report and relationships. If both cards have parents, detach one before binding.

</details>

<details>
<summary>📦 <strong>Share project snapshots through Git</strong></summary>

> [!WARNING]
> Session titles may contain private information. Review the exported JSON before sharing it. Commit only the file you intend to share, in a private collaboration repository.

1. Set `snapshot_dir` in your local `config.json` to a folder in the team's private Git repository. By default, the board writes to its own Git-ignored `snapshots` folder.
2. Open **External assignments → Export snapshot**, confirm the current project and click **Save local snapshot**. Each machine writes its own `<source>.json`. The first export saves the source ID locally. Other projects get a filename suffix to prevent overwrites.
3. Review and exchange the files using Git. The board automatically reads other sources for the same project when the files change. You handle commits, pulls and pushes.

Snapshots include the source, project and each top-level local Codex or Antigravity session's ID, title, client and work status. They exclude transcripts, reports, local path fields, command-line sessions, review records, contacts and external cards.

Unclaimed snapshot entries are read-only and disappear when you remove the file. Claiming or binding saves a local record. The board displays later updates from the source separately, preserving local review decisions and DECI roles.

</details>

<a name="privacy"></a>

## 🔒 Search, sync and privacy

- Press <kbd>Ctrl</kbd> + <kbd>K</kbd> to find titles, IDs, subtasks and actions across categories. Search within a category to find text in archived conversations. In the Codex view, click a card to open the session.
- The active tab checks project progress every five seconds and refreshes immediately when you return. The background service checks Claude Code logs independently every 30 seconds.
- Your browser remembers the theme and expanded cards for the current site. Use the same address to keep those preferences.

**Keep your data folder and backups out of Git and public shares.** The folder holds conversation data, notes, stars, relationships and tasks. The repository's ignore rules allow only selected application files, examples, documentation and tests.

Stop the service before copying the database, or use the SQLite backup API for a consistent snapshot. To restore everything, also keep the original local logs, indexes and review files.

All six themes preserve the original colors of the locally bundled [Lobe Icons](https://github.com/lobehub/lobe-icons) SVGs from `@lobehub/icons-static-svg` 1.107.0 ([MIT license](../icons/LICENSE.txt)).

<details>
<summary>🧪 <strong>Run the checks</strong></summary>

From a clean checkout without local configuration, verify that the demo stays isolated from local data in all three languages. The second check tests language selection and translations. It requires Node.js. The board itself runs without Node.js.

```powershell
python -B tests/check_demo.py
python -B tests/check_i18n.py
```

<details>
<summary>Full integration checks</summary>

Start the local board first. The full suite expects existing archives, project indexes, tasks and reviews. Checks that modify data use temporary files or in-memory copies.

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

## ⚖️ License

The [Non-Commercial Source-Available License](../LICENSE) (draft v1.0) governs this snapshot. A [Chinese guide](../README.md#license) is available. This is not an OSI-approved open source license. Contact the maintainer for written permission before commercial use, enterprise integration or paid customization.

<p align="center"><a href="#top">↑ Back to top</a></p>
