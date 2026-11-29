/* ===================== 竖屏手机强制横屏垫片 ===================== */
/* 手机竖屏打开时，把 body 旋转 90°，并把 window.innerWidth/innerHeight
   与鼠标/触摸坐标映射到"旋转后的世界"，让页面 JS 像在横屏里一样工作。
   桌面/横屏不生效。测试可用 ?fl=1 强制开启、?fl=0 强制关闭。 */
(function () {
  "use strict";

  var html = document.documentElement;
  var realIw = Object.getOwnPropertyDescriptor(window, "innerWidth");
  var realIh = Object.getOwnPropertyDescriptor(window, "innerHeight");
  var patchedWin = false;
  var patchedProto = [];
  var styleEl = null;
  var active = false;
  var checkTimer = 0;

  var CSS =
    "html.force-landscape body{position:fixed;left:100vw;top:0;width:100vh;height:100vw;" +
    "margin:0;transform:rotate(90deg);transform-origin:0 0;overflow:hidden;}\n" +
    "html.force-landscape{background:#0b0910;}";

  function wanted() {
    var m = /[?&]fl=(\d)/.exec(location.search);
    if (m) return m[1] === "1";
    if (!(window.matchMedia && window.matchMedia("(pointer: coarse)").matches)) return false;
    if (!(window.matchMedia && window.matchMedia("(orientation: portrait)").matches)) return false;
    var iw = realIw.get.call(window);
    var ih = realIh.get.call(window);
    return Math.min(iw, ih) <= 520 && ih > iw;
  }

  function patchWindow() {
    if (patchedWin || !realIw || !realIh) return;
    try {
      Object.defineProperty(window, "innerWidth", {
        configurable: true,
        get: function () { return realIh.get.call(window); }
      });
      Object.defineProperty(window, "innerHeight", {
        configurable: true,
        get: function () { return realIw.get.call(window); }
      });
      patchedWin = true;
    } catch (e) { /* ignore */ }
  }

  function unpatchWindow() {
    if (!patchedWin) return;
    try {
      Object.defineProperty(window, "innerWidth", realIw);
      Object.defineProperty(window, "innerHeight", realIh);
      patchedWin = false;
    } catch (e) { /* ignore */ }
  }

  function patchProto(proto) {
    if (!proto) return;
    var cxD = Object.getOwnPropertyDescriptor(proto, "clientX");
    var cyD = Object.getOwnPropertyDescriptor(proto, "clientY");
    var pxD = Object.getOwnPropertyDescriptor(proto, "pageX");
    var pyD = Object.getOwnPropertyDescriptor(proto, "pageY");
    var touched = false;
    try {
      if (cxD && cyD) {
        Object.defineProperty(proto, "clientX", {
          configurable: true,
          get: function () { return cyD.get.call(this); }
        });
        Object.defineProperty(proto, "clientY", {
          configurable: true,
          get: function () { return realIw.get.call(window) - cxD.get.call(this); }
        });
        touched = true;
      }
      if (pxD && pyD) {
        Object.defineProperty(proto, "pageX", {
          configurable: true,
          get: function () { return pyD.get.call(this); }
        });
        Object.defineProperty(proto, "pageY", {
          configurable: true,
          get: function () { return realIw.get.call(window) - pxD.get.call(this); }
        });
        touched = true;
      }
    } catch (e) { /* ignore */ }
    if (touched) patchedProto.push({ proto: proto, cxD: cxD, cyD: cyD, pxD: pxD, pyD: pyD });
  }

  function unpatchProtos() {
    patchedProto.forEach(function (p) {
      try {
        if (p.cxD) Object.defineProperty(p.proto, "clientX", p.cxD);
        if (p.cyD) Object.defineProperty(p.proto, "clientY", p.cyD);
        if (p.pxD) Object.defineProperty(p.proto, "pageX", p.pxD);
        if (p.pyD) Object.defineProperty(p.proto, "pageY", p.pyD);
      } catch (e) { /* ignore */ }
    });
    patchedProto = [];
  }

  function updateScale() {
    if (!active) {
      html.style.removeProperty("--fl-scale");
      return;
    }
    var iw = realIw.get.call(window);
    var ih = realIh.get.call(window);
    html.style.setProperty("--fl-scale", (iw / ih).toFixed(4));
  }

  function apply(on) {
    if (on === active) return;
    active = on;
    if (on) {
      patchWindow();
      if (window.MouseEvent) patchProto(MouseEvent.prototype);
      if (window.Touch) patchProto(Touch.prototype);
      if (!styleEl) {
        styleEl = document.createElement("style");
        styleEl.id = "force-landscape-style";
        styleEl.textContent = CSS;
        document.head.appendChild(styleEl);
      }
      html.classList.add("force-landscape");
    } else {
      html.classList.remove("force-landscape");
      if (styleEl) { styleEl.parentNode.removeChild(styleEl); styleEl = null; }
      unpatchProtos();
      unpatchWindow();
    }
    updateScale();
    setTimeout(function () {
      try { window.dispatchEvent(new Event("resize")); } catch (e) { /* ignore */ }
    }, 60);
  }

  function check() {
    apply(wanted());
  }

  function scheduleCheck() {
    if (checkTimer) return;
    checkTimer = setTimeout(function () {
      checkTimer = 0;
      check();
    }, 120);
  }

  check();
  window.addEventListener("resize", scheduleCheck);
  window.addEventListener("orientationchange", function () {
    setTimeout(scheduleCheck, 250);
  });
})();
