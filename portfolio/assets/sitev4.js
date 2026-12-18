/* Two motion moments, and nothing else.

   1. The statement rises on load, one line at a time, each behind its own mask.
      This is the kinetic moment. It fires once, on arrival.
   2. The mile years slide in from the left as the road section enters view.

   Reduced motion renders both in their end state. */

(function () {
  /* ---------- 1. the statement ---------- */

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  var body = document.body;

  if (reduced.matches) {
    body.classList.add('is-ready');
  } else {
    /* one frame on, so the transition has something to run from */
    requestAnimationFrame(function () {
      requestAnimationFrame(function () {
        body.classList.add('is-ready');
      });
    });
  }

  /* ---------- 2. the road ---------- */

  var road = document.getElementById('road');
  if (!road) return;

  function showRoad() {
    road.classList.add('road--in');
  }

  if (reduced.matches || !('IntersectionObserver' in window)) {
    showRoad();
    return;
  }

  var observer = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      showRoad();
      observer.disconnect();
    });
  }, { threshold: 0.15 });

  observer.observe(road);
})();
