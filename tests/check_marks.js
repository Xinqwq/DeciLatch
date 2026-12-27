'use strict';

// Run the real pointer handlers and deterministic frames, including slow displays.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync(require.resolve('../docs/marks.js'), 'utf8');

function scene(reduced = false, positions = [50, 220, 370]) {
  let now = 0, frame;
  const window = {scrollY:0, addEventListener(type, fn) { this[type] = fn; }};
  const marks = positions.map(left => ({
    offsetLeft:left, offsetTop:100, offsetWidth:60, offsetHeight:60, style:{}, classList:{toggle() {}},
    setPointerCapture() {}
  }));
  const stage = {
    classList:{add() {}}, querySelectorAll:() => marks, querySelector:() => ({offsetTop:175,offsetWidth:430,offsetLeft:0}),
    getBoundingClientRect:() => ({left:0, top:-window.scrollY, width:520, height:420})
  };
  const main = {getBoundingClientRect:() => ({bottom:3400-window.scrollY})};
  const document = {documentElement:{scrollHeight:3500}, querySelector:s => s === 'main' ? main : stage};
  const context = {
    innerHeight:960, window, document, matchMedia:() => ({matches:reduced, addEventListener(){}}),
    ResizeObserver:class { observe() {} }, performance:{now:() => now},
    requestAnimationFrame(fn) { frame = fn; return 1; }
  };
  vm.runInNewContext(code, context);
  function resize(h) { context.innerHeight = h; window.resize(); }
  function send(type, x, ms, pointerId = 1) {
    now += ms;
    marks[0]['onpointer' + type]({pointerId, clientX:x, clientY:130, timeStamp:now, isPrimary:true, button:0, type:'pointer'+type});
  }
  function step(ms) {
    now += ms;
    const callback = frame;
    frame = null;
    if (callback) callback(now);
    return marks.map(m => Number.parseFloat(m.style.translate) + m.offsetLeft + 30);
  }
  const heights = () => marks.map(m => parseFloat(m.style.translate.split(' ')[1]) + m.offsetTop + 30);
  function scroll(y) { window.scrollY=y; window.scroll(); }
  return {send, step, heights, scroll, resize, running:() => Boolean(frame), visible:() => marks.filter(m=>!m.style.visibility).length};
}

for (const hz of [30, 60, 120]) {
  const sim = scene();
  assert.equal(sim.visible(),1);
  for (let i=0; i<Math.ceil(hz*.22); i++) sim.step(1000/hz);
  assert.equal(sim.visible(),2);
  assert(sim.heights()[0]>sim.heights()[1]);
  for (let i=0; i<3*hz; i++) sim.step(1000/hz);
  assert.equal(sim.visible(),3);
  assert(!sim.running());
  const ledge = sim.heights()[1];
  sim.send('down',80,0);
  sim.step(1000/hz);
  assert(sim.heights()[1]>ledge && sim.heights()[0]===ledge, 'other icons should drop when one is held');
  sim.send('up',80,0);
  let landed = false, bounced = false;
  for (let i=0; i<4*hz; i++) {
    sim.step(1000/hz);
    if (sim.heights()[0] > 365) landed = true;
    if (landed && sim.heights()[0] < 352) bounced = true;
  }
  assert(bounced && !sim.running(), 'gravity, floor bounce and rest');
  sim.send('down',80,0);
  sim.send('move',130,25);
  sim.send('up',130,5);
  assert(sim.step(1000/hz)[0] > 130);
  let farthest = 0;
  for (let i=0; i<5*hz; i++) {
    const x = sim.step(1000/hz);
    assert(x.every(v => v>=30 && v<=490));
    assert(x[1]-x[0] > 60 && x[2]-x[1] > 60);
    farthest = Math.max(farthest,x[2]);
  }
  const resting = sim.step(0);
  assert(farthest>470 && resting[2]<farthest, 'third icon should bounce off the wall');
  assert(!sim.running() && resting[0]!==80);
}

