// Anonymous counting with GoatCounter. No cookies, no script from elsewhere, and nothing about your file is sent.
window.count = (path, event = false) => {
  if (location.hostname !== 'glyphwerk.github.io' || navigator.webdriver) return;
  const q = new URLSearchParams({ p: path, t: path, e: event, ns: event, r: event ? '' : document.referrer, rnd: Math.random().toString(36).slice(2, 8) });
  new Image().src = 'https://neviocore.goatcounter.com/count?' + q;
};
window.count('/gw' + location.pathname);
