'use strict';

const copy = {
  try: ['ボードを試す', 'Try the board'],
  film: ['紹介動画', 'Video'],
  roles: ['DECI の役割', 'DECI roles'],
  auto: ['システム', 'System'],
  search: ['デモ内検索', 'Search demo'],
  porcelain: ['白磁', 'Porcelain'],
  celadon: ['汝窯の青磁', 'Celadon'],
  cinnabar: ['和紙と朱色', 'Paper and cinnabar'],
  sage: ['深緑', 'Forest'],
  violet: ['炭黒と藤色', 'Carbon Violet'],
  gold: ['黒曜石と金', 'Obsidian gold'],
  sixCards: ['3 つの AI の会話カードを 2 枚ずつ表示', 'Three agents, two cards each'],
  frames: ['12・13 フレーム目のヒットを確認', 'Check the hits in frames 12 and 13'],
  compare: ['2 コマを並べて修正後の HP を確認', 'Compare the frames and check HP after the fix'],
  agents: ['3 つの AI の', 'One board'],
  progress: ['進捗を', 'for all your'],
  board: ['1 枚のボードで。', 'AI agents.'],
  start: ['デモを開く', 'Open demo'],
  guide: ['セットアップ', 'Set up locally'],
  lead: [
    'Codex・Antigravity・Claude Code の会話をプロジェクト別に整理。DECI で担当者と承認者を示し、親タスクで成果を 1 件ずつ確認できます。',
    'Group Codex, Antigravity and Claude Code sessions by project. Use DECI to see who does the work and who approves it. Review each subtask under its parent.'
  ],
  watch: ['動画を見る', 'Watch clip'],
  demo: ['バグを追ってみる', 'Trace a bug'],
  hint: [
    'カード左上には AI、進捗、プロジェクト名が並びます。「アクションゲーム開発」の「一振りでなんで2回もダメージが入るの？」で「⇄ やり取り」を押すと判定記録へ、「サンプルを見る」で会話を読めます。量子化の実験は「INT4」で検索できます。',
    'Each card shows the agent, status and project name at the top left. In the Action Game Dev project, find “Why did one swing deal damage twice?” Select “⇄ Both ways” to trace the hits or “View example” to read the conversation. Search for INT4 to explore a quantization experiment.'
  ],
  open: ['別のタブで開く', 'Open in a new tab'],
  privacy: [
    '8 つのプロジェクトに架空の会話 40 件と補助記録 2 件。ログイン不要の読み取り専用デモです。ローカルのボードには接続しません。',
    '8 sample projects, 40 fictional sessions and 2 extra records. This read-only demo requires no sign-in and never connects to your local board.'
  ],
  bug: ['ひと振りで、なぜ 2 回ダメージが入る？', 'One swing. Two hits?'],
  story: [
    '剣を一度振ると「−18」が二つ。敵の HP が 2 回減ったのか、表示だけが重複したのか。',
    'One swing, two −18s. Did the enemy take damage twice, or did the game draw the same number twice?'
  ],
  merge: ['セーブデータ、ヒットログ、リプレイを照合', 'Check the save, hit log and replay together'],
  review: ['DECI の役割と親タスクでの承認', 'DECI roles and parent-task review'],
  tray: ['Windows のトレイで進捗を確認', 'Check progress in the Windows tray'],
  why: ['なぜ分担するの？', 'Why work together?'],
  whyStory: [
    '2 つ目の「−18」を隠しても、敵の残り HP は 64 のままかもしれません。「剣の一振り」グループには「アクションゲーム開発」と「リプレイ解析」の関連する会話が集まります。リプレイとログを見比べれば、実際に何回ダメージが入ったか分かります。',
    'Hide the second −18 and the enemy might still have only 64 HP left. The Single swing group brings together sessions from Action Game Dev and Frame Inspector so you can match the replay to the log and count the actual hits.'
  ],
  traceTitle: ['ロードしてすぐに再現', 'Replay the first swing'],
  traceWork: [
    '扉の手前でセーブし、木の剣も敵の位置もそのままに。リプレイは剣を振る前後を 0.5 秒ずつ残して切り出し、すぐに見返せるようにします。',
    'Save just outside the door with the same wooden sword and enemy position. Trim the replay to the swing with half a second on either side.'
  ],
  testTitle: ['再テスト後の残り HP は 82', '82 HP left on the retest'],
  testWork: [
    '修正前は 12・13 フレーム目で HP が 18 ずつ減りました。修正後に同じセーブデータで試すと、12 フレーム目で 82 に減り、次のコマでも 82 のままです。',
    'Check HP frame by frame. Before the fix, frames 12 and 13 each cost 18 HP. Retest with the same save and HP drops to 82 on frame 12, then stays there.'
  ],
  replayTitle: ['「−18」が二つ出た理由', 'Why two damage popups?'],
  replayWork: [
    'ログにもダメージの記録が 2 件ありました。剣が 2 フレーム続けて敵に触れても、一振りにつき同じ敵へのヒットは 1 回だけに修正します。',
    'The log shows two hits because the sword touched the enemy for two frames. Update hit detection to count each enemy only once per swing.'
  ],
  hitl: ['HITL · 人と AI の協調学習', 'HITL · Human-in-the-Loop Learning'],
  grouping: ['いつもの分け方で', 'Group sessions your way'],
  feedback: [
    'グループを確定したり修正したりすると、次の振り分けに反映されます。判断が難しい会話は「確認待ち」に残し、候補を最大 3 件表示します。手動で決めたグループは変わりません。',
    'DeciLatch uses your choices and corrections to group similar sessions. When the match is unclear, it offers up to three suggestions under “Needs input”. Your manual assignments stay put.'
  ],
  localOnly: ['端末内で分類', 'On-device grouping'],
  noKey: ['API キー不要', 'No API key'],
  noTokens: ['LLM トークン消費なし', 'No LLM tokens'],
  how: ['どうやって学習するの？', 'How does it learn?'],
  method: [
    'TF-IDF とコサイン類似度を使い、タイトルや冒頭と直近の質問を、確定済みの会話と照合します。グループ名、プロジェクト、作業フォルダ、過去の修正も考慮します。自動判定の結果は、確認するまで学習例に使いません。',
    'DeciLatch compares each session’s title and its first and latest prompts with examples you confirmed, using TF-IDF and cosine similarity. Group names, projects, working folders and corrections also affect the ranking. Only confirmed choices become examples.'
  ],
  example: ['グループ分けを試す', 'Try grouping a session'],
  reset: ['リセット', 'Reset'],
  dropHint: ['カードをドラッグするか、グループ名を選んでください。', 'Drag the card to a group or select a group below.'],
  firstCase: ['一振りなのに「−18」が 2 回出るのはなぜ？', 'One swing. Why does −18 pop up twice?'],
  hits: ['当たり判定', 'Hit detection'],
  popups: ['ダメージ表示', 'Damage popups'],
  nextCase: ['似た会話のグループ候補', 'Suggested groups for similar sessions'],
  claudeCase: ['ロード後の最初の一振りでも「−18」が 2 回出る？', 'Does −18 pop up twice on the first swing after loading a save?'],
  followCase: ['大剣でも一振りで「−18」が 2 回出ます。', 'Even with the greatsword, −18 pops up twice per swing.'],
  pending: ['確認待ち', 'Needs input'],
  inspiration: ['役割とその背景', 'Roles and inspiration'],
  origin: [
    'D / E / C / I の役割分担は、RACI の責任分担マトリクスを参考に、複数の AI エージェントとの共同作業に合わせて決めました。',
    'The RACI responsibility matrix inspired the D / E / C / I roles. We adapted them for work across multiple AI agents.'
  ],
  d: ['決定', 'Decision'],
  decide: ['タスクを承認するか判断し、差し戻す場合は理由を伝えます。', 'Decides whether to approve the work and explains any changes needed.'],
  e: ['専門家', 'Expert'],
  expert: ['サブタスクを進め、専門知識を生かして成果をまとめます。', 'Completes subtasks or contributes specialist expertise.'],
  c: ['相談先', 'Consulted'],
  consult: ['依頼前や作業が行き詰まったときに意見を聞く相手です。', 'Advises before an assignment or when work stalls.'],
  i: ['関係者', 'Interested'],
  interest: ['進捗を追い、スナップショットで経緯を確認します。', 'Tracks progress and reviews snapshot history.'],
  retention: [
    'リストを再度取り込んだり、新しいスナップショットを読み込んだりしても、この端末で確定した役割分担と承認結果は上書きされません。',
    'When you reimport a list or load a new snapshot, the board keeps the role assignments and review decisions you confirmed locally.'
  ],
  license: ['非商用ソースアベイラブルライセンス', 'Non-commercial source-available license']
};

