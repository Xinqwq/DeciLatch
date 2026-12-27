import {SidecarApp} from 'sidecar_sdk';

const board = 'http://127.0.0.1:47631';
const app = new SidecarApp();
app.page('/', () => `<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<title>DeciLatch · 德西拉奇</title>
<style>body{color-scheme:light dark;color:CanvasText;font:14px system-ui;margin:1.5rem}</style>
<p id="state">正在连接本机看板…</p>
<script src="/preload.js"></script>
<script>
async function listen(){
  const state = document.getElementById('state');
  let ack;
  while (true) {
    try {
      const response = await sidecar.fetch('/next', {method:'POST', body:JSON.stringify({ack})});
      const next = await response.json();
      if (!response.ok || !next.connected) throw Error();
      state.textContent = '已连接本机 DeciLatch 看板，可从卡片打开 Antigravity 会话。';
      if (next.id && next.expires > Date.now() && /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(next.id)) {
        sidecar.ui.toggleConversation(next.id, {openSidePanel:false});
        ack = next.request;
      }
    } catch {
      state.textContent = '等待本机 DeciLatch 看板连接…';
      await new Promise(done => setTimeout(done, 3000));
    }
  }
}
listen();
</script></html>`);

app.api('/next', async ({ack}) => {
  try {
    const reply = await fetch(board+'/ag-next', {
      method:'POST', redirect:'error', signal:AbortSignal.timeout(24000),
      headers:{'Origin':board, 'X-Board':'local', 'Content-Type':'application/json'},
      body:JSON.stringify({ack})
    });
    if (reply.ok) return await reply.json();
  } catch {}
  return {connected:false};
});
app.run();
