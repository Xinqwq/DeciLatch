'use strict';

const copy = {
  try: ['ボードを試す', 'Try the board'],
  film: ['紹介動画', 'Video'],
  roles: ['役割分担', 'Roles'],
  auto: ['システム設定', 'System'],
  agents: ['3 つの AI を、', 'Three AI agents.'],
  board: ['1 枚のボードに。', 'One board.'],
  lead: [
    'Codex、Antigravity、Claude Code の会話をプロジェクト別にまとめ、親タスクで分担を確認し、成果を一つずつ承認できます。',
    'Group Codex, Antigravity and Claude Code sessions by project. Track who owns each fix and review the work from the parent task.'
  ],
  watch: ['動画を見る', 'Watch'],
  demo: ['ボードを試してみよう', 'Explore the board'],
  hint: [
    '8 つの架空のプロジェクトに 40 件の会話。カードを開いたり、カーソルを合わせて関連を調べたり、INT4 を検索したりできます。',
    '8 sample projects, 40 fictional sessions. Open a card, hover to see related work, or search for INT4.'
  ],
  open: ['別のタブで開く', 'Open in a new tab'],
  privacy: [
    '読み取り専用のデモです。ログインは不要です。ローカルのボードに接続したり、実際の会話を読み取ったりすることはありません。',
    'Read-only demo. No sign-in. This page never connects to your local board or reads your conversations.'
  ],
  bug: ['ひと振りで、なぜ 2 回ダメージが入る？', 'One swing. Two hits?'],
  story: [
    '剣を一度振ると「−18」が二つ。判定が二重なのか、表示だけなのか。3 つの会話をたどって修正を確認します。',
    'A single sword swing shows −18 twice. Did the hit register twice, or did the game draw the number twice? Follow three sessions from bug report to sign-off.'
  ],
  merge: ['3 つの AI で一つの不具合を追う', 'Three agents trace the same bug'],
  review: ['DECI の役割と親タスクでの承認', 'DECI roles and parent-task review'],
  tray: ['Windows のトレイで進捗を確認', 'Check progress in the Windows tray'],
  inspiration: ['役割とその背景', 'Roles and inspiration'],
  origin: [
    'D / E / C / I の役割分担は、RACI の責任分担マトリクスを参考に、複数の AI エージェントとの共同作業に合わせて決めました。',
    'The RACI responsibility matrix inspired the D / E / C / I roles. We adapted them for work across multiple AI agents.'
  ],
  d: ['決定・管理', 'Decision / Control'],
  decide: ['成果物を検収し、ベースラインをいつ確定するかを決めます。', 'Makes the final call, accepts the work and decides when to lock the baseline.'],
  e: ['専門家', 'Expert'],
  expert: ['サブタスクを担当し、専門知識を生かした成果物を提供します。', 'Carries out subtasks or contributes specialist work.'],
  c: ['相談先', 'Consulted'],
  consult: ['依頼の前や作業が行き詰まったときに意見を求める相手です。', 'Offers advice before an assignment or when work stalls.'],
  i: ['関係者', 'Interested'],
  interest: ['進捗を追い、スナップショットで経緯を確認します。', 'Follows progress and checks the history in snapshots.'],
  baseline: [
    'リストを再度取り込んだり、新しいスナップショットを読み込んだりしても、ローカルで確定した役割とレビュー結果は保持されます。',
    'Baseline protection keeps local role assignments and review decisions intact when you reimport a list or load a newer snapshot.'
  ],
  caveat: [
    'DECI はこのプロジェクト独自の取り決めです。標準の RACI と一対一で対応するものではなく、公式のプロジェクト管理規格でもありません。',
    'DECI is specific to this project. Its roles do not map directly to RACI. It is not an official project management standard.'
  ],
  license: ['非商用ソースアベイラブルライセンス', 'Non-commercial source-available license']
};

const picker = document.querySelector('#lang');
const frame = document.querySelector('#preview');
const video = document.querySelector('video');
const labels = document.querySelectorAll('[data-i]');
const supported = ['auto', 'zh', 'ja', 'en'];
const key = 'decilatch.demo.language';
const defaultTitle = document.title;
for (const node of labels) copy[node.dataset.i][2] = node.textContent;

function setLanguage(pref) {
  const system = navigator.language.split('-')[0].toLowerCase();
  const lang = pref === 'auto' ? (['zh', 'ja'].includes(system) ? system : 'en') : pref;
  const column = ['ja', 'en', 'zh'].indexOf(lang);
  picker.value = pref;
  document.documentElement.lang = lang === 'zh' ? 'zh-CN' : lang;
  document.title = lang === 'zh' ? defaultTitle : 'DeciLatch · ' + copy.agents[column] + ' ' + copy.board[column];
  for (const node of labels) node.textContent = copy[node.dataset.i][column];
  frame.title = 'DeciLatch · ' + copy.demo[column];
  const board = 'demo/?lang=' + pref;
  document.querySelector('#pop').href = board;
  frame.contentWindow.location.replace(new URL(board, location.href));
  video.setAttribute('aria-label', copy.bug[column]);
  video.poster = 'poster-' + lang + '.jpg';
  video.src = 'game-' + lang + '.mp4';
}

function changeLanguage(pref) {
  if (!supported.includes(pref)) return;
  try { localStorage.setItem(key, pref); } catch {}
  const url = new URL(location.href);
  url.searchParams.set('lang', pref);
  history.replaceState(null, '', url);
  setLanguage(pref);
}

picker.onchange = () => changeLanguage(picker.value);
window.addEventListener('message', e => {
  if (e.origin === location.origin && e.source === frame.contentWindow && e.data?.type === 'decilatch-language')
    changeLanguage(e.data.lang);
});
let pref = new URLSearchParams(location.search).get('lang');
if (!supported.includes(pref)) {
  try { pref = localStorage.getItem(key); } catch {}
}
setLanguage(supported.includes(pref) ? pref : 'auto');

document.querySelector('#play').onclick = () => video.play().catch(() => video.focus());
for (const button of document.querySelectorAll('[data-time]')) {
  button.onclick = () => {
    video.currentTime = Number(button.dataset.time);
    video.play().catch(() => video.focus());
  };
}