if ('IntersectionObserver' in window) {
  const roles = new IntersectionObserver(entries => {
    for (const entry of entries) entry.target.classList.toggle('in-view', entry.isIntersecting);
  }, { threshold: .25 });
  document.querySelectorAll('.legend>span, #roles dt').forEach(role => roles.observe(role));
}

const picker = document.querySelector('#lang');
const langChoices = document.querySelector('#langChoices');
const languages = [...langChoices.children];
const frame = document.querySelector('#preview');
const video = document.querySelector('video');
const labels = document.querySelectorAll('[data-i]');
const supported = ['auto', 'zh', 'ja', 'en'];
const key = 'decilatch.demo.language';
const defaultTitle = document.title;
for (const node of labels) copy[node.dataset.i][2] = node.textContent;

let column;
function setLanguage(pref) {
  const system = navigator.language.split('-')[0].toLowerCase();
  const lang = pref === 'auto' ? (['zh', 'ja'].includes(system) ? system : 'en') : pref;
  column = ['ja', 'en', 'zh'].indexOf(lang);
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang;
  document.title = lang === 'zh' ? defaultTitle : 'DeciLatch · ' + [copy.agents, copy.progress, copy.board].map(row => row[column]).join(lang === 'ja' ? '' : ' ');
  for (const node of labels) node.textContent = copy[node.dataset.i][column];
  picker.value = pref;
  picker.dataset.code = (pref === 'auto' ? ['自動', 'Auto', '自动'] : ['日', 'EN', '中'])[column];
  for (const choice of languages) choice.setAttribute('aria-selected', choice.value === pref);
  const current = languages.find(choice => choice.value === pref).textContent;
  picker.querySelector('span').textContent = current;
  picker.setAttribute('aria-label', ['言語', 'Language', '语言'][column] + ' · ' + current);
  for (const id of ['wide', 'narrow']) document.querySelector('#' + id).src = id + '-' + lang + '.webp?v=12';
  document.querySelector('#guide').href = 'https://github.com/Xinqwq/DeciLatch' +
    (lang === 'zh' ? '' : '/blob/main/i18n/README.' + lang + '.md') + '#setup';
  for (const swatch of document.querySelectorAll('.swatch')) swatch.title = swatch.textContent;
  frame.title = 'DeciLatch · ' + copy.demo[column];
  const board = 'demo/?lang=' + pref + '&v=12';
  document.querySelector('#pop').href = board;
  frame.contentWindow.location.replace(new URL(board, location.href));
  video.setAttribute('aria-label', copy.bug[column]);
  video.poster = 'poster-' + lang + '.jpg?v=13';
  video.src = 'game-' + lang + '.mp4?v=13';
}

