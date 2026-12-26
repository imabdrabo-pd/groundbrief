/* Without this file the brief is one long page. With it, each section is a tab:
   the contents list switches sections, and the address keeps the open one, so links,
   Back and the language switch all land in the right place. Printing shows everything. */
(function () {
  var doc = document;
  function all(selector, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(selector)); }
  // Where the browser can search hidden text, let it. Older browsers would show such text, so hide it fully there.
  var findable = 'onbeforematch' in doc.body;
  function hide(el) { el.setAttribute('hidden', findable ? 'until-found' : ''); }
  function hash() {
    var raw = location.hash.slice(1);
    try { return decodeURIComponent(raw); } catch (e) { return raw; }
  }

  /* Long sections: one small tab per titled block. The next steps are a to-do list, so they split sooner. */
  function split(section) {
    var groups = [];
    all(':scope > .block, :scope > .more', section).forEach(function (block) {
      var title = block.matches('.block') && block.querySelector(':scope > h3, caption');
      if (title || !groups.length) groups.push({ title: title, blocks: [] });
      groups[groups.length - 1].blocks.push(block);
    });
    if (groups.length < (section.id === 'next' ? 3 : 5) || !groups[0].title) return;
    var list = doc.createElement('div');
    list.className = 'subtabs';
    list.setAttribute('role', 'tablist');
    list.setAttribute('aria-labelledby', 'h-' + section.id);
    section.insertBefore(list, groups[0].blocks[0]);
    var tabs = [];
    function pick(index, focus) {
      groups.forEach(function (g, i) {
        var on = i === index;
        tabs[i].setAttribute('aria-selected', on);
        tabs[i].tabIndex = on ? 0 : -1;
        if (on) g.panel.removeAttribute('hidden'); else hide(g.panel);
      });
      if (focus !== undefined) tabs[index].scrollIntoView({ block: 'nearest', inline: 'nearest' });
      if (focus) tabs[index].focus();
    }
    groups.forEach(function (g, i) {
      var panel = g.panel = doc.createElement('div');
      var tab = doc.createElement('button');
      tab.type = 'button';
      tab.id = section.id + '-tab-' + (i + 1);
      tab.textContent = g.title.textContent;
      tab.setAttribute('role', 'tab');
      panel.id = section.id + '-panel-' + (i + 1);
      panel.className = 'subpanel';
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
      tab.setAttribute('aria-controls', panel.id);
      section.insertBefore(panel, g.blocks[0]);
      g.blocks.forEach(function (b) { panel.appendChild(b); });
      tab.addEventListener('click', function () {
        pick(i, false);
        // The row stays in view while reading. A new tab starts at its top, not halfway down.
        var stuck = getComputedStyle(list).position === 'sticky';
        var top = panel.getBoundingClientRect().top - list.getBoundingClientRect().bottom;
        if (stuck && top < 0) scrollTo({ top: scrollY + top, behavior: 'instant' });
      });
      panel.addEventListener('beforematch', function () { pick(i); });
      list.appendChild(tab);
      tabs.push(tab);
    });
    list.addEventListener('keydown', function (e) {
      var step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
      if (step && doc.documentElement.dir === 'rtl') step = -step;
      var now = tabs.indexOf(doc.activeElement);
      var to = e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : step ? (now + step + tabs.length) % tabs.length : -1;
      if (to < 0 || now < 0) return;
      e.preventDefault();
      pick(to, true);
    });
    pick(0);
  }
  all('main > .sec').forEach(split);

  /* Sections */
  var strip = doc.querySelector('.toc ol'); // a sideways row of tabs on narrow screens
  function edges() {
    var left = Math.abs(strip.scrollLeft), rest = strip.scrollWidth - strip.clientWidth - left;
    var rtl = doc.documentElement.dir === 'rtl';
    strip.classList.toggle('more-left', (rtl ? rest : left) > 4);
    strip.classList.toggle('more-right', (rtl ? left : rest) > 4);
  }
  function center(link, smooth) {
    var a = link.getBoundingClientRect(), b = strip.getBoundingClientRect();
    var calm = !smooth || matchMedia('(prefers-reduced-motion: reduce)').matches;
    strip.scrollBy({ left: a.left + a.width / 2 - b.left - b.width / 2, behavior: calm ? 'instant' : 'smooth' });
    edges();
  }
  strip.addEventListener('scroll', edges, { passive: true });
  var links = all('.toc a');
  var pages = links.map(function (a) {
    var id = a.getAttribute('href').slice(1);
    return { id: id, link: a, name: a.lastChild.textContent, el: doc.getElementById(id).closest('main > *') };
  });
  var pager = doc.querySelector('.pager');
  var change = doc.querySelector('.switch a');
  var changeTo = change && change.getAttribute('href');
  var open = -1, places = {}, clicked = false;

  function show(index) {
    var moving = open >= 0;
    open = index;
    pages.forEach(function (p, i) {
      if (i === index) { p.el.removeAttribute('hidden'); p.link.setAttribute('aria-current', 'page'); }
      else { hide(p.el); p.link.removeAttribute('aria-current'); }
    });
    doc.body.classList.toggle('inside', index > 0);
    if (change) change.setAttribute('href', changeTo + (index ? '#' + pages[index].id : ''));
    [['prev', -1], ['next', 1]].forEach(function (side) {
      var a = pager.querySelector('.' + side[0]), p = pages[index + side[1]];
      a.hidden = !p;
      if (p) { a.setAttribute('href', '#' + p.id); a.querySelector('b').textContent = p.name; }
    });
    center(pages[index].link, moving);
  }
  function follow(first) {
    var id = hash();
    var target = id && doc.getElementById(id);
    var index = id ? -1 : 0;
    if (target) pages.forEach(function (p, i) { if (p.el.contains(target)) index = i; });
    if (index < 0) { if (first) index = 0; else return; }
    show(index);
    var back = !clicked;
    clicked = false;
    if (target && target !== pages[index].el && target.id !== pages[index].id) {
      target.scrollIntoView({ block: 'center', behavior: 'instant' });
      target.focus({ preventScroll: true });
      return;
    }
    if (first) {
      // The browser jumps to the section once loaded, which would hide the title bar.
      addEventListener('load', function () { requestAnimationFrame(function () { scrollTo(0, 0); }); });
      return;
    }
    scrollTo({ top: back ? places[id] || 0 : 0, behavior: 'instant' });
    var heading = pages[index].el.querySelector('h2');
    heading.tabIndex = -1;
    heading.focus({ preventScroll: true });
  }
  doc.documentElement.style.scrollBehavior = 'auto';
  doc.body.classList.add('tabs');
  pager.hidden = false;
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  doc.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href^="#"]');
    if (!a || a.matches('.skip') || e.metaKey || e.ctrlKey || e.shiftKey) return;
    if (a.hash === location.hash) return;
    places[hash()] = scrollY;
    clicked = true;
  });
  addEventListener('hashchange', function () { follow(false); });
  pages.forEach(function (p, i) {
    p.el.addEventListener('beforematch', function (e) { if (e.target === p.el) show(i); });
  });
  var width = innerWidth;
  addEventListener('resize', function () {
    if (innerWidth === width) { edges(); return; } // only a phone's address bar moving
    width = innerWidth;
    center(pages[open].link);
  });
  follow(true);

  /* Print everything, unfolded */
  var hidden = [], folded = [];
  addEventListener('beforeprint', function () {
    hidden = all('main [hidden]:not(.pager a)');
    folded = all('.more:not([open])');
    hidden.forEach(function (el) { el.removeAttribute('hidden'); });
    folded.forEach(function (d) { d.open = true; });
    doc.body.classList.remove('tabs', 'inside');
  });
  addEventListener('afterprint', function () {
    hidden.forEach(hide);
    folded.forEach(function (d) { d.open = false; });
    doc.body.classList.add('tabs');
    doc.body.classList.toggle('inside', open > 0);
  });

  /* Full-size screenshots */
  var box = doc.querySelector('.lightbox');
  if (!box || !box.showModal) return;
  var image = box.querySelector('img');
  var title = box.querySelector('#lb-title');
  all('.shot').forEach(function (button) {
    button.addEventListener('click', function () {
      var source = button.querySelector('img');
      image.src = source.src;
      image.alt = source.alt;
      title.textContent = button.parentNode.querySelector('.shot-title').textContent;
      box.showModal();
    });
  });
  box.querySelector('button').addEventListener('click', function () { box.close(); });
  box.addEventListener('click', function (e) { if (e.target === box) box.close(); });
})();
