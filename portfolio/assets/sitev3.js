/* Two things, and nothing else.

   1. One orchestrated entrance: the axis draws left to right, the points stamp
      in one after another, the labels follow. Fires when the chart is on screen.
   2. A pointer readout. The axis has a real scale from 2018 to 2027, so running
      the cursor across the plot reads out the actual month and year at that
      position. It is the same data the points sit on, not an effect.

   Reduced motion and coarse pointers are handled without either. */

(function () {
  var chart = document.getElementById('chart');
  if (!chart) return;

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  /* ---------- the entrance ---------- */

  function show() {
    chart.classList.add('chart--in');
  }

  if (reduced.matches || !('IntersectionObserver' in window)) {
    show();
  } else {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        show();
        observer.disconnect();
      });
    }, { threshold: 0.2 });
    observer.observe(chart);
  }

  /* ---------- the readout ---------- */

  var AXIS_START = 2018;
  var AXIS_YEARS = 9;            // 2018 through 2027
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  var line = chart.querySelector('.chart__readout');
  var label = line ? line.querySelector('span') : null;
  if (!line || !label) return;
  if (!window.matchMedia('(pointer: fine)').matches) return;

  function place(clientX) {
    var box = chart.getBoundingClientRect();
    var ratio = (clientX - box.left) / box.width;
    ratio = Math.max(0, Math.min(1, ratio));

    var years = AXIS_START + ratio * AXIS_YEARS;
    var year = Math.floor(years);
    var month = Math.min(12, Math.max(1, Math.round((years - year) * 12) || 1));

    label.textContent = MONTHS[month - 1] + ' ' + year;
    line.style.left = (ratio * 100) + '%';

    /* keep the label inside the viewport at both ends */
    var flip = ratio < 0.06 ? '0%' : ratio > 0.94 ? '-100%' : '-50%';
    label.style.transform = 'translateX(' + flip + ')';
  }

  chart.addEventListener('pointermove', function (event) {
    if (event.pointerType !== 'mouse') return;
    chart.classList.add('chart--live');
    place(event.clientX);
  });

  chart.addEventListener('pointerleave', function () {
    chart.classList.remove('chart--live');
  });

  chart.addEventListener('pointerdown', function (event) {
    if (event.pointerType !== 'mouse') return;
    chart.classList.add('chart--live');
    place(event.clientX);
  });
})();
