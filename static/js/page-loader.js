/* CRMPro Page Loader — must be loaded in <head> for zero-flicker */
(function () {
  'use strict';

  /* ── 1. Immediately hide body so nothing flickers before overlay mounts ── */
  var hideStyle = document.createElement('style');
  hideStyle.id = 'crmpro-pl-hide';
  hideStyle.textContent = 'body{visibility:hidden!important}#crmpro-pl{visibility:visible!important;display:flex!important}';
  document.head.appendChild(hideStyle);

  /* ── 2. Loader styles ── */
  var css = document.createElement('style');
  css.textContent = [
    '#crmpro-pl{',
      'position:fixed;inset:0;z-index:2147483647;',
      'background:#fff;',
      'display:flex!important;',
      'flex-direction:column;align-items:center;justify-content:center;gap:18px;',
      'transition:opacity .45s ease,visibility .45s ease;',
      'visibility:visible!important;',
    '}',
    '#crmpro-pl.pl-out{opacity:0;visibility:hidden!important;pointer-events:none;}',
    '.pl-logo{height:60px;width:auto;object-fit:contain;',
      'animation:plPulse 1.8s ease-in-out infinite;',
      'filter:drop-shadow(0 4px 14px rgba(220,38,38,.2));}',
    '.pl-brand{font-family:"Inter",-apple-system,BlinkMacSystemFont,sans-serif;',
      'font-size:21px;font-weight:800;color:#111827;letter-spacing:.01em;}',
    '.pl-tag{font-family:"Inter",-apple-system,sans-serif;font-size:10.5px;',
      'font-weight:600;color:#9ca3af;letter-spacing:.1em;text-transform:uppercase;margin-top:-10px;}',
    '.pl-track{width:200px;height:3px;background:#f3f4f6;border-radius:99px;overflow:hidden;margin-top:6px;}',
    '.pl-bar{height:100%;width:40%;',
      'background:linear-gradient(90deg,#b91c1c,#dc2626,#f87171);',
      'border-radius:99px;animation:plBar 1.25s cubic-bezier(.4,0,.6,1) infinite;}',
    '.pl-dots{display:flex;gap:8px;}',
    '.pl-dot{width:9px;height:9px;border-radius:50%;background:#dc2626;animation:plDot 1.25s ease-in-out infinite;}',
    '.pl-dot:nth-child(2){animation-delay:.17s;background:#b91c1c;}',
    '.pl-dot:nth-child(3){animation-delay:.34s;background:#991b1b;}',
    '@keyframes plPulse{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.06);opacity:.85}}',
    '@keyframes plBar{0%{transform:translateX(-120%)}100%{transform:translateX(310%)}}',
    '@keyframes plDot{0%,60%,100%{transform:translateY(0);opacity:.3}30%{transform:translateY(-9px);opacity:1}}'
  ].join('');
  document.head.appendChild(css);

  /* ── 3. Build overlay element ── */
  var el = document.createElement('div');
  el.id = 'crmpro-pl';
  el.innerHTML =
    '<img class="pl-logo" src="/static/images/crmlogo.jpeg" alt="CRMPro" width="60" height="60">' +
    '<div class="pl-track"><div class="pl-bar"></div></div>' +
    '<div class="pl-dots">' +
      '<span class="pl-dot"></span>' +
      '<span class="pl-dot"></span>' +
      '<span class="pl-dot"></span>' +
    '</div>';

  /* ── 4. Mount as first child of body as soon as body exists ── */
  function mount() {
    if (!document.getElementById('crmpro-pl') && document.body) {
      document.body.insertBefore(el, document.body.firstChild);
      /* Restore body visibility — overlay now covers everything */
      document.body.style.visibility = 'visible';
      var s = document.getElementById('crmpro-pl-hide');
      if (s) s.textContent = '#crmpro-pl{visibility:visible!important;display:flex!important}';
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount);
  } else {
    mount();
  }

  /* ── 5. Hide overlay when page is fully loaded ── */
  function hideOverlay() {
    mount(); /* ensure mounted even if DOMContentLoaded fired before us */
    el.classList.add('pl-out');
    /* Remove the hard-hide rule so body is fully normal after overlay gone */
    setTimeout(function () {
      var s = document.getElementById('crmpro-pl-hide');
      if (s) s.remove();
    }, 500);
  }

  if (document.readyState === 'complete') {
    setTimeout(hideOverlay, 200);
  } else {
    window.addEventListener('load', function () { setTimeout(hideOverlay, 150); });
  }

  /* ── 6. Show overlay on internal link clicks (navigation) ── */
  function showOverlay() {
    el.classList.remove('pl-out');
    el.style.opacity = '1';
    /* Re-hide body while new page loads; overlay will cover it */
    if (document.body) document.body.style.visibility = 'visible';
  }

  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href]');
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (
      !href ||
      href.charAt(0) === '#' ||
      href.indexOf('javascript') === 0 ||
      href.indexOf('http') === 0 ||
      href.indexOf('mailto') === 0 ||
      href.indexOf('tel') === 0 ||
      a.target === '_blank' ||
      a.hasAttribute('download')
    ) return;
    showOverlay();
  });

  /* ── 7. Show on form submissions that navigate ── */
  document.addEventListener('submit', function (e) {
    var f = e.target;
    if (f && f.method && f.method.toLowerCase() !== 'dialog' && !f.dataset.noLoader) {
      showOverlay();
    }
  });
})();
