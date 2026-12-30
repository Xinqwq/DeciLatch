<a name="top"></a>
<p align="center"><a href="../README.md">简体中文</a> &nbsp; · &nbsp; <strong>● 日本語</strong> &nbsp; · &nbsp; <a href="README.en.md">English</a></p>

<p align="center"><img src="../docs/banner.svg" width="100%" alt=""></p>

<h1 align="center">DeciLatch · 德西拉奇</h1>

<p align="center">Codex、Antigravity、Claude Code の会話を手元のボードにまとめ、プロジェクトごとに検索、作業の割り振り、成果の確認ができます。</p>

<p align="center"><a href="../LICENSE"><img src="../docs/badges.svg" width="580" alt="Windows · Python 3.12 · SQLite · Non-commercial"></a></p>
<p align="center"><a href="https://xinqwq.github.io/DeciLatch/?lang=ja#demo"><strong>デモを試す</strong></a> &nbsp; · &nbsp; <a href="#setup">セットアップ</a> &nbsp; · &nbsp; <a href="#privacy">データとプライバシー</a></p>

https://github.com/user-attachments/assets/98466beb-9e8d-422f-ad0b-a9fac55b0ff2

<a name="demo"></a>

## ボードの例

オンラインデモでは「アクションゲーム開発」や「Gemma 量子化実験」などの[架空のデータ](../demo.ja.json)を使います。ログインは不要で、手元の会話は読み込みません。

<p align="center"><a href="../docs/board-ja.png?raw=1"><img src="../docs/board-ja.png" alt="アクションゲーム開発のボード。3 つのエージェントの会話とサブタスクの承認状況を状態別に表示。" width="100%"></a></p>

<a name="relations"></a>

## 会話を整理する

- **発言を探す**　<kbd>Ctrl</kbd> + <kbd>K</kbd> で 3 つのエージェントの会話をまとめて検索できます。「自分の発言のみ」とプロジェクト、記録元、グループ、状態、発言日を組み合わせて絞り込み、検索結果から該当箇所と前後の会話を確認できます。
- **つながりを見る**　カードにポインターを合わせると、別の列にある関連カードも強調されます。サブタスクは親タスクで承認できます。プロジェクトをまたいでグループにまとめたり、参考にしたい会話同士を関連付けたりできます。
- **まとめて整理する**　「グループ」で「手動」を選び、カードの 6 点ハンドルをドラッグして別のグループへ移します。<kbd>Ctrl</kbd> を押しながらドラッグすると両方に残ります。複数のカードを選べば移動、非表示、復元を一括で行えます。

<a name="hitl"></a>

### HITL · 人の判断を取り入れた学習

