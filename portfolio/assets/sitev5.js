/* The canvas kinetic type. Hand-written rather than Lottie: no runtime to load,
   no animation JSON to license, and it can carry his actual job titles instead
   of a stock effect.

   Each phrase wipes up behind a mask, holds, then wipes away. Reduced motion
   draws the first phrase and stops. */

(function () {
  var host = document.getElementById('text-animation-lottie');
  if (!host) return;
  var canvas = host.querySelector('canvas');
  if (!canvas) return;

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  var PHRASES = [
    'QA automation',
    'Business intelligence',
    'Data specialist',
    'Data consultant',
    'HGV driver',
    'Data analyst'
  ];

  var IN_MS = 420, HOLD_MS = 1350, OUT_MS = 300;
  var ctx = canvas.getContext('2d');
  var W = 0, H = 0, dpr = 1;

  function resize() {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    var r = host.getBoundingClientRect();
    W = Math.max(1, Math.round(r.width));
    H = Math.max(1, Math.round(r.height));
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function sizeFor(text) {
    var pad = Math.max(24, W * 0.02);
    var maxW = W - pad * 2;
    var maxH = H * 0.84;
    var probe = 400;
    ctx.font = '400 ' + probe + 'px Anton, Archivo, "Arial Narrow", sans-serif';
    var w = ctx.measureText(text).width || 1;
    return Math.min(probe * (maxW / w), maxH);
  }

  function accent() {
    return getComputedStyle(document.documentElement)
      .getPropertyValue('--amber').trim() || '#FFC24B';
  }

  function draw(text, clipTop, clipBottom) {
    ctx.clearRect(0, 0, W, H);
    if (clipBottom <= clipTop) return;

    var size = sizeFor(text);
    ctx.save();
    ctx.beginPath();
    ctx.rect(0, clipTop, W, clipBottom - clipTop);
    ctx.clip();

    ctx.font = '400 ' + size + 'px Anton, Archivo, "Arial Narrow", sans-serif';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = getComputedStyle(document.body).color;

    var x = Math.max(24, W * 0.02);
    var y = H / 2;
    ctx.fillText(text, x, y);

    /* a small amber tick to the left of the first glyph, marking the phrase */
    var markX = x - Math.max(10, W * 0.008);
    if (markX > 2) {
      ctx.fillStyle = accent();
      ctx.fillRect(2, y - size * 0.16, Math.max(6, W * 0.004), size * 0.32);
    }
    ctx.restore();
  }

  var index = 0, phase = 'hold', started = 0, raf = 0;

  function step(now) {
    if (!started) started = now;
    var t = now - started;

    if (phase === 'in') {
      var p = Math.min(1, t / IN_MS);
      var eased = 1 - Math.pow(1 - p, 3);
      draw(PHRASES[index], H * (1 - eased), H);
      if (p >= 1) { phase = 'hold'; started = now; }
    } else if (phase === 'hold') {
      draw(PHRASES[index], 0, H);
      if (t >= HOLD_MS) { phase = 'out'; started = now; }
    } else {
      var q = Math.min(1, t / OUT_MS);
      var e2 = q * q;
      draw(PHRASES[index], 0, H * (1 - e2));
      if (q >= 1) { index = (index + 1) % PHRASES.length; phase = 'in'; started = now; }
    }
    raf = requestAnimationFrame(step);
  }

  function start() {
    resize();
    if (reduced.matches) {
      draw(PHRASES[0], 0, H);
      return;
    }
    cancelAnimationFrame(raf);
    started = 0; phase = 'in'; index = 0;
    raf = requestAnimationFrame(step);
  }

  var resizeTimer = 0;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      resize();
      if (reduced.matches) draw(PHRASES[index], 0, H);
    }, 150);
  });

  document.addEventListener('visibilitychange', function () {
    if (document.hidden) cancelAnimationFrame(raf);
    else if (!reduced.matches) { started = 0; raf = requestAnimationFrame(step); }
  });

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(start).catch(start);
  } else {
    start();
  }
})();
