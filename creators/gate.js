// Shows the holding note until launch. ?preview=1 shows the real page (and remembers it in this tab).
(function () {
  var C = window.TW_CREATORS || {};
  var q = new URLSearchParams(location.search);
  if (q.get('preview') === '1') sessionStorage.setItem('tw.preview', '1');
  var show = C.LIVE || sessionStorage.getItem('tw.preview') === '1';
  document.getElementById(show ? 'page' : 'hold').hidden = false;
})();
