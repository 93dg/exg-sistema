(() => {
  // Comprobaciones de la GUÍA DE DISEÑO EXG sobre lo que se ve de verdad (a 390 px).
  const out = [], W = innerWidth, vistos = new Set();
  // V11.47: se revisa como en el iPhone de Daniel, donde la regla de CSS de la primera letra no siempre llega: cuenta el texto de verdad
  const _plegados = [...document.querySelectorAll('details:not([open])')]; _plegados.forEach(d => d.open = true);
  // Revisor 31/12: las tarjetas fuera de la pantalla (content-visibility:auto) no se maquetan y daban «Textos montados: «» y «»» falsos en Albaranes; se revisan maquetadas
  const _cvis = document.createElement('style'); _cvis.textContent = '*{content-visibility:visible !important}'; document.head.appendChild(_cvis);
  const _compacto = document.body.classList.contains('tb-compacto'); document.body.classList.remove('tb-compacto');   // V16.18: las tarjetas también se revisan desplegadas   // V15.63: se revisa también lo plegado
  const _sinCss = document.createElement('style'); _sinCss.textContent = '*::first-letter{text-transform:none !important}'; document.head.appendChild(_sinCss);
  const visible = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && s.opacity !== '0' && r.bottom > -100000; };
  const BLOQ = /^(block|flex|grid|list-item|table-cell|inline-block|inline-flex)$/;
  const SIN = 'INPUT,TEXTAREA,SELECT,OPTION,SCRIPT,STYLE,CODE,PRE,svg';
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest(SIN) || e.closest('[contenteditable=true]') || e.closest('.visor-doc,.visor,#visor')) continue;
    const own = [...e.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
    if (!own.length || !visible(e)) continue;
    const s = getComputedStyle(e);
    // 1) minúscula al principio de un texto (V11.34, Daniel: «ni una minúscula al principio en toda la web»): bloques, pastillas y también lo que va en línea si es lo primero de su bloque; sin excepciones de palabras
    {
      const first = [...e.childNodes].find(n => (n.nodeType === 3 && n.textContent.trim()) || n.nodeType === 1);
      if (first && first.nodeType === 3) {
        const t = first.textContent.trim();
        let alPrincipio = BLOQ.test(s.display), bl = e;
        if (!alPrincipio) { let b = e.parentElement; while (b && !BLOQ.test(getComputedStyle(b).display)) b = b.parentElement; bl = b; alPrincipio = !!b && (b.innerText || '').trim().startsWith(t.slice(0, 12)); }
        // lo que cuenta es lo que ve Daniel: si la primera letra ya sale en mayúscula por la regla general (::first-letter), está bien
        if (alPrincipio && bl) { let q = bl, sale = false; while (q && q !== document.body) { const d = getComputedStyle(q).display; if (/flex|grid/.test(d)) break; if (getComputedStyle(q, '::first-letter').textTransform === 'uppercase') { sale = true; break; } if ((q.parentElement && (q.parentElement.innerText || '').trim().startsWith(t.slice(0, 12)))) q = q.parentElement; else break; } if (sale) { alPrincipio = false; if (/^[a-z0-9._%+-]+@\S+|^(https?:|www\.)/.test(t)) { const k = 'c' + t.slice(0, 40); if (!vistos.has(k)) { vistos.add(k); out.push(['correo_mayus', t.slice(0, 80)]); } } } }
        if (alPrincipio && /^[a-zñáéíóúü]/.test(t) && !/^(h|d|x|kg|km|ud|uds|cm|mm|t|l)\b/.test(t) && !/^\S+@\S+/.test(t) && !/^(https?:|www\.)/.test(t) && s.textTransform !== 'uppercase' && !e.closest('.no-cap,.mono,[translate=no]')) {
          const k = 'm' + t.slice(0, 40); if (!vistos.has(k)) { vistos.add(k); out.push(['minuscula', t.slice(0, 80)]); }
        }
      }
    }
    // 2) texto corto partido en dos líneas (pastillas, importes, etiquetas, filas de una línea)
    const txt = e.textContent.trim();
    const soloInline = !e.querySelector('br') && [...e.querySelectorAll('*')].every(x => getComputedStyle(x).display === 'inline');
    if (txt.length <= 60 && soloInline) {
      const rg = document.createRange(); rg.selectNodeContents(e);
      const rs = [...rg.getClientRects()].filter(x => x.width > 1), tops = [...new Set(rs.map(x => Math.round(x.top)))].sort((a, b) => a - b).filter((t, i, arr) => i === 0 || t - arr[i - 1] > 6);   // V12.14: un número más grande en la misma línea («Estado 7») no es otra línea
      // partido feo: una etiqueta/importe corto en dos líneas, o una última línea con un trozo suelto (p. ej. «h», «€/h», «%»)
      const anchoLinea = t => rs.filter(x => Math.abs(Math.round(x.top) - t) <= 6).reduce((m, x) => m + x.width, 0);
      const huerfano = tops.length > 1 && anchoLinea(tops[tops.length - 1]) < 0.25 * anchoLinea(tops[0]);
      if (tops.length > 1 && (txt.length <= 25 || huerfano)) { const k = 'p' + txt; if (!vistos.has(k)) { vistos.add(k); out.push(['partido', txt]); } }
    }
    // 3) texto que se sale de la pantalla
    const r = e.getBoundingClientRect();
    let recortado = false; for (let q = e; q && q !== document.body; q = q.parentElement) { const qs = getComputedStyle(q); if (qs.overflow !== 'visible' && q.getBoundingClientRect().right <= W + 2) { recortado = true; break; } }   /* V12.66: si una caja que recorta (overflow) queda dentro de la pantalla, lo de dentro no se sale aunque una pastilla interior sea más larga */   // lo que se corta con «…» dentro de su caja no se sale: Daniel ve los puntos suspensivos
    if (r.right > W + 2 && !recortado && s.position !== 'fixed' && !e.closest('[style*="overflow-x"],.tabla-scroll')) {
      const k = 'd' + txt.slice(0, 40); if (!vistos.has(k)) { vistos.add(k); out.push(['desborda', txt.slice(0, 80)]); }
    }
  }
  // 5) lo marcado (pestaña, pastilla o botón elegido) nunca con fondo oscuro: solo borde naranja (Daniel, reporte 4abba0be)
  document.querySelectorAll('.active,.act,.on,.sel,[aria-selected="true"],[aria-pressed="true"]').forEach(e => {
    if (!e.offsetParent || e.closest('.bottom-nav,.mobile-nav,#sel-flotante,.toast,#busq-ov') || e.matches('.busq-linea')) return;
    const m = getComputedStyle(e).backgroundColor.match(/rgba?\(([\d.]+), ([\d.]+), ([\d.]+)(?:, ([\d.]+))?/); if (!m || (m[4] !== undefined && +m[4] < 0.5)) return;
    if ((0.299 * m[1] + 0.587 * m[2] + 0.114 * m[3]) / 255 < 0.35) { const t = 'Marcado con fondo oscuro: ' + (e.innerText || '').trim().slice(0, 40); if (!vistos.has(t)) { vistos.add(t); out.push(['marcado', t]); } }
  });
  // 6) botones de solo icono sin círculo ni borde alrededor (Daniel 13/10/2026)
  document.querySelectorAll('button,[role=button],.cli-icon-btn').forEach(e => {
    if (!e.offsetParent || e.closest('.bottom-nav,.mobile-nav,#sel-flotante,#busq-ov,.busq-linea,.modal,.drawer,.tb-seg') || /fab|report-bug|ai-fab|asist/i.test(e.id + ' ' + e.className)) return;
    const t = (e.innerText || '').trim(); if (t.length > 2 || /[a-z0-9áéíóúñ]/i.test(e.textContent || '') || e.matches('.dir-check,[role=checkbox]')) return;
    const s2 = getComputedStyle(e), bw = parseFloat(s2.borderTopWidth) || 0, bc = s2.borderTopColor, bg = s2.backgroundColor;
    const conBorde = bw > 0 && !/rgba\(.*,\s*0\)$/.test(bc) && bc !== 'transparent', conFondo = bg && !/rgba\(.*,\s*0\)$/.test(bg) && bg !== 'transparent' && bg !== getComputedStyle(e.parentElement).backgroundColor;
    if ((conBorde || conFondo) && !e.matches('.activo,.doc-cli-on')) { const k = 'Botón de icono con círculo/borde: ' + (t || e.title || e.getAttribute('aria-label') || '').slice(0, 30); if (!vistos.has(k)) { vistos.add(k); out.push(['circulo', k]); } }
  });
  // 4) la lupa siempre en un extremo de su línea (Daniel 13/10/2026)
  document.querySelectorAll('button[title="Buscar"], .busq-lupa, .emp-f-lupa').forEach(b => {
    if (!b.offsetParent || b.closest('#busq-ov,#busq-fab')) return;
    const q = b.getBoundingClientRect(); let f = b.parentElement; while (f && f.parentElement && f.getBoundingClientRect().width < 0.6 * f.parentElement.getBoundingClientRect().width) f = f.parentElement; if (!f) return;
    const mid = (q.top + q.bottom) / 2, hojas = [...f.querySelectorAll('*')].filter(x => x !== b && !b.contains(x) && !x.contains(b) && x.offsetParent && x.children.length === 0 && x.getBoundingClientRect().width > 0 && Math.abs((x.getBoundingClientRect().top + x.getBoundingClientRect().bottom) / 2 - mid) < 14);
    const der = hojas.some(x => x.getBoundingClientRect().left > q.right - 2), izq = hojas.some(x => x.getBoundingClientRect().right < q.left + 2);
    if (der && izq) { const t = 'Lupa en medio de su línea: ' + (f.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 50); if (!vistos.has(t)) { vistos.add(t); out.push(['lupa', t]); } }
  });
  // 5) (Daniel 15/12/2026, regla estricta) ningún texto se sale de su caja (tarjeta, fila con borde o fondo) ni de su desplegable
  const caja = e => { for (let n = e.parentElement; n && n !== document.body; n = n.parentElement) { const cs = getComputedStyle(n); if (/(auto|scroll|hidden)/.test(cs.overflowX)) return null; if (parseFloat(cs.borderLeftWidth) > 0 || parseFloat(cs.borderRightWidth) > 0 || (cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && cs.backgroundColor !== 'transparent')) return n; } return null; };
  const _cerr = [...document.querySelectorAll('details:not([open])')]; _cerr.forEach(d => d.open = true);   // también lo que está plegado
  try { if (window.cajaAjustar) window.cajaAjustar(document.body); } catch (e) {}   // lo que la app arregla sola al abrir, no cuenta
  document.querySelectorAll('body *').forEach(e => {
    if (!e.offsetParent || e.closest('#busq-ov,#busq-fab,svg,.nav,.mobile-tab-bar')) return;
    const propio = [...e.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim()); if (!propio && !/^(SELECT|INPUT)$/.test(e.tagName)) return;
    const c = caja(e); if (!c) return; const q = e.getBoundingClientRect(), r = c.getBoundingClientRect(); if (!q.width || !r.width) return;
    const fuera = q.right > r.right + 2 || q.left < r.left - 2 || e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === 'visible' && e.clientWidth > 0;
    if (fuera) { const t = 'Se sale de su caja: ' + (e.tagName + '.' + String(e.className || '').slice(0, 30) + ' ') + ((e.innerText || e.value || '').replace(/\s+/g, ' ').trim().slice(0, 50)); if (!vistos.has(t)) { vistos.add(t); out.push(['fuera_caja', t]); } }
  });
  // 6) (Daniel 18/12/2026, reporte 461f8b37: «así no hay dos iguales») un mismo bloque de cifras no sale dos veces en la pantalla:
  // si dos o más filas «etiqueta + importe» idénticas aparecen repetidas en la misma vista, es redundancia
  { const vista = document.querySelector('.view.active, .vista.activa, main') || document.body, cuenta = new Map();
    vista.querySelectorAll('.cm-row, .cm-doc-t, .fila, .imp-k, .cc-row').forEach(e => { if (!e.offsetParent || e.closest('.cm-desg,#busq-ov')) return;
      const t = (e.innerText || '').replace(/[+−-]?\d+\s*%/g, '')   /* sin los % de comparación */.replace(/\s+/g, ' ').trim(); if (t.length > 90 || !/\d[\d.,]*\s*€/.test(t) || !/[a-záéíóúñ]{3}/i.test(t)) return; cuenta.set(t, (cuenta.get(t) || 0) + 1); });
    const rep = [...cuenta.entries()].filter(([, n]) => n > 1).map(([t]) => t);
    if (rep.length >= 2) out.push(['duplicado', 'Bloque repetido en la misma pantalla: ' + rep.slice(0, 3).join(' | ').slice(0, 120)]); }
  // 7) (Daniel 18/12/2026: «quita las flechitas de desplegable/plegable») ninguna flecha de plegar en lo que se ve
  { const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let nd; while ((nd = tw.nextNode())) { const e = nd.parentElement; if (e && e.offsetParent && !e.closest('script,style') && /[▾▴▸▼▲]/.test(nd.nodeValue)) { const t = 'Flecha en el texto: ' + nd.nodeValue.trim().slice(0, 40); if (!vistos.has(t)) { vistos.add(t); out.push(['flecha_plegar', t]); } } } }
  document.querySelectorAll('summary, .cm-sec-t, h2, h3, select, button').forEach(e => { if (!e.offsetParent) return; for (const ps of ['::after', '::before']) { const c = getComputedStyle(e, ps).content || ''; if (/[▾▴▸▼▲►◂]/.test(c)) { const t = 'Flecha de plegar: ' + (e.innerText || '').trim().slice(0, 40); if (!vistos.has(t)) { vistos.add(t); out.push(['flecha_plegar', t]); } } } });
  // 8) (Daniel 14/12/2026: «en una tarjeta nunca dos etiquetas iguales») dos pastillas con el mismo texto dentro de la misma tarjeta (revisor 20/12)
  { const porTarjeta = new Map();
    document.querySelectorAll('body *').forEach(e => { if (!e.offsetParent || e.children.length || e.closest('#busq-ov,.nav,.mobile-tab-bar,select')) return;
      const t = (e.textContent || '').trim(); if (!t || t.length > 22 || !/[a-záéíóúñ]/i.test(t)) return;
      const cs = getComputedStyle(e); if (!/inline-(block|flex)|^flex$/.test(cs.display) || parseFloat(cs.borderTopLeftRadius) < 6 || ((cs.backgroundColor === 'rgba(0, 0, 0, 0)' || cs.backgroundColor === 'transparent') && !(parseFloat(cs.borderTopWidth) > 0))) return;
      const card = e.closest('[class*="card"],[class*="tarj"],.rec-item,li'); if (!card) return;
      const m = porTarjeta.get(card) || new Map(); const k = t.toLowerCase(); m.set(k, (m.get(k) || 0) + 1); porTarjeta.set(card, m); });
    porTarjeta.forEach(m => m.forEach((n, k) => { if (n > 1) { const t = 'Etiqueta repetida en una tarjeta: ' + k; if (!vistos.has(t)) { vistos.add(t); out.push(['etiqueta_repetida', t]); } } })); }
  // 9) (revisor 20/12: «Añadir» salía partido letra a letra en Impuestos) una sola palabra nunca se parte en varias líneas
  document.querySelectorAll('body *').forEach(e => { if (!e.offsetParent || e.closest('#busq-ov,svg')) return;
    const own = [...e.childNodes].filter(n => n.nodeType === 3 && n.nodeValue.trim()); if (own.length !== 1 || e.children.length) return;
    const t = own[0].nodeValue.trim(); if (/\s/.test(t) || t.length < 4 || !/^[A-Za-zÁÉÍÓÚÑáéíóúñ]+[.:]?$/.test(t)) return;
    const rg = document.createRange(); rg.selectNodeContents(own[0]); const tops = new Set([...rg.getClientRects()].filter(x => x.width > 1).map(x => Math.round(x.top)));
    if (tops.size > 1) { const k = 'Palabra partida: ' + t; if (!vistos.has(k)) { vistos.add(k); out.push(['palabra_rota', k]); } } });
  // 10) (Daniel 18/12/2026: «aparece una raya y no sé qué es cada cosa») ninguna fila de una lista con «—» en vez de su nombre (revisor 21/12: salía en Gastos y en Impuestos › Antes de cerrar)
  document.querySelectorAll('.ct-prov, .cc-fc-cli, .v2-cli, .fc-cliente').forEach(e => { if(!e.offsetParent) return; const t = (e.textContent || '').trim();
    if(/^[—–-]?$/.test(t) || /ayudante ocasional/i.test(t)) { const k = 'Fila sin nombre: ' + (e.closest('.ct-g, .factura-card-movil, .cc-fila-compacta')?.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 70); if(!vistos.has(k)) { vistos.add(k); out.push(['sin_nombre', k]); } } });
  // 11) (revisor 21/12) importes de 1.000 en adelante siempre con su punto de miles, igual en toda la app
  { const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let nd; while ((nd = tw.nextNode())) { const e = nd.parentElement; if (!e || !e.offsetParent || e.closest('script,style,.fc-obra,.cc-fc-obra,.v2-obra')) continue; const m = nd.nodeValue.match(/(?:^|[^\d.,])(\d{4,},\d{2}\s*€)/); if (m) { const t = 'Importe sin punto de miles: ' + m[1]; if (!vistos.has(t)) { vistos.add(t); out.push(['sin_miles', t]); } } } }
  // 12) (Daniel 23/12/2026: «la app visualmente tiene que verse de calidad; la calidad se logra con consistencia y sin fallos»)
  //     a) pastilla con hueco vacío (más ancha que su texto) o con el texto partido en dos líneas
  //     b) textos que se montan uno encima de otro
  //     c) pastillas de la misma clase con distinta altura en la misma pantalla
  //     d) la pantalla se puede mover de lado
  //     e) imagen rota
  { const esPast = e => { const cs = getComputedStyle(e); const pd = e.parentElement ? getComputedStyle(e.parentElement).display : ''; if (!(/^inline-(block|flex)$/.test(cs.display) || (/^(block|flex)$/.test(cs.display) && /flex|grid/.test(pd) && parseFloat(cs.borderTopLeftRadius) >= Math.min(e.getBoundingClientRect().height, 30) / 2 - 1)) || parseFloat(cs.borderTopLeftRadius) < 6) return false;   // un elemento dentro de una fila flexible es una pastilla aunque el navegador lo diga «block»
      const fondo = !(cs.backgroundColor === 'rgba(0, 0, 0, 0)' || cs.backgroundColor === 'transparent'), borde = parseFloat(cs.borderTopWidth) > 0 && !/rgba\(.*,\s*0\)$/.test(cs.borderTopColor);
      return (fondo || borde) && e.getBoundingClientRect().height < 60; };
    const alturas = new Map();
    document.querySelectorAll('span, b, i, small, div, label, a').forEach(e => { if (!e.offsetParent || e.closest('#busq-ov,.nav,.mobile-tab-bar,svg,select,.bottom-nav,.no-ajuste,canvas')) return;
      const t = (e.innerText || '').replace(/\s+/g, ' ').trim(); if (!t || t.length > 60 || e.querySelector('div,p,ul,li,table,button,input') || !esPast(e)) return;
      const cs = getComputedStyle(e), q = e.getBoundingClientRect(), inner = q.width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth);
      const rg = document.createRange(); rg.selectNodeContents(e); const rs = [...rg.getClientRects()].filter(x => x.width > 1);
      const tops = [...new Set(rs.map(x => Math.round(x.top)))].sort((a, b) => a - b).filter((v, i, arr) => i === 0 || v - arr[i - 1] > 6);
      const ancho = rs.length ? Math.max(...rs.map(x => x.right)) - Math.min(...rs.map(x => x.left)) : 0;
      if (tops.length > 1) { const k = 'Pastilla en dos líneas: ' + t.slice(0, 50); if (!vistos.has(k)) { vistos.add(k); out.push(['pastilla_partida', k]); } }
      else if (ancho && inner - ancho > 10 && !/justify-content:\s*(center|space)/.test(e.getAttribute('style') || '') && cs.textAlign !== 'center' && cs.justifyContent !== 'center') { const k = 'Pastilla con hueco vacío (' + Math.round(inner - ancho) + ' px): ' + t.slice(0, 50); if (!vistos.has(k)) { vistos.add(k); out.push(['pastilla_hueco', k]); } }
      const cl = String(e.className || '').trim().split(/\s+/).filter(c => !/^(on|act|active|sel|cc-[a-z]+|tp-.*)$/.test(c)).sort().join('.'); if (cl && tops.length === 1) { const h = Math.round(q.height); const m = alturas.get(cl) || new Map(); m.set(h, (m.get(h) || 0) + 1); alturas.set(cl, m); } });
    alturas.forEach((m, cl) => { const hs = [...m.keys()]; if (hs.length > 1 && Math.max(...hs) - Math.min(...hs) > 3) { const k = 'Pastillas «' + cl.slice(0, 40) + '» con alturas distintas: ' + hs.sort((a, b) => a - b).join(', ') + ' px'; if (!vistos.has(k)) { vistos.add(k); out.push(['altura_distinta', k]); } } });
    // b) textos montados: hojas con texto propio dentro de la misma tarjeta cuyos rectángulos se pisan
    const grupos = new Map();
    document.querySelectorAll('body *').forEach(e => { if (!e.offsetParent || e.closest('#busq-ov,svg,.nav,.mobile-tab-bar,.bottom-nav,canvas,.no-ajuste,select,option')) return;
      if (![...e.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim())) return; const cs = getComputedStyle(e); if (cs.position === 'fixed' || cs.position === 'sticky') return;
      const g0 = e.closest('.cm-tile,[class*="card"],.drawer-body,.panel,li,details,tr') || document.body;
      // lo que está recortado (puntos suspensivos, cajas con overflow oculto) solo cuenta hasta donde se ve
      let cl = null; for (let q = e; q && q !== document.body; q = q.parentElement) { const qs = getComputedStyle(q); if (qs.overflowX !== 'visible' || qs.overflowY !== 'visible') { const r = q.getBoundingClientRect(); cl = cl ? {left: Math.max(cl.left, r.left), right: Math.min(cl.right, r.right), top: Math.max(cl.top, r.top), bottom: Math.min(cl.bottom, r.bottom)} : {left: r.left, right: r.right, top: r.top, bottom: r.bottom}; } if (q === g0) break; }
      const rg = document.createRange(); rg.selectNodeContents(e); const rs = [...rg.getClientRects()].map(x => cl ? {left: Math.max(x.left, cl.left), right: Math.min(x.right, cl.right), top: Math.max(x.top, cl.top), bottom: Math.min(x.bottom, cl.bottom)} : x).map(x => ({...x, left: x.left, right: x.right, top: x.top, bottom: x.bottom, width: x.right - x.left, height: x.bottom - x.top})).filter(x => x.width > 2 && x.height > 4); if (!rs.length) return;
      const g = e.closest('.cm-tile,[class*="card"],.drawer-body,.panel,li,details,tr') || document.body; (grupos.get(g) || grupos.set(g, []).get(g)).push([e, rs]); });
    grupos.forEach(L => { if (L.length > 80) L = L.slice(0, 80);
      for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const [a, ra] = L[i], [b, rb] = L[j]; if (a.contains(b) || b.contains(a)) continue;
        for (const x of ra) for (const y of rb) { const w = Math.min(x.right, y.right) - Math.max(x.left, y.left), h = Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top);
          if (w > 3 && h > 4 && w * h > 0.3 * Math.min(x.width * x.height, y.width * y.height)) { const k = 'Textos montados: «' + (a.innerText || '').trim().slice(0, 30) + '» y «' + (b.innerText || '').trim().slice(0, 30) + '»'; if (!vistos.has(k)) { vistos.add(k); out.push(['solape', k]); } } } } });
    const se = document.scrollingElement; if (se && se.scrollWidth > innerWidth + 2) out.push(['scroll_lateral', 'La pantalla se mueve de lado: ' + se.scrollWidth + ' px de ancho para ' + innerWidth]);
    { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n; while ((n = w.nextNode())) { const m = /[\u{1F300}-\u{1FAFF}\u2600-\u26FF\u2709\u270E\u270F\u2705\u274C]/u.exec(n.nodeValue || ''); const pe = n.parentElement; if (!m || !pe || !pe.offsetParent || pe.closest('textarea,input,select,option,script,style')) continue; const k = 'Emoji en la pantalla: ' + m[0] + ' en «' + (n.nodeValue || '').trim().slice(0, 30) + '»'; if (!vistos.has(k)) { vistos.add(k); out.push(['emoji', k]); } } }   // V16.20 (Daniel 23/12: «¿por qué salen esos emojis si no hay emojis en toda la app?»)
    document.querySelectorAll('img').forEach(im => { if (im.offsetParent && im.complete && im.naturalWidth === 0 && im.getAttribute('src')) { const k = 'Imagen rota: ' + im.getAttribute('src').slice(-60); if (!vistos.has(k)) { vistos.add(k); out.push(['imagen_rota', k]); } } }); }
  // 13) (reporte de Daniel 27/12/2026: «¿por qué sale esa etiqueta así con ese borde? … ni las flechitas ni esos bordes») una etiqueta con fondo nunca va metida en otro recuadro con borde
  document.querySelectorAll('span, b, small, label, a').forEach(e => { if (!e.offsetParent || e.closest('#busq-ov,.nav,.mobile-tab-bar,.bottom-nav,svg')) return;
    const cs = getComputedStyle(e); if (!/inline/.test(cs.display) || parseFloat(cs.borderTopLeftRadius) < 4 || cs.backgroundColor === 'rgba(0, 0, 0, 0)' || cs.backgroundColor === 'transparent') return;
    const t = (e.innerText || '').trim(); if (!t || t.length > 30) return; const p = e.parentElement; if (!p) return; const ps = getComputedStyle(p);
    const borde = parseFloat(ps.borderTopWidth) > 0 && !/rgba\(.*,\s*0\)$/.test(ps.borderTopColor) && ps.borderTopStyle !== 'none';
    if (borde && p.getBoundingClientRect().height < 60 && (p.innerText || '').trim() === t) { const k = 'Etiqueta dentro de un recuadro con borde: ' + t; if (!vistos.has(k)) { vistos.add(k); out.push(['etiqueta_recuadro', k]); } } });
  // 14) (Daniel 06/11/2026: «solo debe haber un formato de fecha, dd/mm/aa, el de la app»; reporte ee2e84a3 del 28/12: «¿por qué sale la fecha en ese formato?»)
  //     ninguna fecha con el año en 4 cifras en lo que pinta la app (las notas escritas a mano dentro de una tarea no cuentan)
  { const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let nd; while ((nd = tw.nextNode())) { const e = nd.parentElement; if (!e || !e.offsetParent || e.closest('script,style,#busq-ov,.rec-desc,.rec-nota,.rec-notas,.gp-nota,[contenteditable=true],.visor-doc')) continue;
      const m = /\b\d{1,2}\/\d{1,2}\/(19|20)\d\d\b/.exec(nd.nodeValue || ''); if (!m) continue; const t = 'Fecha con el año en 4 cifras: ' + (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 70); if (!vistos.has(t)) { vistos.add(t); out.push(['fecha_formato', t]); } } }
  // 15) (revisor 30/12: V16.29 dejó «último 04 dic 2026», «Antes del 03 feb 2027», «12 dic» en Tareas): ninguna fecha con el nombre del mes abreviado
  { const tw = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let nd; while ((nd = tw.nextNode())) { const e = nd.parentElement; if (!e || !e.offsetParent || e.closest('script,style,#busq-ov,.rec-desc,.rec-nota,.rec-notas,.gp-nota,[contenteditable=true],.visor-doc,.calendar-day-head,.c2-nav')) continue;
      const m = /\b\d{1,2}\.? (ene|feb|mar|abr|may|jun|jul|ago|sept?|oct|nov|dic)\.?(?![a-záéíóú])/i.exec(nd.nodeValue || ''); if (!m) continue; const t = 'Fecha con el nombre del mes: ' + (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 70); if (!vistos.has(t)) { vistos.add(t); out.push(['fecha_formato', t]); } } }
  // 16) (revisor 02/01/2027: el 2 de enero Gastos › Resumen y Economía abrían en el periodo nuevo, todo a 0 €): un recuadro con 3 o más importes y todos a 0 € es un periodo vacío o datos sin cargar
  { const g = new Map(); document.querySelectorAll('div, span, b, td').forEach(e => { if (!e.offsetParent || e.children.length || e.closest('#busq-ov,.nav,.bottom-nav')) return; const t = (e.innerText || '').trim(); if (!/^[+−-]?\s?[\d.]+(,\d\d)? ?€$/.test(t)) return;
      const c = e.closest('.kpi-strip,.e2-card,[class*="card"],.panel,section') || document.body; const v = g.get(c) || g.set(c, [0, 0]).get(c); v[0]++; if (/^[+−-]?\s?0(,00)? ?€$/.test(t)) v[1]++; });
    g.forEach(([n, z], c) => { if (n >= 3 && z === n) { const k = 'Todos los importes a 0 €: ' + (c.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 60); if (!vistos.has(k)) { vistos.add(k); out.push(['ceros', k]); } } }); }
  _cerr.forEach(d => d.open = false);
  _sinCss.remove();
  _plegados.forEach(d => d.open = false);
  _cvis.remove();
  if (_compacto) document.body.classList.add('tb-compacto');
  return out;
})()