確定したグループ分けを参考に、新しい会話を自動で振り分けます。判断が難しいものは確認待ちに残し、手動で決めたグループは変更しません。分類は端末内で完結し、API キーも大規模言語モデルのトークンも不要です。[ドラッグでグループ分けを試す](https://xinqwq.github.io/DeciLatch/?lang=ja#hitl)

<a name="roles"></a>

### DECI の役割分担

**RACI** の責任分担マトリクスを参考にしています。**D（決定）** が承認の可否を判断し、**E（専門家）** が作業を担当します。**C（相談先）** は必要に応じて助言し、**I（関係者）** は進捗を確認します。

<a name="setup"></a>

## Windows で使う

**Python 3.12** をインストールし、このリポジトリをダウンロードして展開します。Python 標準ライブラリと SQLite を使うため、追加パッケージは不要です。

1. 初回はリポジトリ内に `.local/data/` を作成し、[config.example.json](../config.example.json) を `.local/data/config.json` としてコピーします。既存の設定がある場合はそのまま使ってください。
2. `project` にプロジェクトのルートディレクトリ、`name` に表示名を指定します。別名やレビュー用ファイルがない場合は `aliases` を `[]`、`reviews` を `""` にします。
3. [打开看板.cmd](../打开看板.cmd) をダブルクリックすると[ローカルボード](http://127.0.0.1:47631/)が開きます。ブラウザーを閉じてもタスクトレイで同期が続きます。

個人の会話を読み込まずに[ローカルデモ](http://127.0.0.1:47632/)を試すには、リポジトリのルートで `python -B board.py --demo` を実行します。

<details>
<summary>サインイン時の自動起動とタスクトレイ</summary>

<kbd>Win</kbd> + <kbd>R</kbd> で `shell:startup` を開き、ショートカットを作成します。次の 2 か所を実際のパスに置き換え、作業フォルダーにリポジトリのルートを指定します。

```text
"<Python のフォルダー>\pythonw.exe" -B "<リポジトリのフォルダー>\launch.pyw" --quiet
```

トレイアイコンにポインターを合わせると、進行中とレビュー待ちの件数、最終同期時刻が表示されます。ダブルクリックでボードを開き、右クリックで再起動や終了を選べます。

</details>

<details>
<summary>クライアントとの連携と全文検索</summary>

- Codex と Antigravity はメインセッションを同期します。カードから Antigravity デスクトップ版を開くには、[decilatch](../decilatch) を `%USERPROFILE%\.gemini\config\sidecars\decilatch` にコピーし、「自動化」で DeciLatch を有効にします。
- Claude Code のメインセッションとサブエージェントは `%USERPROFILE%\.claude\projects` から読み取ります。`CLAUDE_CONFIG_DIR` が設定されている場合はその下の `projects` を使います。保存済みのログは Claude Code を起動せずに読めます。
- 全文検索の対象は、この端末で読み取れるメッセージです。初回のインデックス作成には時間がかかりますが、以降はバックグラウンドで差分を更新します。「すべてのプロジェクト」で横断検索できます。語句をスペースで区切ると、すべての語句を含む発言が見つかります。

</details>

<details>
<summary>外部への依頼、取り込み、Git スナップショット</summary>

プロジェクトを選ぶと、セッション ID がなくても依頼カードを作れます。後から同じプロジェクトの Codex または Antigravity のメインセッションや、引き受け待ちの会話に紐付けられます。カードを作成しても相手にメッセージは送信されません。

JSON や Markdown を取り込むときは取り込み元の識別子を指定します。対象プロジェクトに一致する項目だけが「引き受け待ち」に入ります。`示例项目` は実際のプロジェクト名に置き換えます。日本語表示でも状態の値と Markdown の列名には簡体字中国語を使います。

```json
{
  "source": "peer-a",
  "project": "示例项目",
  "sessions": [
    {"id": "s1", "title": "照明の確認", "provider": "Codex", "assignee": "小林", "D": "小王", "E": "小林", "status": "待验收"}
  ]
}
```

各端末は自分のスナップショットを既定で `snapshots/` に書き出します。共同作業用の非公開リポジトリは `snapshot_dir` で指定できます。ほかの端末のスナップショットはプロジェクトごとに読み取り専用で表示され、自動でコミットやプッシュは行いません。再取り込みや更新後も手元で確定した役割と承認結果は残ります。

</details>

<a name="privacy"></a>

## データとプライバシー

> [!IMPORTANT]
> ローカル版は現在の Windows アカウントのクライアント記録を索引に登録します。プロジェクトの選択で変わるのは表示範囲だけです。検索用の `message-search.sqlite3` には会話の本文が入ります。データフォルダーや作業フォルダー全体の ZIP は共有しないでください。

- **共有する前に**　コミット済みのソースは `git archive` で書き出せます。非表示やアーカイブ済みの会話もスナップショットに含まれることがあるため、プロジェクト名、タイトル、ID を確認してください。
- **削除する前に**　非表示なら操作履歴から元に戻せます。クライアント側のアーカイブ状態も変わりません。完全削除は取り消せず、Claude Code の元のログも削除される場合があります。
- **更新する前に**　タスクトレイから終了し、データフォルダー、元のログ、レビュー用ファイルをバックアップしてください。`git clean -fdx` は Git の管理対象外の `.local/` と `snapshots/` も削除します。

<details>
<summary>旧バージョンからの移行</summary>

既定のデータフォルダーは `.local/data/` です。環境変数は `DECILATCH_DATA` が旧変数 `AI_KANBAN_DATA` より優先されます。ドライブ直下の `DeciLatch-Data` と `AI-Kanban-Data` も確認します。移行時はサービスを終了し、データフォルダー全体を空の移行先に移してパスを更新します。

会話の関係は起動時に自動で移行します。サービスを停止して `python -B migrate.py` を実行することもできます。初回の移行前にデータフォルダー内の `Backups` にデータベースのバックアップを作成します。

</details>

<a name="license"></a>

## ライセンス

[非商用ソース利用許諾](../LICENSE)（v1.0 草案）により、商用利用には事前の書面による許可が必要です。OSI 認定のオープンソースライセンスではありません。[中国語の要約](../README.md#license)もあります。エージェントのアイコンは [Lobe Icons](https://github.com/lobehub/lobe-icons)（[MIT ライセンス](../icons/LICENSE.txt)）を使用しています。
