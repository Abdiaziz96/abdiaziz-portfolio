/* One orchestrated moment: the route strip draws itself when it first comes
   into view. Nothing else animates on scroll. Reduced motion is handled in CSS. */

(function () {
  var route = document.getElementById('route');
  if (!route) return;

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)');

  function show() {
    route.classList.add('route--in');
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
  }, { threshold: 0.25 });

  observer.observe(route);
})();
