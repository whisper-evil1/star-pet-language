/* 星宠语 · 灵动引擎
 * 用「多频正弦叠加 + 慢包络 + 随机相位」替代匀速单频循环：
 * 呼吸、重心、上下浮动各有不同频率，再被一条更慢的包络调制，
 * 所以动作不会每个周期都一模一样，也不会像匀速机械循环。
 *
 * 普通 script，file:// 直接可用。
 *   Lively.organic(t, seed)  归一化运动量，供 Three.js / Python 等模块复用
 *   Lively.mount(el, preset) 对 DOM 元素持续写 transform
 *   Lively.pulse(el, kind)   动作脉冲（jump / wave / eat），弹性衰减叠加在微动上
 *   给元素加 data-lively="pet|soft|charm" 即自动接入
 */
(function (global) {
  'use strict';

  function organic(t, seed) {
    var s = seed || 0;
    var breath = Math.sin(t * 1.63 + s) * 0.62 + Math.sin(t * 0.51 + s * 1.7) * 0.38;
    var sway = Math.sin(t * 0.83 + s * 2.3) * 0.66 + Math.sin(t * 1.91 + s * 0.7) * 0.34;
    var bob = Math.sin(t * 2.31 + s * 1.1) * 0.55 + Math.sin(t * 0.69 + s * 2.9) * 0.45;
    var env = 0.72 + 0.28 * Math.sin(t * 0.17 + s * 3.1);
    return {
      breath: breath, sway: sway, bob: bob, env: env,
      blink: ((t * 1000 + s * 137) % 5300) < 120
    };
  }

  var PRESETS = {
    pet: { x: 1, y: 1, rot: 1, form: 1 },
    soft: { x: 0.5, y: 0.7, rot: 0.4, form: 0.35 },
    charm: { x: 1.4, y: 1.6, rot: 2.4, form: 0.4 }
  };

  var nodes = [];

  function mount(el, opts) {
    if (!el || el.__lively) return;
    var o = opts || {};
    el.__lively = {
      seed: Math.random() * 97 + 1,
      p: PRESETS[o.preset] || PRESETS.pet,
      excite: 0, kind: '', t0: 0
    };
    // 关掉页面里原有的匀速 CSS 循环，避免和 JS 变换叠加打架
    el.style.animation = 'none';
    el.style.willChange = 'transform';
    nodes.push(el);
  }

  var PRIORITY = { jump: 3, eat: 3, wave: 1, happy: 2 };

  function pulse(el, kind) {
    var st = el && el.__lively;
    if (!st) return;
    var k = kind || 'happy';
    var p = PRIORITY[k] || 2;
    // 跳跃/进食这类强动作进行中时，不被说话这种弱脉冲打断
    if (st.excite > 0.35 && (PRIORITY[st.kind] || 0) > p) return;
    st.kind = k;
    st.t0 = performance.now();
    st.excite = 1;
  }

  function frame(now) {
    var t = now / 1000;
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i], st = el.__lively;
      if (!el.isConnected) continue;
      var o = organic(t, st.seed), p = st.p;
      var x = o.sway * 2.6 * o.env * p.x;
      var y = -o.bob * 3.4 * o.env * p.y;
      var rot = o.sway * 1.7 * o.env * p.rot;
      var sx = 1 + o.breath * 0.013 * p.form;
      var sy = 1 - o.breath * 0.018 * p.form;

      if (st.excite > 0.002) {
        var dt = Math.max(0, (now - st.t0) / 1000);
        var e = Math.exp(-dt * 2.7);
        var wob = Math.sin(dt * (st.kind === 'wave' ? 16 : 11));
        var lift = st.kind === 'jump' ? 17 : st.kind === 'wave' ? 3 : 8;
        y -= Math.abs(wob) * lift * e;
        rot += wob * (st.kind === 'wave' ? 10 : 5) * e;
        sx += 0.032 * e * Math.cos(dt * 9);
        sy -= 0.036 * e * Math.cos(dt * 9);
        st.excite = e;
      }
      if (o.blink) sy *= 0.94;

      el.style.transform = 'translate3d(' + x.toFixed(2) + 'px,' + y.toFixed(2) + 'px,0) ' +
        'rotate(' + rot.toFixed(2) + 'deg) scale(' + sx.toFixed(4) + ',' + sy.toFixed(4) + ')';
    }
    requestAnimationFrame(frame);
  }

  function auto() {
    var list = document.querySelectorAll('[data-lively]');
    for (var i = 0; i < list.length; i++) {
      mount(list[i], { preset: list[i].getAttribute('data-lively') });
    }
  }

  global.Lively = { organic: organic, mount: mount, pulse: pulse, auto: auto };

  function start() {
    auto();
    requestAnimationFrame(frame);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})(window);
