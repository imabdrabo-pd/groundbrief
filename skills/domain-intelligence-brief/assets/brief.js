/* The page works without this file. It adds two things: the current section in
   the contents list, and full-size screenshots. */
(function () {
  var links = {};
  document.querySelectorAll('.toc a').forEach(function (a) {
    links[a.getAttribute('href').slice(1)] = a;
  });
  var sections = Array.prototype.slice.call(document.querySelectorAll('main > section.sec'));
  var current = null;
  function mark() {
    var id = null;
    sections.forEach(function (s) {
      if (s.getBoundingClientRect().top <= window.innerHeight * 0.3) id = s.id;
    });
    var doc = document.documentElement;
    if (sections.length && window.scrollY > 0 && window.innerHeight + window.scrollY >= doc.scrollHeight - 2) {
      id = sections[sections.length - 1].id;
    }
    if (id === current) return;
    if (current && links[current]) links[current].removeAttribute('aria-current');
    if (id && links[id]) links[id].setAttribute('aria-current', 'location');
    current = id;
  }
  var queued = false;
  function queue() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(function () { queued = false; mark(); });
  }
  addEventListener('scroll', queue, { passive: true });
  addEventListener('resize', queue);
  mark();

  var box = document.querySelector('.lightbox');
  if (!box || !box.showModal) return;
  var image = box.querySelector('img');
  var title = box.querySelector('#lb-title');
  document.querySelectorAll('.shot').forEach(function (button) {
    button.addEventListener('click', function () {
      var source = button.querySelector('img');
      image.src = source.src;
      image.alt = source.alt;
      title.textContent = button.parentNode.querySelector('h5').textContent;
      box.showModal();
    });
  });
  box.querySelector('button').addEventListener('click', function () { box.close(); });
  box.addEventListener('click', function (e) { if (e.target === box) box.close(); });
})();