// Test both directions without a pointer event or an intermediate reset at the top.
for (const reduced of [false, true]) {
  const sim = scene(reduced, [40,130,220,310,400]);
  const settle = () => { for (let i=0;i<360 && sim.running();i++) sim.step(16); assert(!sim.running()); };
  settle();
  const home = sim.heights(), initial = sim.step(0);
  for (let pass=0;pass<2;pass++) {
    sim.scroll(100);
    sim.step(16);
    if (reduced) assert.deepEqual(sim.heights(),home);
    else assert(sim.heights().every((v,i)=>v>home[i]));
    settle();
    if (!reduced) assert(sim.heights().every(y=>y>370 && y<960));
    sim.scroll(420);
    settle();
    const afterHero = sim.heights();
    sim.scroll(820);
    settle();
    if (reduced) assert.deepEqual(sim.heights(),home);
    else assert(sim.heights().every((v,i)=>v>afterHero[i]+390 && v>820+960));
    for (const y of [420,100]) {
      const before = sim.heights();
      sim.scroll(y);
      const peaks = [...before];
      for (let frame=0;frame<360 && sim.running();frame++) {
        sim.step(16);
        sim.heights().forEach((v,i) => {
          if (!frame) assert(Math.abs(v-before[i])<32, 'no teleport on reversal');
          peaks[i] = Math.min(peaks[i],v);
        });
      }
      if (!reduced) {
        assert(peaks.every(v=>v < y + 960), 'rise back into view');
        assert(sim.heights().every((v,i)=>v>peaks[i]+20), 'fall again before reaching the top');
      }
    }
    const landed = sim.heights();
    sim.scroll(60);
    sim.step(32);
    if (reduced) assert.deepEqual(sim.heights(),home);
    else assert(sim.heights().every((v,i)=>v<landed[i]), 'visible icons should lift on another upward gesture');
    settle();
    sim.scroll(0);
    settle();
    assert.deepEqual(sim.heights(),home);
    assert.deepEqual(sim.step(0),initial);
  }
  sim.send('down',70,0);
  sim.send('up',70,0);
  settle();
  assert(sim.heights().every(y=>y<420), 'drag after scrolling should use the original floor');
}

// The same throw must keep its velocity and position when the page starts moving.
for (const hz of [30,60,120]) {
  const still = scene(), scrolling = scene();
  for (const sim of [still,scrolling]) {
    for (let i=0;i<hz*3;i++) sim.step(1000/hz);
    sim.send('down',80,0);
    sim.send('up',110,35);
  }
  for (let i=1;i<=hz/8;i++) {
    scrolling.scroll(i*32);
    assert.deepEqual(scrolling.step(1000/hz), still.step(1000/hz));
    assert.deepEqual(scrolling.heights(), still.heights());
  }
}

// Tap, let the tiles settle, move one, scroll slowly, then reverse at the footer.
const dragged = scene();
const settle = () => { for (let i=0;i<360 && dragged.running();i++) dragged.step(16); assert(!dragged.running()); };
dragged.send('down',80,0);
dragged.send('up',80,0);
settle();
dragged.send('down',80,0);
dragged.send('move',145,40);
dragged.send('up',145,120);
settle();
for (const y of [40,120,140,160,280,820,2540]) {
  const start = dragged.heights()[0];
  dragged.scroll(y);
  assert.equal(dragged.step(16)[0],145);
  assert(Math.abs(dragged.heights()[0]-start)<1, 'fall from the last resting position');
  settle();
  assert(dragged.heights()[0]>start, 'each scroll opens up more room to fall');
  assert(dragged.heights()[2]>dragged.heights()[0], 'stagger departures');
}
dragged.scroll(2700);
dragged.scroll(2540);
assert(!dragged.running(), 'ignore elastic overscroll');
let last = dragged.heights()[0];
for (let y=2538;y>120;y-=8) {
  dragged.scroll(y);
  assert.equal(dragged.step(16)[0],145, 'keep the dragged lane');
  const next = dragged.heights()[0];
  assert(Math.abs(next-last)<32, 'continuous upward swipe');
  last = next;
}
settle();
const beforeResize = dragged.heights();
dragged.resize(720);
assert.deepEqual(dragged.heights(),beforeResize, 'no rescaling live positions on a viewport height change');
settle();

const flick = scene();
flick.send('down',80,0);
flick.send('up',130,22);
assert(flick.step(16)[0] > 130, 'quick flicks may only deliver a final pointerup');

for (const [reduced,event,wait] of [[false,'up',110],[true,'up',4],[false,'cancel',3]]) {
  const sim = scene(reduced);
  sim.send('down',80,0);
  sim.send('move',120,10);
  sim.send(event,120,wait);
  const previous=sim.heights();
  assert.equal(sim.step(16)[0],120);
  if (reduced) {
    assert.deepEqual(sim.heights(),previous);
    assert(!sim.running() && sim.visible()===3);
  } else assert(sim.heights()[0] > previous[0]);
}
console.log('Kinetic icons OK: drag to scroll, footer, reversal, resize, return, replay, cascade, gravity, throw, transfer, wall bounce, rest, cancel and reduced motion');
