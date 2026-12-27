'use strict';

// Run the real pointer handlers and deterministic frames, including slow displays.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const code = fs.readFileSync(require.resolve('../docs/marks.js'), 'utf8');

function scene(reduced = false) {
  let now = 0, frame;
  const marks = [50, 220, 370].map(left => ({
    offsetLeft:left, offsetTop:100, offsetWidth:60, offsetHeight:60, style:{},
    setPointerCapture() {}
  }));
  const stage = {
    classList:{add() {}}, querySelectorAll:() => marks, querySelector:() => ({offsetTop:175}),
    getBoundingClientRect:() => ({left:0, top:0, width:520, height:420})
  };
  vm.runInNewContext(code, {
    innerHeight:960, window:{addEventListener(){}}, document:{querySelector:() => stage}, matchMedia:() => ({matches:reduced, addEventListener(){}}),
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
  return {send, step, heights, running:() => Boolean(frame), visible:() => marks.filter(m=>!m.style.visibility).length};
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
    if (sim.heights()[0] > 375) landed = true;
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
console.log('Kinetic icons OK: cascade, gravity, throw, transfer, wall bounce, rest, cancel and reduced motion');
