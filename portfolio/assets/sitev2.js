/* One orchestrated moment: the axis draws, the points stamp in left to right,
   the labels follow. Fires when the chart is actually on screen. Nothing else
   on this page animates on scroll. Reduced motion is handled in CSS. */

(function () {
  var chart = document.getElementById('chart');
  if (!chart) return;

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  function show() {
    chart.classList.add('chart--in');
  }

  if (reduced.matches || !('IntersectionObserver' in window)) {
    show();
    return;
  }

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      show();
      observer.disconnect();
    });
  }, { threshold: 0.2 });

  observer.observe(chart);
})();