function changeLanguage(pref) {
  if (!supported.includes(pref)) return;
  try { localStorage.setItem(key, pref); } catch {}
  const url = new URL(location.href);
  url.searchParams.set('lang', pref);
  history.replaceState(null, '', url);
  setLanguage(pref);
}

function showLanguages(open) {
  langChoices.hidden = !open;
  picker.setAttribute('aria-expanded', open);
  if (open) languages.find(choice => choice.value === picker.value).focus();
}
picker.onclick = () => showLanguages(langChoices.hidden);
for (const choice of languages) choice.onclick = () => {
  showLanguages(false);
  picker.focus();
  if (choice.value !== picker.value) changeLanguage(choice.value);
};
picker.parentElement.onkeydown = e => {
  if (e.key === 'Escape' && !langChoices.hidden) {
    e.preventDefault();
    showLanguages(false);
    picker.focus();
  } else if (['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) {
    e.preventDefault();
    if (langChoices.hidden) return showLanguages(true);
    const step = e.key === 'ArrowUp' ? -1 : 1;
    const next = (languages.indexOf(e.target) + step + languages.length) % languages.length;
    languages[e.key === 'Home' ? 0 : e.key === 'End' ? languages.length - 1 : next].focus();
  }
};
for (const name of ['pointerdown', 'focusin']) window.addEventListener(name, e => {
  if (!langChoices.hidden && !picker.parentElement.contains(e.target)) showLanguages(false);
});
window.addEventListener('blur', () => showLanguages(false));
window.addEventListener('message', e => {
  if (e.origin === location.origin && e.source === frame.contentWindow && e.data?.type === 'decilatch-language')
    changeLanguage(e.data.lang);
});
let pref = new URLSearchParams(location.search).get('lang');
if (!supported.includes(pref)) {
  try { pref = localStorage.getItem(key); } catch {}
}
setLanguage(supported.includes(pref) ? pref : 'auto');

// Fictional sessions illustrate both choices without reading a board.
function groupingExample(section) {
  const card = section.querySelector('.sample-card');
  const groups = [...section.querySelectorAll('.bucket')];
  const results = section.querySelectorAll('output');
  const reset = section.querySelector('.sample-reset');
  function choose(group) {
    for (const button of groups) button.setAttribute('aria-pressed', button === group);
    const label = group ? group.querySelector('strong').dataset.i : 'pending';
    for (const result of results) {
      result.dataset.i = label;
      result.textContent = copy[label][column];
      if (group && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        result.animate([{opacity: 0, translate: '0 6px'}, {opacity: 1, translate: 'none'}], {duration: 220});
      }
    }
  }
  for (const group of groups) group.onclick = () => choose(group);
  reset.onclick = () => choose(null);

  let drag;
  function over(e) {
    return groups.find(button => {
      const r = button.getBoundingClientRect();
      return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
    });
  }
  function finish(e) {
    if (!drag || (e?.pointerId != null && e.pointerId !== drag.pointerId)) return;
    const target = e?.type === 'pointerup' && over(e);
    const {pointerId} = drag;
    drag = null;
    if (card.hasPointerCapture(pointerId)) card.releasePointerCapture(pointerId);
    card.classList.remove('dragging');
    card.style.translate = '';
    for (const group of groups) group.classList.remove('receiving');
    if (target) choose(target);
  }
  card.onpointerdown = e => {
    if (drag || !e.isPrimary || e.button !== 0) return;
    drag = e;
    card.setPointerCapture(e.pointerId);
    card.classList.add('dragging');
  };
  card.onpointermove = e => {
    if (e.pointerId !== drag?.pointerId) return;
    card.style.translate = (e.clientX - drag.clientX) + 'px ' + (e.clientY - drag.clientY) + 'px';
    const target = over(e);
    for (const group of groups) group.classList.toggle('receiving', group === target);
  };
  card.onpointerup = card.onpointercancel = card.onlostpointercapture = finish;
  window.addEventListener('blur', finish);
  window.addEventListener('keydown', e => { if (e.key === 'Escape') finish(); });
}
window.addEventListener('DOMContentLoaded', () => groupingExample(document.querySelector('#hitl')));

document.querySelector('#play').onclick = () => video.play().catch(() => video.focus());
for (const button of document.querySelectorAll('[data-time]')) {
  button.onclick = () => {
    video.currentTime = Number(button.dataset.time);
    video.play().catch(() => video.focus());
  };
}
