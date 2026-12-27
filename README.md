<a name="top"></a>

<p align="center"><img src="docs/banner.svg" width="100%" alt=""></p>

<p align="center"><a href="LICENSE"><img src="docs/badges.svg" width="580" alt="Windows · Python 3.12 · SQLite · Non-commercial"></a></p>

<details>
<summary><strong>English</strong></summary>

<h1 align="center">DeciLatch · 德西拉奇 — A multi-agent board for DECI roles, reviews and baseline protection</h1>

<p align="center">Organize Codex, Antigravity and Claude Code sessions by project on one Windows board.</p>

Review subtasks individually or in bulk from the parent task. The board saves those decisions locally. **Baseline protection** keeps local DECI role assignments and review decisions intact when you reimport a list or read a newer Git snapshot. The board shows the source status from the snapshot separately.

<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=en#demo"><strong>▶ Try the board online</strong></a> &nbsp; / &nbsp; <a href="#demo-en">Screenshot &amp; demo</a> &nbsp; / &nbsp; <a href="#roles-en">Roles</a> &nbsp; / &nbsp; <a href="#setup-en">Setup</a> &nbsp; / &nbsp; <a href="#relations-en">Relationships</a> &nbsp; / &nbsp; <a href="#privacy-en">Privacy</a> &nbsp; / &nbsp; <a href="#license-en">License</a></p>

<h2 align="center">One swing. Two hits?</h2>
<p align="center">Two −18s pop up. Did the enemy lose health twice, or did the UI draw the same number twice?</p>

<p align="center"><a href="docs/game-en.mp4?raw=1"><img src="docs/game-en.webp" alt="One swing deals damage twice. The board brings together Codex, Antigravity and Claude Code sessions, shows DECI roles and zooms in on the Windows tray tooltip." width="100%"></a></p>
<p align="center"><a href="docs/game-en.mp4?raw=1"><strong>▶ Download the English clip with sound</strong></a> &nbsp; · &nbsp; MP4 &nbsp; / &nbsp; 1080p &nbsp; / &nbsp; 33 s</p>

<p align="center">Follow the bug across linked sessions and groups. At 10 s, the replay holds each hit in frames 12 and 13 for 1.8 seconds, then shows both frames side by side with the fix for 2.8 seconds. The second half brings all three agents onto one board and shows DECI roles and the Windows tray tooltip.</p>

<a name="demo-en"></a>

## ⚡ Try the demo

