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
    classList:{add() {}}, querySelectorAll:() => marks, querySelector:() => ({offsetTop:175}),
    getBoundingClientRect:() => ({left:0, top:0, width:520, height:420})
  };
  vm.runInNewContext(code, {
    innerHeight:960, window, document:{querySelector:() => stage}, matchMedia:() => ({matches:reduced, addEventListener(){}}),
    ResizeObserver:class { observe() {} }, performance:{now:() => now},
    requestAnimationFrame(fn) { frame = fn; return 1; }
  });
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
  return {send, step, heights, scroll, running:() => Boolean(frame), visible:() => marks.filter(m=>!m.style.visibility).length};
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
    if (!reduced) assert(sim.heights().every(y=>y>370 && y<380));
    sim.scroll(420);
    settle();
    const afterHero = sim.heights();
    sim.scroll(820);
    settle();
    if (reduced) assert.deepEqual(sim.heights(),home);
    else assert(sim.heights().every((v,i)=>v>afterHero[i]+390 && v>820+960));
    sim.scroll(420);
    const x = sim.step(16);
    const reentry = sim.heights();
    assert(x.every(Number.isFinite));
    if (!reduced) assert(reentry.every(y=>y<420+960));
    for (let i=0;i<18;i++) sim.step(16);
    if (!reduced) assert(sim.heights().every((v,i)=>v>reentry[i]+20), 'upward scroll must replay gravity');
    settle();
    sim.scroll(100);
    sim.step(16);
    if (!reduced) assert(sim.heights().every(y=>y<300), 're-enter the preview before reaching the top');
    settle();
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

// An uninterrupted upward swipe can arrive with the tiles below the preview.
const swipe = scene(false, [40,130,220,310,400]);
swipe.scroll(200);
for (let i=0;i<220;i++) swipe.step(16);
for (let y=199;y>=147;y--) { swipe.scroll(y); swipe.step(16); }
for (let i=0;i<18;i++) swipe.step(16);
assert(swipe.heights().every(y=>y<340), 'bounce when the preview edge re-enters');
for (let i=0;i<240;i++) swipe.step(16);
assert(swipe.heights().every(y=>y>370 && y<380));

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
console.log('Kinetic icons OK: down and up, paused and continuous swipes, return, replay, cascade, gravity, throw, transfer, wall bounce, rest, cancel and reduced motion');
