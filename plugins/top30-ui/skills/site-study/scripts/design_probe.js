/*
 * design_probe.js: read a page's design system (tokens, type scale, components, sections)
 * so you can learn its rules without copying its brand.
 *
 * Paste into the browser console on the page (or run through a browser tool's
 * "execute JavaScript"). It returns a JSON string (and logs it); save it as design.json.
 * Then: python3 study_report.py design.json --out study/
 *
 * Read-only and synchronous: no scrolling, no timers, no network, no getContext().
 * It records text only as short samples (40 characters) so the report can tell the
 * brand's words apart from the rules; the report never writes them into a page.
 *
 * Part of the top30-ui plugin (github.com/venkatesanps/top30ongithub). MIT.
 */
(() => {
  const cs = (e) => getComputedStyle(e);
  const sel = (el) => {
    if (!el || !el.tagName) return '';
    const raw = el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '';
    const cls = String(raw).trim().split(/\s+/).filter(Boolean).slice(0, 2).join('.');
    return el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (cls ? '.' + cls : '');
  };
  const sample = (el) => (el.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40);
  const visible = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && cs(el).visibility !== 'hidden'; };
  const type = (el) => {
    const s = cs(el);
    return { sel: sel(el), text: sample(el), family: s.fontFamily, size: s.fontSize, weight: s.fontWeight,
      lineHeight: s.lineHeight, tracking: s.letterSpacing, transform: s.textTransform, color: s.color };
  };
  const box = (el) => {
    const s = cs(el);
    return { sel: sel(el), text: sample(el), radius: s.borderRadius, border: s.borderTopWidth + ' ' + s.borderTopStyle + ' ' + s.borderTopColor,
      padding: s.padding, background: s.backgroundColor, shadow: s.boxShadow, color: s.color, size: s.fontSize, weight: s.fontWeight };
  };

  // ---- tokens: custom properties declared on :root / html / body -----------
  const tokens = {};
  const rules = [];
  for (const ss of document.styleSheets) {
    let list = [];
    try { list = [...ss.cssRules]; } catch (e) { continue; } // cross-origin sheet
    for (const r of list) {
      rules.push(r);
      if (r.cssRules) { try { rules.push(...r.cssRules); } catch (e) { /* ignore */ } }
    }
  }
  for (const r of rules) {
    if (!r.style || !/^(:root|html|body)(\s*,\s*(:root|html|body))*$/.test((r.selectorText || '').trim())) continue;
    for (const name of r.style) if (name.startsWith('--')) tokens[name] = r.style.getPropertyValue(name).trim();
  }
  const keyframes = [...new Set(rules.filter((r) => r.type === 7).map((r) => r.name))];
  const easings = [...new Set(rules.flatMap((r) => ((r.cssText || '').match(/cubic-bezier\([^)]*\)/g) || [])))];
  const mediaWidths = [...new Set(rules.filter((r) => r.type === 4).flatMap((r) => (r.conditionText || r.media.mediaText || '').match(/\d+px/g) || []))];

  // ---- fonts -----------------------------------------------------------------
  const fonts = [...new Set([...document.fonts].map((f) => f.family.replace(/["']/g, '') + ' ' + f.weight + (f.style !== 'normal' ? ' ' + f.style : '')))];
  const fontHosts = [...new Set([...document.querySelectorAll('link[href]')].map((l) => l.href)
    .filter((h) => /font|typekit|fonts\.googleapis|fonts\.gstatic/.test(h)).map((h) => { try { return new URL(h).host; } catch (e) { return h; } }))];

  // ---- type scale: one sample per tag, plus small "eyebrow" labels -------------
  const typeScale = {};
  for (const tag of ['h1', 'h2', 'h3', 'h4', 'p', 'li', 'a', 'small', 'button', 'code', 'kbd']) {
    const el = [...document.querySelectorAll(tag)].find(visible);
    if (el) typeScale[tag] = type(el);
  }
  const eyebrows = [];
  for (const h of [...document.querySelectorAll('h1, h2, h3')].filter(visible).slice(0, 30)) {
    const prev = h.previousElementSibling;
    if (!prev || !visible(prev)) continue;
    const s = cs(prev);
    if (parseFloat(s.fontSize) < parseFloat(cs(h).fontSize) * 0.75 && (prev.textContent || '').trim().length < 40) eyebrows.push(type(prev));
  }
  const eyebrowSet = Object.values(Object.fromEntries(eyebrows.map((e) => [e.family + e.size + e.transform + e.color, e]))).slice(0, 4);

  // ---- components: buttons, pills, cards -------------------------------------
  const clickable = [...document.querySelectorAll('a, button')].filter(visible);
  const buttons = clickable.filter((e) => { const s = cs(e); return s.backgroundColor !== 'rgba(0, 0, 0, 0)' && parseFloat(s.paddingLeft) >= 10; }).slice(0, 4).map(box);
  const pills = clickable.concat([...document.querySelectorAll('span, li')].filter(visible))
    .filter((e) => { const s = cs(e); return parseFloat(s.borderRadius) >= 99 && s.borderTopStyle !== 'none' && parseFloat(s.borderTopWidth) > 0; })
    .slice(0, 3).map(box);
  const cards = [...document.querySelectorAll('div, article, li, a')].filter(visible).filter((e) => {
    const s = cs(e); const r = e.getBoundingClientRect();
    return parseFloat(s.borderRadius) >= 6 && parseFloat(s.borderRadius) < 99 && r.width > 160 && r.height > 80 &&
      (s.borderTopStyle !== 'none' || s.boxShadow !== 'none') && e.querySelector('h2, h3, h4, p');
  }).slice(0, 4).map(box);

  // ---- layout: page width, sections and their grids --------------------------
  const sections = [...document.querySelectorAll('body > header, body > main > *, body > section, main section, body > footer, footer')]
    .filter((e, i, a) => a.indexOf(e) === i && visible(e)).slice(0, 25).map((e) => {
      const s = cs(e); const r = e.getBoundingClientRect();
      const grid = [...e.querySelectorAll('*')].find((c) => { const d = cs(c).display; return (d === 'grid' || d === 'inline-grid') && c.children.length > 1; });
      return { sel: sel(e), height: Math.round(r.height), background: s.backgroundColor, padding: s.padding,
        headings: [...e.querySelectorAll('h1, h2, h3')].length,
        grid: grid ? { sel: sel(grid), columns: cs(grid).gridTemplateColumns.split(' ').length, gap: cs(grid).gap, children: grid.children.length } : null,
        canvases: e.querySelectorAll('canvas').length, images: e.querySelectorAll('img, picture, video').length };
    });
  const widths = [...document.querySelectorAll('main *, section *')].map((e) => cs(e).maxWidth).filter((w) => /px$/.test(w));
  const maxWidths = Object.entries(widths.reduce((m, w) => ((m[w] = (m[w] || 0) + 1), m), {})).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([w]) => w);

  // ---- colour usage (computed, most used first) -------------------------------
  const use = {};
  for (const e of [...document.querySelectorAll('body *')].slice(0, 4000)) {
    const s = cs(e);
    for (const [k, v] of [['text', s.color], ['bg', s.backgroundColor], ['border', s.borderTopStyle !== 'none' ? s.borderTopColor : '']]) {
      if (v && v !== 'rgba(0, 0, 0, 0)') use[k + ' ' + v] = (use[k + ' ' + v] || 0) + 1;
    }
  }
  const colors = Object.entries(use).sort((a, b) => b[1] - a[1]).slice(0, 16).map(([k, n]) => ({ role: k.split(' ')[0], value: k.slice(k.indexOf(' ') + 1), count: n }));

  // ---- brand words the report must keep out of the rebuild --------------------
  const brand = [...new Set([document.title.split(/[|·—–-]/)[0], (document.querySelector('meta[property="og:site_name"]') || {}).content]
    .filter(Boolean).map((s) => s.trim()).filter((s) => s.length > 1 && s.length < 40))];
  const assetHosts = [...new Set([...document.querySelectorAll('img[src], source[src], video[src], link[rel~="icon"]')]
    .map((e) => { try { return new URL(e.src || e.href, location.href).host; } catch (x) { return ''; } }).filter(Boolean))];

  const out = {
    probe: 'design_probe/1', url: location.href, viewport: [innerWidth, innerHeight], date: new Date().toISOString().slice(0, 10),
    body: Object.assign(type(document.body), { background: cs(document.body).backgroundColor }),
    tokens, fonts, fontHosts, typeScale, eyebrows: eyebrowSet, buttons, pills, cards, sections, maxWidths, colors,
    motion: { keyframes, easings, reducedMotion: rules.some((r) => /prefers-reduced-motion/.test(r.conditionText || '')) , canvases: document.querySelectorAll('canvas').length },
    breakpoints: mediaWidths.slice(0, 8), brand, assetHosts,
  };
  const json = JSON.stringify(out);
  console.log(json);
  return json;
})();