**[Open the live demo](https://xinqwq.github.io/DeciLatch/?lang=en#demo)** No installation or sign-in required. Press <kbd>Ctrl</kbd> + <kbd>K</kbd> to search the public examples or hover over a card to highlight related tasks. The read-only demo never connects to your local board.

The site and live demo start in Carbon Violet, a black and purple theme. Your browser remembers which of the six themes you choose. Use the language dropdown to follow your system settings or pick Simplified Chinese, Japanese or English. Scroll down to watch the icons fall past the preview, or fling one into the others. Scroll back to the top to reset them.

<p align="center"><a href="docs/board-en.png?raw=1"><img src="docs/board-en.png" alt="DeciLatch demo with four status columns showing the Codex parent task, an Antigravity damage display check and a Claude Code save for reproducing the bug." width="100%"></a></p>
<p align="center">Start with “Why did one swing deal damage twice?” on the left. Of the four subtasks, the save file is approved and the retest is still in review. <a href="docs/board-en.png?raw=1">View full-size screenshot</a></p>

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

### 🧪 Investigate an LLM experiment

Search **All projects** for **INT4**. Why are the logits identical before and after quantization? Compare both run orders in one process with results from separate processes. Clear the search and expand **Run manifest** in **Groups** to see how the vision team records the same experimental controls.

### Where the examples came from

[All 40 sessions across 8 projects](demo.json) are fictional. That count includes Codex CLI and subagent sessions. The background log and empty file are two additional records. See the [English sample data](demo.en.json) for the translated examples. The game and replay tool are original examples. Six more cases draw on the public issues below. The simulated investigations and fixes do not represent the upstream teams’ findings. Click **View example**, then the issue number to open the original discussion.

| Public issue | What to investigate |
| --- | --- |
| [Gemma #904](https://github.com/google-deepmind/gemma/issues/904) | Reverse the order of NONE and INT4 to check for trace reuse in a single process. |
| [Gemma 4 #896](https://github.com/google-deepmind/gemma/issues/896) | Trace the 1120 and 280 token settings through image preprocessing and the vision encoder. |
| [Claude Code #120878](https://github.com/anthropics/claude-code/issues/120878) | Prototype pins, completion states and groups for sessions with the same title in different worktrees. |
| [Codex #71176](https://github.com/openai/codex/issues/71176) | Separate environment and directory filters in `/resume` when local and cloud folders share a name. |
| [Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092) | Check whether output links still resolve to the right files after two terminals compress their histories. |
| [Google Gen AI SDK #3618](https://github.com/googleapis/python-genai/issues/3618) | Check whether descriptions beside `$ref` survive when two properties share a definition. |

<a name="roles-en"></a>

## Roles and inspiration

The **RACI** responsibility matrix inspired the **D / E / C / I** roles. We adapted them for teams working with multiple AI agents.

- **D (Decision)** makes the final call, approves work and decides when to lock the baseline.
- **E (Expert)** completes subtasks or contributes specialist expertise.
- **C (Consulted)** advises before an assignment or when work stalls.
- **I (Interested)** tracks progress and reviews snapshot history.

> DECI is specific to this project. Its roles do not map directly to RACI or define an official project management standard.

<a name="setup-en"></a>

## 🛠️ Run the local board

DeciLatch runs on Windows with Python 3.12, SQLite and the static files in this repository. It uses only the Python standard library and listens on [127.0.0.1:47631](http://127.0.0.1:47631/).

> [!IMPORTANT]
> Local mode indexes conversation records under your Windows account. Keep the data folder private and outside the repository. Client updates can change the format of these records.

**Upgrading from an earlier version.** DeciLatch automatically recognizes the old `AI_KANBAN_DATA` environment variable and `AI-Kanban-Data` folder. Keep your existing configuration and database. DeciLatch also recognizes an Antigravity extension already installed under `ai-kanban`. If you move the repository, update the target and working directory of your startup shortcut.

1. Create `DeciLatch-Data` at the root of the drive that holds this repository. To use a different folder, set the `DECILATCH_DATA` environment variable to its full path. Restrict access to your Windows account.
2. Copy [config.example.json](config.example.json) into that folder as `config.json`. Set `project` to your project root and `name` to its display name. Keep the other keys in the file.
3. Double-click [打开看板.cmd](打开看板.cmd). If the board is already running, the launcher opens the existing instance.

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

Keep your configuration and review files outside the board repository.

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

- **Read a transcript.** Click **View transcript** to read a conversation saved on this PC, even after a subscription lapses. The board reads Claude Code files without modifying them. It never calls the Claude CLI, opens the Claude client or runs past commands.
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
| **Exit** | Stops the service and launcher for this session. Sign-in startup stays enabled. Double-click [打开看板.cmd](打开看板.cmd) to start again now. |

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

<a name="relations-en"></a>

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
| **Open in Codex ↗** or **Open Antigravity ↗** | Original session in the desktop client |
| **View transcript** | Locally saved transcript |

### Set up relationships

Select cards and click **Organize selected**. You can also open **Organize**, paste several IDs and click **Select matches**. Removing a relationship keeps the conversations.

| Relationship | How it works |
| --- | --- |
| **Subtasks** | The first card is the parent. Use **Set as parent** to choose another. Each child has one parent at most, so detach it before reassigning it. Click the parent’s title to review subtasks individually or in bulk. |
| **Same group** | Give related sessions a shared group name, even across projects. |
| **Related** | Creates a two-way link between the first session and each of the others. |

To group work across projects, select cards in the current project, choose **Organize selected → Same group** and check **Select across projects**. Search for the other project or session and add the matches. The group name is shared. Each session keeps its project. Click **Show whole group** to include members from other projects.

<details>
<summary>Migrate relationships from earlier versions</summary>

At startup, the board migrates the old subordinate relationship to **Subtasks** and merges the collaboration and reference relationships into **Related**. Existing scene reviews follow live results until someone records a manual decision on the parent. That local decision then takes precedence.

To migrate manually, stop the service and run `python -B migrate.py`. The first migration saves a SQLite backup in `Backups` under the data folder. Repeating the migration won't duplicate relationships.

</details>

## Integrations and collaboration

<details>
<summary>🛰️ <strong>Open Antigravity desktop sessions</strong></summary>

To enable **Open Antigravity ↗**, use the default Windows installation of Antigravity Desktop and its bundled `sidecar_sdk`.

1. Copy the [decilatch](decilatch) folder to `%USERPROFILE%\.gemini\config\sidecars\decilatch`. Update both extension files when upgrading.
2. Enable **DeciLatch** under **Automations** in Antigravity. No credentials are required.
3. Click **Open Antigravity ↗** on the board, a card in the Antigravity view or a title in the table. **Scene lead** opens the lead review session. For command-line sessions, use **View transcript**.

The extension fetches a short-lived session ID from the local board and calls `sidecar.ui.toggleConversation`. Switching sessions sends no message and starts no work. The board confirms the switch request once the extension responds. If it times out, try again or open **View transcript**.

Disable the extension under **Automations** to turn off switching. Local transcripts remain available. Snapshots from other machines can't trigger a local switch.

</details>

<details>
<summary>📨 <strong>Track external assignments</strong></summary>

Choose a specific project, click **＋ Assign**, then enter the title, assignee, D/E roles, status and **Report back** instructions. Click **Save assignment**. You can add a link or bind a session from this project later. No session ID is required to create a card.

Assignments are local records. Creating one sends no message and runs no task. See [DECI roles](#roles-en) for the labels.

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

<a name="privacy-en"></a>

## 🔒 Search, sync and privacy

- Press <kbd>Ctrl</kbd> + <kbd>K</kbd> to find titles, IDs, subtasks and actions across categories. Search within a category to find text in archived conversations. In the Codex view, click a card to open the session.
- The active tab checks project progress every five seconds and refreshes immediately when you return. The background service checks Claude Code logs independently every 30 seconds.
- Your browser remembers the theme and expanded cards for the current site. Use the same address to keep those preferences.

**Keep your data folder and backups out of Git and public shares.** The folder holds conversation data, notes, stars, relationships and tasks. The repository's ignore rules allow only selected application files, examples, documentation and tests.

Stop the service before copying the database, or use the SQLite backup API for a consistent snapshot. To restore everything, also keep the original local logs, indexes and review files.

All six themes preserve the original colors of the locally bundled [Lobe Icons](https://github.com/lobehub/lobe-icons) SVGs from `@lobehub/icons-static-svg` 1.107.0 ([MIT license](icons/LICENSE.txt)).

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

<a name="license-en"></a>

## ⚖️ License

The [Non-Commercial Source-Available License](LICENSE) (draft v1.0) governs this snapshot. A [Chinese guide](LICENSE_CN.md) is available. This is not an OSI-approved open source license. Contact the maintainer for written permission before commercial use, enterprise integration or paid customization.

<p align="center"><a href="#top">↑ Back to top</a></p>

</details>

<details>
<summary><strong>日本語</strong></summary>

<h1 align="center">DeciLatch · 德西拉奇 — 複数の AI エージェントの役割を DECI で管理し、承認済みの基準を守るボード</h1>

<p align="center">Windows 上で Codex、Antigravity、Claude Code のセッションをプロジェクトごとに整理できます。</p>

親タスクでサブタスクを個別または一括でレビューし、結果をこの PC に記録します。外部リストを再度取り込んだり、新しい Git スナップショットを読み込んだりしても、この PC で確定したレビュー結果と DECI の役割分担は上書きされません。スナップショットに含まれる連携元のステータスは別に表示されます。

<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=ja#demo"><strong>▶ ブラウザーで試す</strong></a> &nbsp; / &nbsp; <a href="#demo-ja">画面とデモ</a> &nbsp; / &nbsp; <a href="#roles-ja">役割分担</a> &nbsp; / &nbsp; <a href="#setup-ja">初期設定</a> &nbsp; / &nbsp; <a href="#relations-ja">会話の整理</a> &nbsp; / &nbsp; <a href="#privacy-ja">プライバシー</a> &nbsp; / &nbsp; <a href="#license-ja">ライセンス</a></p>

<h2 align="center">ひと振りでダメージが 2 回？</h2>
<p align="center">「−18」が 2 つ。HP が実際に 2 回減ったのか、数字が二重に表示されただけなのか。</p>

<p align="center"><a href="docs/game-ja.mp4?raw=1"><img src="docs/game-ja.webp" alt="ひと振りで 2 回ダメージが入る不具合を調査。Codex、Antigravity、Claude Code のセッション、DECI の役割分担、Windows のトレイ表示を紹介します。" width="100%"></a></p>
<p align="center"><a href="docs/game-ja.mp4?raw=1"><strong>▶ 効果音付きの日本語版をダウンロード</strong></a> &nbsp; · &nbsp; MP4 &nbsp; / &nbsp; 1080p &nbsp; / &nbsp; 33 s</p>

<p align="center">会話のやり取りとグループをたどって、二重ダメージの原因を探ります。10 秒からは 12・13 フレーム目のヒットを各 1.8 秒ずつ表示。続く 2.8 秒で両方を並べて修正結果を確認します。後半は 3 つの AI の会話をまとめたボード、DECI の役割分担、Windows のトレイ表示を紹介します。</p>

<a name="demo-ja"></a>

## ⚡ デモを試す

**[オンラインデモを開く](https://xinqwq.github.io/DeciLatch/?lang=ja#demo)**　インストールもログインも不要です。<kbd>Ctrl</kbd> + <kbd>K</kbd> で公開サンプルを検索できます。カードにポインターを合わせると関連タスクが強調されます。デモは読み取り専用で、手元のボードには接続しません。

公式サイトとオンラインデモの初期テーマは「炭黒と藤色」です。6 種類から選べ、設定はブラウザーに保存されます。言語はプルダウンでシステム設定・簡体字中国語・日本語・英語から選べます。下へスクロールするとアイコンがプレビューを通り過ぎて落ちていきます。つかんで投げるとほかのアイコンにぶつかって跳ね返り、ページの先頭に戻ると元の位置に戻ります。

<p align="center"><a href="docs/board-ja.png?raw=1"><img src="docs/board-ja.png" alt="DeciLatch のデモ画面。Codex の親タスク、Antigravity によるダメージ表示の調査、Claude Code の再現用セーブが 4 列に並ぶ。" width="100%"></a></p>
<p align="center">左の「一振りでなんで2回もダメージが入るの？」には 4 件のサブタスクがあります。再現用セーブは承認済みで、再テストの結果はレビュー待ちです。 <a href="docs/board-ja.png?raw=1">画面を拡大</a></p>

手元の PC でデモを試すには、**Python 3.12** を用意し、リポジトリのルート `DeciLatch` で次のコマンドを実行します。読み取り専用のデモは AI クライアントやアカウントを必要とせず、端末上の実際の会話も読み込みません。

```powershell
python -B board.py --demo
```

ブラウザーで[ローカルデモ](http://127.0.0.1:47632/)が開きます。終了は <kbd>Ctrl</kbd> + <kbd>C</kbd>。

**ローカル版の表示言語。** 右上の地球アイコンから日本語・簡体字中国語・英語のいずれかを選べます。既定の「システムに合わせる」では Windows の表示言語に従い、未対応の言語では英語で表示します。

言語設定は現在のブラウザーの `localStorage` に保存されます。言語を切り替えるとページが再読み込みされ、選択中のプロジェクトと非表示の列はそのまま残ります。ローカル版では Windows のトレイメニューとツールチップの言語も切り替わります。デモの設定は別に保存されます。

### 🎮 二重ヒットの原因を追う

「すべてのプロジェクト」を選び、「すべてのセッション」で **一振りでなんで2回もダメージが入るの？** を検索します。Codex のカードから「⇄ やり取り」で当たり判定、「→ 送信」でダメージ表示を担当する Antigravity のカードに移動できます。ログ上の HP は 100 → 82 → 64 と減っています。

検索欄を空にし、「グループ」で「剣の一振り」を開きます。**リプレイ解析** の 12 フレーム目と 13 フレーム目を比べると、同じ攻撃が同じ敵に当たっています。修正後の残り HP は 82。「ボード」に戻って **再現用のセーブデータを残す** を検索し、「サンプルを見る」で Claude Code が再テスト用にどこでセーブしたか確認してみましょう。

「すべてのプロジェクト」で **その他のログ** を確認してみましょう。「Codex CLI」には「一振りで2体まとめて斬れる？」があります。「サブエージェント」の「剣を振る前後だけ切り出す」は、親セッション「コマ送りでヒットを確認」のサブタスクです。「バックグラウンドログ」には再テストのメモ、「空のファイル」には未記入のテスト記録があります。

### 🧪 大規模言語モデルの実験を追う

「すべてのプロジェクト」で **INT4** を検索します。量子化してもロジットが一致するのはなぜでしょうか。同一プロセスで順序を入れ替えた結果と、別プロセスでの結果を比べます。検索欄を空にし、「グループ」で「実験の実行記録」を開くと、画像評価チームと共通の記録形式を確認できます。

### デモの題材

[8 プロジェクト、40 件の会話](demo.json)はすべて架空です。40 件には Codex CLI とサブエージェントの会話を含みます。バックグラウンドログと空のファイルは別枠の補助記録 2 件です。[日本語版のサンプル](demo.ja.json)で内容を確認できます。ゲームとリプレイ解析はオリジナルの例です。ほかの 6 例は以下の公開 Issue を題材にしています。会話、実験、修正状況はデモ用で、各プロジェクトの公式見解や実績を示すものではありません。「サンプルを見る」を押し、Issue 番号をクリックすると原文を読めます。

| 公開 Issue | デモで調べること |
| --- | --- |
| [Gemma #904](https://github.com/google-deepmind/gemma/issues/904) | NONE と INT4 の実行順を変え、同一プロセス内でのトレースの再利用を調べる。 |
| [Gemma 4 #896](https://github.com/google-deepmind/gemma/issues/896) | 画像の前処理とエンコーダーで 1120 と 280 の設定値を照合する。 |
| [Claude Code #120878](https://github.com/anthropics/claude-code/issues/120878) | 別々のワークツリーにある同名の会話をピン留め、完了状態、グループで区別する。 |
| [Codex #71176](https://github.com/openai/codex/issues/71176) | `/resume` でローカルとクラウドの同名ディレクトリを区別する。 |
| [Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092) | 履歴圧縮後も 2 つの端末からそれぞれの元の出力を参照できるか確かめる。 |
| [Google Gen AI SDK #3618](https://github.com/googleapis/python-genai/issues/3618) | 同じ定義を参照する 2 つのフィールドで、`$ref` に併記した説明が残るか調べる。 |

<a name="roles-ja"></a>

## 役割とその背景

**D / E / C / I** の役割分担は、**RACI** の責任分担マトリクスを参考に、複数の AI エージェントとの共同作業に合わせて決めました。

- **D（決定）** 成果を確認して承認し、いつベースラインを確定するか決めます。
- **E（専門家）** サブタスクを進め、専門知識を生かして成果をまとめます。
- **C（相談先）** 依頼前や作業が行き詰まったときに意見を聞く相手です。
- **I（関係者）** 進捗を追い、スナップショットで経緯を確認します。

> DECI はこのプロジェクト独自の取り決めです。標準の RACI と一対一で対応するものではなく、公式のプロジェクト管理規格でもありません。

<a name="setup-ja"></a>

## 🛠️ 起動と初期設定

DeciLatch は [127.0.0.1:47631](http://127.0.0.1:47631/) でのみ接続を受け付けます。Python の標準ライブラリ、SQLite、ローカルの静的ファイルで動作します。

ローカルモードでは、現在サインインしている Windows ユーザーのクライアント記録から、検索用のインデックスを作成します。クライアントのバージョンによっては、保存形式が異なる場合があります。

**旧バージョンからの移行。** DeciLatch は従来の環境変数 `AI_KANBAN_DATA` とデータフォルダー `AI-Kanban-Data` を自動で認識します。既存の設定とデータベースをそのまま使えます。`ai-kanban` フォルダーにインストール済みの Antigravity 拡張機能も認識します。リポジトリを移動したら、自動起動用ショートカットのリンク先と作業フォルダーを更新してください。

1. **Python 3.12 を用意します。** リポジトリを置いたドライブの直下に `DeciLatch-Data` フォルダーを作成します。別の専用フォルダーを使う場合は、環境変数 `DECILATCH_DATA` にそのパスを設定します。データにアクセスできるユーザーは必要な範囲に絞ってください。
2. **設定ファイルを作成します。** [設定例](config.example.json) をデータフォルダーにコピーし、`config.json` に名前を変更します。下表を参考に各項目を設定してください。
3. **[打开看板.cmd](打开看板.cmd) をダブルクリックします。** ブラウザーでボードが開きます。すでに起動している場合は、実行中のサービスに接続します。

| 設定項目 | 内容 |
| --- | --- |
| `project` / `name` / `aliases` | メインプロジェクトのルートフォルダー、表示名、別名 |
| `worktrees` | 追加の Git ワークツリー |
| `reviews` / `scene_titles` | レビュー表のパス、セッション ID とタイトルの対応表 |
| `ag_project` / `ag_manager` | Antigravity のプロジェクト ID、レビューを取りまとめるセッションの ID |
| `repository_folders`（任意） | リポジトリを格納する親フォルダーの名前の一覧 |
| `scene_prefix`（任意） | 番号付きのシーンを識別するタイトルの接頭辞 |
| `audit_prefix`（任意） | レビュー用セッションを識別する冒頭の文言。空欄にすると識別を無効化 |

設定ファイルとレビュー表はリポジトリの外に保存してください。

<details>
<summary>Windows へのサインイン時に自動起動する</summary>

1. <kbd>Win</kbd> + <kbd>R</kbd> で `shell:startup` を開きます。
2. 現在のユーザーのスタートアップフォルダーにショートカットを 1 つ作成します。
3. 「リンク先」に次のコマンドを入力し、「作業フォルダー」にリポジトリのルートを指定します。`<…>` は実際のパスに置き換えてください。

```text
"<Python のインストール先>\pythonw.exe" -B "<リポジトリの絶対パス>\launch.pyw" --quiet
```

次回のサインインからバックグラウンドで起動します。ブラウザーは自動で開きません。Codex を終了してもボードは動き続けます。

</details>

### Claude Code の自動同期

ローカル版は 30 秒ごとに `%USERPROFILE%\.claude\projects` を確認し、新規作成・更新されたメインセッションとサブエージェントの JSONL ファイルを読み込みます。`CLAUDE_CONFIG_DIR` を設定している場合は、その配下の `projects` が対象です。ブラウザーを閉じても同期は続きます。

- **原文を読む。** サブスクリプションの終了後も、端末に残っている会話は「原文を見る」で読めます。Claude Code の記録は読み取り専用です。Claude CLI やクライアントを起動したり、過去のコマンドを実行したりすることはありません。
- **履歴を補う。** 「ローカル同期」を押すと、デスクトップ版のセッション情報、`history.jsonl`、`claude-mem` に残っている質問と要約も確認します。要約だけが残っている場合、元の返信は復元できません。
- **会話を整理する。** サブエージェントは元のセッションに紐付きます。サブスクリプションのエラーで中断した会話は最初に「再開待ち」に入ります。お気に入り、メモ、関連付け、手動での変更はこの端末のボードにだけ保存されます。

## 🖥️ システムトレイ

実行中は Windows の通知領域に、青紫色のカードが重なったアイコンが表示されます。見当たらない場合は、タスクバーの「∧」を開き、アイコンを時計の横にドラッグしてください。

| 操作 | 動作 |
| --- | --- |
| アイコンにマウスポインターを合わせる | 1 行目は「DeciLatch · すべてのプロジェクト」、2 行目は「進行中」と「レビュー待ち」の件数、3 行目は最後に同期に成功した時刻 |
| ダブルクリック、または右クリック →「ボードを開く」 | ブラウザーでボードを開く |
| 右クリック →「再起動」 | 処理中のリクエストが完了してからバックグラウンドで再起動 |
| 右クリック →「終了」 | サービスとランチャーの両方を終了。次回の自動起動設定は維持 |

トレイの集計は 30 秒ごとに更新されます。画面の絞り込みや非表示にした列の影響は受けません。同期に失敗すると、直近の成功時の値を残し、エラーを表示します。

ブラウザーや Codex を閉じてもボードは停止しません。「終了」で終了した後、すぐに起動し直すには [打开看板.cmd](打开看板.cmd) をダブルクリックします。

<details>
<summary>異常終了時の再起動とログ</summary>

ランチャーは異常終了を検知すると、順に 2 秒、4 秒、8 秒待って再起動を試みます。1 分間安定して動作すると、再試行回数がリセットされます。

データフォルダーの `startup.log` に記録されるのは、異常終了の日時、終了コード、連続失敗回数だけです。デバッグ用に `python -B board.py` を直接実行すると、フォアグラウンドで起動し、トレイアイコンは表示されません。

</details>

## ↔ セッション間のやり取りを確認する

カードには相手のセッションごとに「→ 送信」「← 受信」「⇄ やり取り」（双方向）のいずれかが表示されます。

- マウスポインターを合わせると、送信回数、受信回数、最後にやり取りした日時を確認できます。
- クリックすると、相手のカードに移動します。複数の宛先に送った場合は、宛先ごとに表示されます。
- やり取りがあっても、親子関係、グループ、関連付け、レビューの担当は変わりません。

> [!NOTE]
> 送信済み、または送信キューに登録済みのものを数えます。相手が読んだかどうかや、作業が完了したかどうかは、この数字からは判断できません。

初回のインデックス作成はバックグラウンドで行われます。ローカルに残った送信ツールの応答から送信元・宛先の ID と時刻を読み取り、両方の ID がこの PC のカードに一致するものを表示します。本文に ID が書かれているだけの場合、ツールの応答を識別できない場合、相手のカードがこの PC にない場合は表示されません。この履歴は Git スナップショットに含まれません。

<a name="relations-ja"></a>

## 🗂️ セッションを整理する

左上のプロジェクト名をクリックして、対象を切り替えます。初回は設定したメインプロジェクトが開きます。次回からは前回のプロジェクトと「すべてのセッション」の表示形式が復元されます。

サイドバー、検索、お気に入り、外部への依頼、ボードは選択したプロジェクトに連動します。全体を見るには「すべてのプロジェクト」を選びます。一時フォルダーなど、所属を特定できない記録は「未分類」にまとまります。所属の判定には登録済みのルートフォルダー、ワークツリー、セッションのワークスペースを使います。表示を切り替えても元のセッションは変更されません。

### ボードの見方

「すべてのセッション」では、選択したプロジェクトの Codex、Antigravity、Claude Code のセッションをまとめて確認できます。Codex に引き継いだセッションは 1 件として数えます。バックグラウンドの記録と空ファイルは、それぞれのカテゴリに残ります。

- 既定の「ボード」では、「進行中」などの状態ごとにカードが並びます。「返信済み」は返信を受け取った段階です。完了、レビュー、アーカイブは別々に表示されます。実行中のセッションにはローカルの状態が反映されます。モバイルでは列名をタップして切り替えます。
- 同じ列では、手動で設定した関係を優先してカードをまとめ、グループ間は最近の活動を考慮して並べます。親タスクがサブタスクの前に並びます。状態が異なる場合、親子はそれぞれの状態の列に残ります。
- カードには最新の要約、親タスク名、グループ名、直接の関連先が表示されます。親カードのサブタスク一覧は最初から開いており、進行中とレビュー待ちの項目が優先されます。一覧の項目をクリックすると該当カードに移動します。件数が二重に加算されることはありません。
- カードにマウスポインターを合わせるか、<kbd>Tab</kbd> でフォーカスすると、親タスクとサブタスク、同じグループのメンバー、直接関連するカードが同時に強調されます。列の見出しには該当件数が表示されます。ポインターを外すと元の表示に戻ります。

### カードから移動する

「すべてのセッション」→「ボード」では、以下の操作はすべてシングルクリックです。

| クリックする場所 | 開くもの |
| --- | --- |
| 「↳ 親タスク」のリンクまたは子カードのタイトル | 親カード |
| 親カードのタイトル | サブタスクの管理画面 |
| 「レビュー」 | レビューパネル |
| 「Codex で開く ↗」または「Antigravity で開く ↗」 | 各クライアントの該当セッション |
| 「原文を見る」 | ローカルに保存された会話の原文 |

検索欄の右にある「表示する列」で列ごとに表示を切り替え、「すべて表示」ですべての列を表示できます。設定はブラウザーにプロジェクト単位で保存されます。移動先が非表示の列にある場合は、その列を一時的に表示し、ビューを切り替えると元に戻します。移動先を隠している絞り込み条件は解除されます。

### 親子関係・グループ・関連付け

「セッションを整理」では複数の ID をまとめて貼り付け、一致したセッションを選択できます。「表」ではプロジェクト、記録元、更新日時で並べ替えられます。

| 種類 | 使い方 |
| --- | --- |
| 「サブタスク」 | 最初のカードが親になります。「親に設定」で別のカードを親にできます。子カードの親は 1 つまでです。変更前に元の親子関係を解除してください。親カードのタイトルを押すと、サブタスクを個別または一括でレビューできます。 |
| 「同じグループ」 | 任意のグループ名を付けてセッションをまとめます。 |
| 「関連」 | 最初のセッションと、残りの各セッションをそれぞれ双方向に関連付けます。 |

関係を解除しても元のセッションは残ります。「グループ」で関係ごとに表示し、グループ名をクリックして開閉できます。記録元のページからは「グループを見る」で移動できます。トップページの URL の末尾に `#group=親セッションのID` を付けると、そのグループを直接開けます。

<details>
<summary>プロジェクトをまたいでグループを作る</summary>

1. 現在のプロジェクトでカードを選択し、「選択を整理」→「同じグループ」をクリックします。
2. 「他のプロジェクトからも選択」にチェックを入れ、別のプロジェクト名またはセッション名で検索して追加します。
3. 「グループ全体を表示」をクリックすると、他のプロジェクトのメンバーも表示されます。通常は現在のプロジェクトのメンバーだけが表示されます。

グループ名はプロジェクト間で共有されます。各セッションの所属先は変わりません。

</details>

<details>
<summary>以前のバージョンから関係を移行する</summary>

起動時に旧バージョンの従属関係は「サブタスク」に、協力関係と関連付けは「関連」に自動で統合されます。シーンのレビュー結果がある場合は最新の結果に従い、親タスクで手動でレビューした後はローカルでの判断を優先します。

手動で移行する場合は、サービスを停止してから `python -B migrate.py` を実行します。初回の移行前に、データフォルダー内の `Backups` に SQLite のバックアップが作成されます。繰り返し実行しても関係は重複しません。

</details>

## 連携とチームでの利用

<details>
<summary>🛰️ <strong>Antigravity のデスクトップセッションを開く</strong></summary>

Windows の既定の場所にインストールした Antigravity デスクトップ版と、付属の `sidecar_sdk` を使用します。

1. リポジトリの [decilatch](decilatch) フォルダーを `%USERPROFILE%\.gemini\config\sidecars\decilatch` にコピーします。
2. Antigravity の「自動化」で **DeciLatch** を有効にします。認証情報の入力は不要です。
3. ボードで「Antigravity で開く ↗」をクリックします。Antigravity の一覧ではカードを、表形式ではタイトルをクリックしても開けます。「シーン管理」からはレビューを取りまとめるセッションを直接開けます。

セッションを切り替えても、メッセージは送信されず、タスクも再開されません。サイドバー拡張が応答すると、切り替えを依頼したことがボードに表示されます。タイムアウトした場合はもう一度クリックするか、「原文を見る」で記録を確認してください。コマンドラインの記録には「原文を見る」を使います。

拡張機能は同じ PC のボードから有効期間の短いセッション ID を取得し、`sidecar.ui.toggleConversation` で切り替えます。他の PC の Git スナップショットからは開けません。アップグレード時は拡張機能のファイルを 2 つとも更新してください。「自動化」で無効にした後も原文は閲覧できます。

</details>

<details>
<summary>📨 <strong>外部への依頼とセッションの取り込み</strong></summary>

### セッション ID がまだない場合

対象のプロジェクトに切り替え、「＋ 依頼」をクリックします。タイトル、担当者、D/E、状態、「報告内容」を入力し、「依頼を保存」を押します。後からリンクを追加したり、同じプロジェクトのセッションに紐付けたりできます。

[DECI の役割分担](#roles-ja)をご覧ください。

> [!NOTE]
> 依頼カードはローカルでの管理用です。作成しても、担当者へのメッセージ送信やタスクの実行は行われません。

### JSON または Markdown を取り込む

「外部への依頼」で「一覧を読み込む」を押し、対象プロジェクトを選びます。ファイルの上限は **4 MB** です。

- プロジェクト名は現在のプロジェクトと一致させます。メインプロジェクトでは設定済みの別名とプロジェクトのフォルダー名も使えます。ただし、他のプロジェクト名として登録済みのものは除きます。
- 各項目にプロジェクト名、セッション ID、タイトルが必要です。単一プロジェクトの JSON では、プロジェクト名を最上位にまとめて指定できます。
- プロジェクトが不明な行、所属が矛盾する行、形式の合わない行はスキップされます。タイトルからプロジェクトを推測することはありません。

<details>
<summary>取り込み用の JSON と Markdown の例</summary>

`示例项目` は取り込み先のプロジェクト名に置き換えてください。画面が日本語でも、状態の値と Markdown の列名は下の例のように簡体字中国語で指定します。たとえば `待验收` は「レビュー待ち」と表示されます。

```json
{
  "source": "peer-a",
  "project": "示例项目",
  "sessions": [
    {"id": "s1", "title": "照明の確認", "provider": "Codex", "assignee": "小林", "D": "小王", "E": "小林", "status": "待验收"}
  ]
}
```

JSON 配列や次の Markdown 表を貼り付けることもできます。その場合は、取り込み時に他と重複しない取り込み元の識別子を指定し、次回以降も同じ識別子を使ってください。

```markdown
| 项目 | 会话 ID | 标题 | 承接人 | D | E | 状态 | 回传说明 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 示例项目 | s2 | テクスチャの確認 | 小林 | 小王 | 小林 | 待验收 | スクリーンショットを添付 |
```

</details>

### 取り込んだセッションを引き受ける

メインプロジェクトでは `ext:取り込み元:セッションID`、ほかのプロジェクトではプロジェクト名も反映した ID を使い、まず「引き受け待ち」に入ります。「この端末で引き受ける」を選んだ後は「すべてのセッション」で整理できます。

すでに依頼カードがある場合は、どちらからでも紐付けられます。

- 「引き受け待ち」の項目から「引き受けて既存の依頼カードに紐付ける」を選ぶ
- 依頼カードから「実際のセッションに紐付ける」を選ぶ

依頼カードの担当者、DECI の役割、状態、報告内容、カード間の関係は引き継がれます。両方に親タスクが設定されている場合は、先に競合を解消してください。再度取り込んでもローカルの記録は上書きされません。

</details>

<details>
<summary>📦 <strong>Git スナップショットで共有する</strong></summary>

1. 「外部への依頼」で「スナップショットを書き出す」をクリックし、現在のプロジェクトを選んで「スナップショットを保存」を押します。
2. `snapshots/<この PC の識別子>.json` に保存されます。メイン以外のプロジェクトでは、上書きを防ぐためファイル名の末尾にプロジェクトを識別する文字列が付きます。各 PC は自分のファイルだけを更新します。識別子は初回の書き出し時にローカルに保存されます。
3. 共有する JSON の内容を確認し、そのファイルだけを Git にコミットします。ボードがコミット、プル、プッシュを実行することはありません。

既定の保存先は、このリポジトリ内の `snapshots` です。Git の追跡対象から除外されています。共同作業用の非公開 Git リポジトリで共有するには、ローカルの `config.json` で `snapshot_dir` にそのリポジトリ内の保存先を指定します。

> [!WARNING]
> スナップショットには取り込み元とプロジェクト名に加え、この PC の Codex と Antigravity のメインセッションの ID、タイトル、プラットフォーム、作業状態が含まれます。**タイトルには個人情報や機密情報が含まれる場合があります。** 共有前に必ず確認してください。
>
> 会話本文、報告内容、ローカルパスのフィールド、コマンドラインの記録、レビュー記録、やり取りの履歴、外部依頼カードは書き出されません。

Git でファイルを更新すると、ボードは同じプロジェクトの他の取り込み元を自動で読み込みます。引き受ける前の項目は読み取り専用で、ファイルを取り除くと表示されなくなります。

引き受けや紐付けの結果はローカルにのみ保存されます。以後のスナップショットで受け取った作業状態は別に表示され、ローカルのレビュー結果や DECI の役割には影響しません。

</details>

<a name="privacy-ja"></a>

## 🔒 操作のヒントとプライバシー

| 操作 | 使い方 |
| --- | --- |
| 進捗の更新 | ページが前面にある間は 5 秒ごとに更新。ページに戻ったときはすぐに更新 |
| 「ローカル同期」 | Claude Code のプロジェクトログに加えて、デスクトップの情報や過去の入力、要約も確認 |
| Codex のカード | クリックして対応するセッションを開く |
| <kbd>Ctrl</kbd> + <kbd>K</kbd> | カテゴリを横断してタイトル、ID、サブタスク、操作を検索 |
| 各カテゴリの検索欄 | アーカイブの本文を検索 |
| 「ボード」と「表」 | 表示を切り替えて、目的に合った項目で並べ替え |
| 親カードのサブタスク進捗 | クリックして子カードを展開 |

テーマやカードの開閉状態は、ブラウザーとサイトごとに保存されます。同じブラウザーから同じ URL を使うと設定を引き継げます。

**データフォルダーとそのバックアップは、リポジトリや公開の共有フォルダーに置かないでください。** 会話、メモ、スター、関連付け、タスクのデータは専用のデータフォルダーに保存されます。Git が追跡するのは、許可したコード、サンプル、ドキュメント、テストなどです。

バックアップの前にサービスを停止するか、SQLite のバックアップ API で整合性のあるスナップショットを作成します。完全に復元するためには、元のローカルログ、インデックス、レビューファイルも保管してください。

記録元のアイコンには [Lobe Icons](https://github.com/lobehub/lobe-icons) のカラー SVG（`@lobehub/icons-static-svg` 1.107.0、[MIT ライセンス](icons/LICENSE.txt)）を使用しています。ボードに同梱してローカルから読み込み、6 種類すべてのテーマで元の色を維持します。

<details>
<summary>🧪 <strong>動作確認</strong></summary>

ローカル設定のないクリーンなコピーで、3 言語のデモが実データから分離されていることを確認します。2 番目のコマンドは言語の切り替えと翻訳を検証します。このテストには Node.js が必要です。ボードの起動には不要です。

```powershell
python -B tests/check_demo.py
python -B tests/check_i18n.py
```

<details>
<summary>ローカル環境で統合テストを実行する</summary>

通常のボードを起動してから、リポジトリのルートで次のコマンドを実行してください。既存のアーカイブ、プロジェクトのインデックス、タスク、レビュー記録が必要です。データを変更するテストには、メモリ上のコピーまたは一時データを使います。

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

<a name="license-ja"></a>

## ⚖️ ライセンス

非商用に限りソースコードを利用できる [英語版の原文](LICENSE)（v1.0 草案）と[中国語の参考訳](LICENSE_CN.md)をご覧ください。OSI 認定のオープンソースライセンスではありません。商用利用、企業向け製品への組み込み、受託開発については事前に管理者へ連絡し、書面で許可を得てください。

<p align="center"><a href="#top">↑ 先頭に戻る</a></p>

</details>

<details open>
<summary><strong>简体中文</strong></summary>

<h1 align="center">DeciLatch · 德西拉奇 — 面向多 Agent 的 DECI 治理与基线锁扣看板</h1>

<p align="center">在 Windows 上按项目整理 Codex、Antigravity 和 Claude Code 的会话。</p>

在父任务里逐项或批量验收子任务。**基线锁扣**会保留本机已确认的分工和验收结果，重新导入清单或读取新快照也不会覆盖它们。看板会单独显示快照中的来源状态。

<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=zh#demo"><strong>▶ 在线体验看板</strong></a> &nbsp; / &nbsp; <a href="#demo">看板截图与演示</a> &nbsp; / &nbsp; <a href="#roles">角色分工</a> &nbsp; / &nbsp; <a href="#setup">接入本机</a> &nbsp; / &nbsp; <a href="#relations">会话关系</a> &nbsp; / &nbsp; <a href="#privacy">隐私</a> &nbsp; / &nbsp; <a href="#license">许可</a></p>

<h2 align="center">一剑，两次伤害？</h2>
<p align="center">头上跳了两次 −18，是真扣了两次血，还是多画了一个数字？</p>

<p align="center"><a href="docs/game-zh.mp4?raw=1"><img src="preview.webp" alt="一剑打出两次 −18。看板汇总 Codex、Antigravity 和 Claude Code 会话，展示 DECI 分工和放大的 Windows 托盘提示。" width="100%"></a></p>
<p align="center"><a href="docs/game-zh.mp4?raw=1"><strong>▶ 下载带音效的中文版</strong></a> &nbsp; · &nbsp; MP4 &nbsp; / &nbsp; 1080p &nbsp; / &nbsp; 33 s</p>

<p align="center">顺着联络和分组追查这一剑。第 10 秒起，第 12、13 帧的两次命中各停留 1.8 秒，接着用 2.8 秒并排对照，看看修复结果。后半段看三家会话汇总、DECI 分工和 Windows 托盘提示。</p>

<a name="demo"></a>

## ⚡ 先试一局

**[打开在线演示](https://xinqwq.github.io/DeciLatch/?lang=zh#demo)**　无需安装或登录。按 <kbd>Ctrl</kbd> + <kbd>K</kbd> 搜索公开示例，悬停卡片可高亮相关任务。演示只读，不连接你的本机看板。

官网和在线演示默认使用黑紫色的「纯炭星紫」。六套主题任选，浏览器会记住选择。语言下拉菜单可选跟随系统、简体中文、日语或英语。往下滑，图标会自动从预览上沿掉下来，继续滑就能看它们落出屏幕。也可以抓起一个甩向其他图标。回到页顶，图标会复位。

<p align="center"><a href="docs/board-zh.png?raw=1"><img src="docs/board-zh.png" alt="DeciLatch 四列看板，Codex 父任务已验收 1 个子任务，Antigravity 在核对伤害飘字，Claude Code 留下了复现存档。" width="100%"></a></p>
<p align="center">从左边的「一剑怎么扣了两次血」看起。4 个子任务里，复现存档已验收，复测结果还在等确认。 <a href="docs/board-zh.png?raw=1">放大看板截图</a></p>

想在本机运行演示，装好 **Python 3.12** 后，在仓库根目录 `DeciLatch` 执行以下命令。本地演示只读，无需 AI 账号或客户端，也不会读取你的会话。

```powershell
python -B board.py --demo
```

浏览器会打开[本地演示](http://127.0.0.1:47632/)，用 <kbd>Ctrl</kbd> + <kbd>C</kbd> 停止。

**本机版切换语言。** 点右上角的地球图标，选择简体中文、日语、英语或「跟随系统」。默认跟随 Windows 显示语言，其他语言回退到英语。

当前浏览器用 `localStorage` 记住选择。切换语言会重新加载页面，保留当前项目和已隐藏的列。本机看板还会同步更新 Windows 托盘菜单和提示的语言。演示单独保存设置，不影响本机看板。

### 🎮 沿着一剑查下去

在「全部项目」的「全部会话」中搜索 **一剑怎么扣了两次血**。从 Codex 卡片点「⇄ 往来」看 Antigravity 的命中判定，点「→ 已发」看飘字。两条伤害都进了日志，血量从 100 降到 82，又降到 64。

清空搜索，切到「分组」，展开「单次挥剑」，在 **逐帧回放器** 里对照第 12、13 帧。同一剑、同一只怪，修复后只扣一次血。回到「看板」搜 **留一份能复现的存档**，点「查看示例」读 Claude Code 留下的复测起点。

选「全部项目」，在侧栏找到 **其他记录**。「Codex 命令行」里有「一剑能不能扫到两只怪」。「子代理」里的「只截出剑前后这一小段」归在父会话「逐帧看命中记录」下。「后台记录」可查复测摘要，「空文件」里有一份尚未写入的复测记录。

### 🧪 换成大模型研究

在「全部项目」中搜 **INT4**。为什么量化前后的 logits 完全相同？对照同进程正反两种顺序和独立进程的输出。清空搜索，在「分组」展开「实验运行清单」，看视觉评测项目如何复用同一套记录格式。

### 案例原型

[8 个项目、40 条会话](demo.json)均为虚构示例。命令行和子代理会话计入这 40 条，后台记录和空文件另计 2 条辅助记录。《星芽突围》和逐帧回放器是原创案例。以下 6 组取材于公开议题，模拟对话、实验记录与修复进度均不代表上游结论。点「查看示例」，再点议题编号，就能读到原帖。

| 公开议题 | 看板里的排查任务 |
| --- | --- |
| [Gemma #904](https://github.com/google-deepmind/gemma/issues/904) | 切换 NONE 和 INT4 的先后顺序，排查同一进程里的编译缓存复用。 |
| [Gemma 4 #896](https://github.com/google-deepmind/gemma/issues/896) | 沿图像预处理和视觉编码器核对 1120 与 280 两个长度设置。 |
| [Claude Code #120878](https://github.com/anthropics/claude-code/issues/120878) | 给不同工作树的同名会话做置顶、完成标记和分组原型。 |
| [Codex #71176](https://github.com/openai/codex/issues/71176) | 拆开 `/resume` 的环境筛选和目录筛选，检查云端与本机同名目录。 |
| [Gemini CLI #31092](https://github.com/google-gemini/gemini-cli/issues/31092) | 检查两个终端压缩历史后，旧链接是否仍指向各自的完整输出。 |
| [Google Gen AI SDK #3618](https://github.com/googleapis/python-genai/issues/3618) | 用两个字段复用同一份定义，检查 `$ref` 旁的说明是否丢失。 |

<a name="roles"></a>

## 角色与灵感来源

看板用 **D / E / C / I** 标明分工。灵感源自 **RACI** 职责矩阵，角色定义按多 Agent 协作的需要做了调整。

- **D（决定）** 最终拍板，验收成果并决定何时锁定基线。
- **E（专家）** 执行子任务或提供专业成果。
- **C（询问）** 派发前或任务受阻时，向这个角色征求意见。
- **I（关心）** 跟进进度，通过快照查看变更记录。

> DECI 是本项目的约定，与标准 RACI 角色没有一一对应关系，也不代表官方项目管理规范。

<a name="setup"></a>

## 🛠️ 启动

正式看板仅监听 [127.0.0.1:47631](http://127.0.0.1:47631/)，使用 Python 3.12 标准库、SQLite 和本地静态文件。

> [!IMPORTANT]
> 本机模式会索引当前 Windows 账户的客户端记录。请把配置、数据库和验收文件放在仓库外，限制数据目录的访问权限，避免放进公共共享目录。

**从旧版迁移。** DeciLatch 自动识别旧环境变量 `AI_KANBAN_DATA` 和原数据目录 `AI-Kanban-Data`。沿用原配置和数据库即可。已安装在 `ai-kanban` 目录的 Antigravity 扩展仍可识别。移动仓库后，请将自启快捷方式的目标和起始位置改到新目录。

1. **建数据目录。** 在仓库所在盘的根目录创建 `DeciLatch-Data`。也可以用环境变量 `DECILATCH_DATA` 指定其他专用目录。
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

### Claude Code 如何同步

本机看板在后台每 30 秒检查 `%USERPROFILE%\.claude\projects`，自动读取主会话和子代理新增或修改的 JSONL 文件。设置了 `CLAUDE_CONFIG_DIR` 时，改为读取该目录下的 `projects`。关掉浏览器也会继续同步。

- **读原文。** 只要本机还留着记录，即使订阅已到期，也能点「查看原文」阅读。看板只读 Claude Code 的文件，不调用 Claude CLI，也不会启动客户端或执行旧命令。
- **补历史。** 点「同步本机」还会检查桌面会话信息、`history.jsonl` 和 `claude-mem` 留存的提问与摘要。只有摘要时，无法还原缺失的原始回复。
- **整理。** 子代理自动归到原会话下。订阅中断的会话初始归到「待接续」。星标、备注、关系和手动调整只存到本机看板。

## 🖥️ 系统托盘

在 Windows 任务栏找蓝紫色叠卡图标。如果看不到，点「∧」展开隐藏图标，再把它拖到时钟旁。

| 操作 | 效果 |
| --- | --- |
| 悬停 | 第一行是「DeciLatch · 全部项目」，第二行是「进行中」和「待验收」数量，第三行是上次成功同步时间 |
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

左上角切换项目，选「全部项目」看总览。「全部会话」汇总 Codex、Antigravity 和 Claude Code 的本机会话，已接续到 Codex 的会话只计一次。

默认的「看板」按状态分列，即使没有任务也会显示「进行中」列。手机上点列名切换。「已回复」只表示收到回复，完成、验收和归档另行显示。

| 想做什么 | 怎么操作 |
| --- | --- |
| 找到有关系的卡片 | 悬停或按 <kbd>Tab</kbd> 聚焦，关联卡片会高亮，列头显示数量 |
| 找父卡或子卡 | 在「全部会话 → 看板」点子卡标题或「↳ 父任务 · 定位」。回到父卡后点清单条目可跳回子卡 |
| 管理和验收子任务 | 点父卡的「管理验收」或子卡的「验收」，逐项或批量处理 |
| 打开客户端或读存档 | 点「打开 Codex ↗」或「打开 Antigravity ↗」切换客户端。点「查看原文」阅读 Claude Code 等本机记录 |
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

1. 将仓库里的 [decilatch](decilatch) 目录复制到 `%USERPROFILE%\.gemini\config\sidecars\decilatch`。
2. 在 Antigravity 的「自动化」里启用 **DeciLatch**。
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

**派发只在本机记账**，不会给承接人发消息或执行任务。分工见 [DECI 角色](#roles)。

<details>
<summary>导入 JSON 或 Markdown 清单，先进入「待认领」</summary>

1. 进入「外部派发」，点选目标项目，确定一个稳定、唯一的来源代号。
2. 导入不超过 4 MB 的清单。每条都要有项目、会话 ID 和标题。单项目 JSON 可将项目名放在顶层。
3. 到「待认领」核对新记录。主项目用 `ext:来源:会话ID` 标识导入项，其他项目会按项目生成独立标识，避免同名 ID 冲突。重复导入不会改写本机记录。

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

若两边都有父任务，须先处理冲突。绑定后，派发卡上的承接人、DECI 分工、状态、回传说明和会话关系都会保留。

</details>

</details>

<details>
<summary>📦 <strong>Git 快照</strong></summary>

> [!WARNING]
> 快照中的会话标题和 ID 仍可能包含隐私。请使用合作项目的私有仓库，逐条检查后仅提交准备共享的 JSON。看板不会代你提交、拉取或推送。

1. 在「外部派发」点「导出快照」，选择当前项目。每台机器只写自己的文件，来源代号在首次导出后保存到本机。
2. 通过 Git 更新快照。看板自动读取同一项目的其他来源，未认领条目只读展示，移除文件后不再出现。
3. 需要跟进时在本机认领或绑定。后续快照的来源状态单独显示，不改变本机确认的验收结果和 DECI 分工。

<details>
<summary>快照目录、文件名和导出字段</summary>

- 默认写入看板仓库的 `snapshots/<本机来源>.json`。`snapshots` 目录已加入 Git 忽略规则，其他项目的文件另带项目后缀，避免互相覆盖。
- 在本机 `config.json` 中设置 `snapshot_dir`，可将快照写入合作项目专用的私有 Git 仓库。
- 只导出来源、项目、本机 Codex 和 Antigravity 主会话的 ID、标题、平台和工作状态。排除正文、回传、本机路径字段、命令行、审核记录、联系记录和外部卡。

</details>

</details>

<a name="privacy"></a>

## 🔒 使用与隐私

- **刷新。** 页面在前台时每 5 秒读取一次进度，切回时立即刷新。Claude Code 的后台扫描独立运行，每 30 秒检查一次项目日志。客户端本地数据格式可能随版本变化。
- **存储。** 对话、备注、星标、关系与任务数据保存在独立数据目录中。Git 仅跟踪允许的代码、示例、说明和测试。
- **备份。** 先停止服务或用 SQLite 备份接口取得一致的数据库快照。完整恢复还需原始日志、索引和验收文件。请妥善保管数据目录和备份。

来源图标使用 [Lobe Icons](https://github.com/lobehub/lobe-icons) 的彩色 SVG（`@lobehub/icons-static-svg` 1.107.0，[MIT 许可](icons/LICENSE.txt)）。图标从本机加载，六套主题均保留原色。

<details>
<summary>🧪 <strong>验证</strong></summary>

在没有本机配置的干净副本中，检查三种语言的演示数据和本机数据是否隔离。第二项检查语言选择和翻译，需要 Node.js，运行看板本身无需安装。

```powershell
python -B tests/check_demo.py
python -B tests/check_i18n.py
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

</details>
