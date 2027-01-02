#!/usr/bin/env python3
"""Control de diseño EXG (guía de diseño de Daniel). deploy.sh lo ejecuta antes de publicar.
Solo bloquea lo NUEVO: lo que ya existía está en herramientas/lint_baseline.json (para repasarlo y vaciarlo).
Cada reporte de diseño de Daniel añade aquí su comprobación (regla 13 de la GUÍA DE DISEÑO EXG)."""
import re, sys, json, os
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHEROS = ['index.html', 'rentabilidad/rent.js']
BASE = os.path.join(RAIZ, 'herramientas', 'lint_baseline.json')
EXCEPCION_VISOR = ('if(s.u) css', "x.localName === 't') h += visorEsc")
FLECHAS = '▾▴▸◂▼▲►◄▶◀⌄⌃›‹'
REGLAS = [
 ('flecha', 'Sin flechas ni triángulos en filas (guía 2)', re.compile('[' + FLECHAS + ']')),
 ('subrayado', 'NI UN subrayado en la web (guía 2, decisión de Daniel 12/10/2026)', re.compile(r'text-decoration\s*:\s*underline|text-underline|<u[ >]|border-bottom\s*:\s*[^;"}]*dotted', re.I)),
 ('emoji', 'Sin emojis en la web (Daniel 18/10/2026: «odio los emojis»)', re.compile('[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u2714\u2716-\u27BF]')),
 ('tabla-en-rent', 'Sin <table> en las vistas móviles de rentabilidad (guía 3)', re.compile(r'<table', re.I)),
]
CSS_BLOQUE = re.compile(r'([^{};<>]{1,200})\{([^{}]{1,500})\}')
SEL = re.compile(r'(?<![\w-])(?:on|active|sel|selected|checked|activo|marcado)(?![\w-])|:checked', re.I)
FONDO_NARANJA = re.compile(r'(?<![\w-])background(?:-color)?\s*:\s*(?:var\(--orange\)|#e[0-9a-f]{5}|orange)(?![\w-])', re.I)
def relleno_naranja(txt, f):
    out = []
    for m in CSS_BLOQUE.finditer(txt):
        sel, cuerpo = m.group(1).strip(), m.group(2)
        if SEL.search(sel) and FONDO_NARANJA.search(cuerpo):
            out.append({'f': f, 'regla': 'relleno-naranja-en-seleccionado', 'txt': re.sub(r'\s+', ' ', sel)[-120:]})
    return out
# 16/10/2026 (reporte 906b6061, Daniel: «textos tan poco profesionales y tan chapuceros»): los textos de la web
# se escriben en registro profesional; nunca se copia literalmente cómo habla Daniel al dar instrucciones.
# Solo mira el código (se quitan los comentarios, donde sí se citan sus palabras).
COLOQUIAL = re.compile(r"\b(?:me toca|te toca|nos toca|cosas|de golpe|un montón|mogollón|follón|chapuz\w*|joder|coño|put[oa]s?|mierda|curro|pasta|guay|cutre|lo de abajo|lo de arriba|tu padre|mi padre|ya te digo|o sea|esta gente|la gente|gente pagada|lo de dos|lo de hoy|echan sus|se lleva|vs hoy|desgrav\w*|cobráis|lo que deja|que más dejan|limpio al año|limpio (?:para|real|tras|de la obra|de cada)|% limpio|para la familia|se podría hacer|se trabajaría|de qué trabajos sale|de dónde sale|\(la paga la empresa\)|\(la pagó la empresa\)|de quién es|elige de quién|sin dueño|le corresponde|les corresponde|lo tiene \w+|tiene que darle|tienes que|te faltan?|ya entregado|darle a|quítale|ponle|apúntalo)\b", re.I)   # 11/12/2026 (Daniel: «¿dónde coño se ha visto poner de quién es?», «pon Corresponde a MG»)   # 02/11/2026 (Daniel: «¿limpio? es neto»; «¿familia te parece lenguaje pro?»)   # 20/10/2026 (Daniel: «si hay una regla que dijimos hace poco, que no más cosas coloquiales»): frases del simulador
COLOQUIAL_MAY = re.compile(r"\bVale,|\bVale con\b|\bNO con\b|[>'`]\s*Lo que [a-záéíóúñ]|[>'`]\s*Cómo sale\s*[<'`]")   # 23/12/2026 (reporte e86b32b9): «Cómo sale» como título de un desplegable es coloquial   # 18/12/2026 (reporte 427f5a44, Daniel: «Lo que NOOOO · Recibido por mes»): títulos y etiquetas en registro profesional, nunca «Lo que…»
COMENT = re.compile(r'(^|[\s;{}(,])//.*$|/\*.*?\*/|<!--.*?-->')
def coloquial(txt, f):
    out = []
    for linea in txt.split('\n'):
        s = COMENT.sub(r'\1', linea)
        if 'base64,' in s: continue
        for m in list(COLOQUIAL.finditer(s)) + list(COLOQUIAL_MAY.finditer(s)):
                out.append({'f': f, 'regla': 'texto-coloquial', 'txt': s.strip()[max(0, m.start() - 60):m.end() + 60]})
    return out

# 18/12/2026 (Daniel: «son etiquetas, no frases; tiene que estar prohibido poner frases en las etiquetas»): una pastilla/etiqueta tiene como mucho 2 palabras y 16 letras
ETIQ = re.compile(r"\bimpPill\(\s*'([^']+)'")
def etiquetas(txt, f):
    out = []
    for m in ETIQ.finditer(txt):
        t = m.group(1).strip()
        if len(t) > 16 or len(t.split()) > 2:
            out.append({'f': f, 'regla': 'etiqueta-frase', 'txt': t})
    return out

# 20/12/2026 (revisor nocturno, normas de Daniel convertidas en comprobación): palabras que Daniel prohibió en lo que se ve
# 16/12 prioridades nunca «Normal»; 18/12 nunca «ayudante ocasional» ni botón «Sí es de la empresa»; 18/12 nunca decir que del banco «solo llegan los avisos»;
# 06/12 los días de un jornal con su fecha, nunca «N días antes de…»; 14/12 nada de «(no cuenta)» ni «en especie»; 08/12 la pestaña es «Particular», no «Particulares»
PROHIBIDAS = re.compile(r"(?-i:['\">`]\s*Normal\s*['\"<`])|ayudante ocasional|S[ií] es de la empresa|solo llegan los avisos|\b\d+ d[ií]as antes de\b|['\">`][^'\"<`]*\(no cuenta\)|['\">`][^'\"<`\n]*\ben especie\b[^'\"<`]*['\"<`]|>\s*Particulares\s*<", re.I)
def prohibidas(txt, f):
    out = []
    for linea in txt.split('\n'):
        s = COMENT.sub(r'\1', linea)
        if 'base64,' in s: continue
        for m in PROHIBIDAS.finditer(s):
            if '.test(' in s[max(0, m.start() - 40):m.start() + 5]: continue   # una expresión que BUSCA la palabra para quitarla no es texto que se ve
            out.append({'f': f, 'regla': 'palabra-prohibida', 'txt': s.strip()[max(0, m.start() - 60):m.end() + 60]})
    return out
DESC_PROHIBIDAS = 'Palabra que Daniel prohibió («Normal» en prioridades, «ayudante ocasional», «N días antes de», «(no cuenta)», «en especie», «Particulares»…)'
def hallazgos():
    out = []
    for f in FICHEROS:
        ruta = os.path.join(RAIZ, f)
        if not os.path.exists(ruta): continue
        out += relleno_naranja(open(ruta, encoding='utf-8').read(), f)
        out += coloquial(open(ruta, encoding='utf-8').read(), f)
        out += etiquetas(open(ruta, encoding='utf-8').read(), f)
        out += prohibidas(open(ruta, encoding='utf-8').read(), f)
        for n, linea in enumerate(open(ruta, encoding='utf-8').read().split('\n'), 1):
            for clave, _, rx in REGLAS:
                if clave == 'tabla-en-rent' and not f.endswith('rent.js'): continue
                if clave == 'subrayado' and any(e in linea for e in EXCEPCION_VISOR): continue   # el visor reproduce el formato propio de un documento ajeno
                if rx.search(linea):
                    out.append({'f': f, 'regla': clave, 'txt': re.sub(r'\s+', ' ', linea.strip())[:160]})
    return out
def cuenta(h):
    c = {}
    for x in h: c[x['f'] + '|' + x['regla']] = c.get(x['f'] + '|' + x['regla'], 0) + 1
    return c
DESC = {c: d for c, d, _ in REGLAS}
DESC['palabra-prohibida'] = DESC_PROHIBIDAS
DESC['etiqueta-frase'] = 'Etiqueta con una frase: máximo 2 palabras (Daniel 18/12)'
DESC['texto-coloquial'] = 'Texto coloquial en la web: escríbelo en registro profesional, no copies cómo lo dice Daniel (reporte 906b6061)'
DESC['relleno-naranja-en-seleccionado'] = 'Seleccionado = SOLO borde naranja, nunca relleno naranja (guía 1)'
def nombre_fila_plegada():
    # V12.51 (reporte 0768ff66): en la fila plegada el nombre del cliente se ve entero y solo su propio texto abre la ficha
    t = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html'), encoding='utf-8').read()
    m = re.search(r'\.cc-fc-bloque \.cc-fc-cli\{([^}]*)\}', t)
    ok = m and 'align-self:flex-start' in m.group(1) and 'cliAjustar' in t
    return [] if ok else [{'f': 'index.html', 'regla': 'nombre-fila-plegada', 'txt': m.group(0) if m else 'falta la regla .cc-fc-bloque .cc-fc-cli'}]
def hoja_movil():
    # V12.55: en el móvil ninguna ficha puede quedar tapada abajo: todas son hoja deslizante por encima de la barra
    t = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'index.html'), encoding='utf-8').read()
    ok = '.overlay:has(> .drawer){align-items:flex-end;padding:0;z-index:3200;}' in t and '@keyframes hoja-sube' in t
    return [] if ok else [{'f': 'index.html', 'regla': 'hoja-movil', 'txt': 'falta la hoja deslizante de las fichas en el móvil'}]
DESC['hoja-movil'] = 'Fichas en el móvil: hoja deslizante por encima de la barra de abajo, nada tapado (Daniel 25/10)'
DESC['nombre-fila-plegada'] = 'Fila plegada: el nombre del cliente en una línea con la letra ajustada para verse entero y solo su texto abre la ficha (reporte 0768ff66)'

def control_desglosable():
    # 06/12/2026 (Daniel: «todo es clicable, todo es desglosable» y «no más de 2 líneas»): en Control (ccMesCargar)
    # toda cifra se pinta con filaD (fila + su desglose); se prohíbe la fila suelta y los textos largos sin recortar a 2 líneas
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    m = re.search(r'async function ccMesCargar\(\)\{(.*?)\n\}\n', t, re.S)
    if not m: return [{'f': 'index.html', 'regla': 'dato-sin-desglose', 'txt': 'no se encuentra ccMesCargar'}]
    cuerpo = re.sub(r'//[^\n]*', '', m.group(1))
    for x in re.finditer(r'(?<![\w.])fila\(', cuerpo): out.append({'f': 'index.html', 'regla': 'dato-sin-desglose', 'txt': cuerpo[x.start():x.start() + 100]})
    if '-webkit-line-clamp:2' not in t or '.cm-doc-s>span' not in t: out.append({'f': 'index.html', 'regla': 'mas-de-2-lineas', 'txt': 'falta el recorte a 2 líneas de los textos de Control'})
    if '.cm-doc-s .cm-op{display:inline-flex' not in t or re.search(r'\.cm-doc-s>span(?!:first-child)', t): out.append({'f': 'index.html', 'regla': 'pastilla-estirada', 'txt': 'las etiquetas de reparto deben ir al ancho de su texto'})
    if '.imp-sim-esc-ing .imp-sim-fv i{color:var(--green)' not in t: out.append({'f': 'index.html', 'regla': 'color-signo', 'txt': 'los ingresos del simulador deben ir en verde'})
    for x in re.finditer(r'class="cm-(?:mini|sub)"[^>]*>([^<`$]{110,})', cuerpo): out.append({'f': 'index.html', 'regla': 'mas-de-2-lineas', 'txt': x.group(1)[:100]})
    return out
DESC['dato-sin-desglose'] = 'Control: toda cifra se toca y se desglosa (usar filaD con su detalle, nunca una fila suelta) (Daniel 06/12/2026, guía 16)'
DESC['pastilla-estirada'] = 'Pastillas siempre al ancho de su texto, nunca estiradas (guía 4; Daniel 06/12/2026)'
DESC['color-signo'] = 'Positivo (ingresos) en verde, negativo (gastos) en rojo (guía 5; Daniel 07/12/2026)'
DESC['mas-de-2-lineas'] = 'Ningún texto de más de 2 líneas (recorte a 2 líneas y textos cortos) (norma de Daniel, guía 8)'
def reportes_18_12():
    # Revisor 21/12: lo que Daniel pidió en sus reportes del 18/12 queda comprobado para que no vuelva
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'reporte-18-12', 'txt': txt})
    m = re.search(r'function filaCompactaDocHtml\(.*?\n\}\n', t, re.S)
    falta(m and 'cc-fc-te' not in m.group(0), 'la fila plegada de un documento tiene una sola disposición: el cobro siempre a la derecha (0d631a63)')
    i, j = t.find("filaD('Coste real para la empresa'"), t.find("filaD('Días totales trabajados'")
    falta(0 < j < i, '«Coste real para la empresa» va dentro de «+ Info» (c3533652)')
    falta("String(a).slice(-2), GPF.anio" in t, 'los años de Gastos, con sus dos últimas cifras (f809977b)')
    falta('gproAgrupar()' in t and '_gproAgrup = false' in t, 'Gastos por categoría sin agrupar por defecto y con su botón (1f738507)')
    falta('impSimGQuitar' in t and 'impSimGAnadir' in t, 'en el simulador los gastos previstos se cambian, se quitan y se añaden (3f990d59)')
    falta('body:has(.c2-toast) #report-bug-btn' in t, 'los botones flotantes no tapan «Deshacer»')
    return out
DESC['reporte-18-12'] = 'Algo que Daniel pidió en sus reportes del 18/12 ha desaparecido'
def normas_23_12():
    # Revisor 23/12: normas de pantalla de Daniel convertidas en comprobación (regla lint_normas_23dic)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-2', 'txt': txt})
    falta('--liq-banco:#1F9E86' in t, 'la liquidez va siempre en verde agua (#1F9E86, Daniel 22/12)')
    falta('Hay versión nueva' in t and 'recargarDeVerdad()">Actualizar' in t, 'al volver a la app, aviso «Hay versión nueva · Actualizar» (Daniel 04/11)')
    falta('>Mostrar más<' in t and 'Mostrar todas (' in t and 'Mostrar 6 más' not in re.sub(r'//[^\n]*', '', t), 'líneas de un documento: «Mostrar más» (sin el 6, reporte 02/11) y «Mostrar todas» (Daniel 02/11)')
    falta('.overlay:has(> .drawer){align-items:flex-end;padding:0;z-index:3200;}' in t, 'las fichas y ventanas siempre por encima de la barra de abajo (Daniel 26/11)')
    falta('.sort((a, b) => TB_PRIO.indexOf(a) - TB_PRIO.indexOf(b))' in t, 'prioridades combinadas siempre en orden Alta, Media, Baja (Daniel 22/12)')
    falta("'Hasta ' + fL(hasta)" in t and "'Desde ' + fL(c.fecha_inicio)" in t, 'Seguros: el actual «Hasta dd/mm» y el nuevo «Desde dd/mm» (Daniel 02/11)')
    # 16/12 (Daniel): seguros, préstamo, autónomos, SS, impuestos y agua son «gastos recurrentes», nunca «contrato» en lo que se ve
    for m in re.finditer(r"Nuevo contrato|Datos del contrato|Eliminar contrato|Contrato (?:guardado|eliminado)|' contratos'|hay contratos|sin contrato ·|contrato recurrente|nombre al contrato", re.sub(r'//[^\n]*', '', t)):
        out.append({'f': 'index.html', 'regla': 'norma-daniel-2', 'txt': '«contrato» en Gastos recurrentes: ' + m.group(0)})
    return out
DESC['norma-daniel-2'] = 'Una norma de pantalla de Daniel (nov-dic) ha desaparecido (regla lint_normas_23dic)'
def normas_24_12():
    # Revisor 24/12: normas de pantalla de Daniel convertidas en comprobación (regla lint_normas_24dic)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []; sc = re.sub(r'//[^\n]*', '', t)
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-3', 'txt': txt})
    falta('if(fin) fin.after(b); else c.appendChild(b);' in t and '<summary>Cálculo detallado</summary>' in t, '«Editar orden» abajo del todo y el desplegable de la Renta «Cálculo detallado» (Daniel 23/12)')
    falta("!/^HB-/i.test(String(d.numero || ''))" in t, 'Impuestos › Antes de cerrar: los apuntes HB del extracto nunca se ofrecen para otro trimestre (Daniel 23/12)')
    falta("typeof self.fetch === 'function' ? self.fetch : fetch" in t, 'Deshacer: la lectura previa va con la sesión de Supabase (Daniel 23/12)')
    falta(not re.search(r'>Emitida<', sc), 'las facturas nunca dicen «Emitida»: izquierda Terminado/Entregada, derecha el cobro (Daniel 23/12)')
    falta('nombresFlota.map(n => `<span class="tb-chip cc cc-purple">${n}</span>`)' in t, 'Trabajos: una pastilla por máquina, al ancho de su texto (Daniel 23/12)')
    falta('class="tb-l1b">${escHtml(j.trabajo)}' in t and ':not(.tb-l1):not(.tb-l1b)' in t, 'Trabajos: el trabajo siempre debajo del cliente, también plegado (Daniel 23/12)')
    falta('id="tb-comp"' in t and '<b>Total estimado</b>' in t, 'Trabajos › Pendientes: apartado fijo «Total estimado» (Daniel 31/10)')
    falta("'Desplegar todas' : 'Plegar todas'" in t and 'class="ie-pleg-lineas"' in t, 'Editor de documentos: botón fijo de plegar y desplegar todas las líneas (Daniel 21/10)')
    falta("&& !d.documento_siguiente_id);   // V12.66" in t and "d.fase_estado !== 'historico' && !d.documento_siguiente_id" in t, 'lo que ya pasó a otro documento no cuenta como pendiente en ningún sitio (Daniel 26/10 y 29/10)')
    falta('.sidebar{position:fixed !important;' in t, 'PC: la barra lateral siempre fija al hacer scroll (Daniel 26/10)')
    falta('data-plazo="7">1S<' in t and 'data-plazo="30">1M<' in t, 'filtros de plazo con textos cortos 1S, 1M… (Daniel 19/10)')
    falta('!d.periodo_fiscal && !d.enviado_gestor && (impGastoDeducible(d) > 0.004 || impIvaDeducible(d) > 0.004)' in t, 'Impuestos: un gasto ya mandado al gestor nunca se ofrece para otro trimestre ni se pregunta por gastos que no deducen nada (Daniel 20/10)')
    return out
DESC['norma-daniel-3'] = 'Una norma de pantalla de Daniel (oct-dic, 3.er bloque) ha desaparecido (regla lint_normas_24dic)'
def normas_25_12():
    # Revisor 25/12: normas de Daniel convertidas en comprobación (regla lint_normas_25dic)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []; sc = re.sub(r'//[^\n]*', '', t)
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-4', 'txt': txt})
    falta('CALLE INDUSTRIA 12' in t and not re.search(r'Industria,? (?:1[01]|s/n)\b', t, re.I), 'la dirección de la empresa es siempre Calle Industria 12, nunca 10, 11 ni s/n (Daniel 06/10)')
    falta(not re.search(r'<iframe[^>]*subir\.html', sc, re.I), 'nunca incrustar una página dentro de otra (subir.html dentro del asistente, Daniel 13/10)')
    falta('Ninguna me sirve: dejar en cola' in t, 'el asistente ofrece siempre «dejar en cola» además de sus propuestas (Daniel 13/10)')
    falta('data-c3-juntos' in t and 'c3Desplazar' in t and '>Mismo día</button>' in t, 'Planificación: al mover un trabajo que pisa otro siempre se pregunta Desplazar / Mismo día (Daniel 13/10)')
    return out
DESC['norma-daniel-4'] = 'Una norma de Daniel (oct, 4.º bloque) ha desaparecido (regla lint_normas_25dic)'
def normas_26_12():
    # Revisor 26/12: normas de Daniel (oct, 5.º bloque) convertidas en comprobación (regla lint_normas_26dic)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []; sc = re.sub(r'//[^\n]*', '', t)
    rp = os.path.join(RAIZ, 'rentabilidad', 'rent.js'); rj = open(rp, encoding='utf-8').read() if os.path.exists(rp) else ''
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-5', 'txt': txt})
    falta('${l.length} ${escHtml(tbGrupoNombre(k, d))}' in t, 'cabeceras de grupo: primero el número y luego estado e importe («17 Por entregar · 5.597 € sin IVA») (Daniel 31/10)')
    falta('<h3>Gastos por máquina</h3>' in t and not re.search(r'<button[^>]*>\s*Por (categoría|máquina)\s*</button>', sc), 'Gastos › Resumen: los dos apartados (categoría y máquina) sin botones para elegir (Daniel 31/10)')
    falta('function contadorLista(' in t and '.cnt-n{font-size:12px' in t, 'el total de una lista con el contador de Documentos: número pequeño a la izquierda, dinero a la derecha (Daniel 31/10 y 13/10)')
    falta("sb.rpc('avanzar_fase'" in t and 'restaura = ult && ult.tipo === tipo' in t, 'un trabajo es un solo documento que avanza y se puede volver atrás restaurando lo anterior (Daniel 14/10)')
    falta('.view > .docs-tabs[data-docs-tabs] + .panel' in t, 'Documentos: pestañas de tipo y lista en una sola tarjeta blanca (Daniel 13/10)')
    falta(r"/^gasto personal\s*[–-]\s*alberto/i.test(d.categoria || '')" in t, 'lo personal de Alberto no cuenta en ningún total de Economía (Daniel 09/10 y 13/10)')
    falta('class="seleccionar-todo-movil"' in t, '«Seleccionar todos» en su propia línea encima de la primera tarjeta, fuera de los filtros (Daniel 13/10)')
    falta("RENT.stepHoras(-0.5)" in rj and "h1(8 - hO)" in rj and 'Actualizar datos ·' not in re.sub(r'//[^\n]*', '', rj), 'Ren. obras: selector de horas operativas de media en media hora con la reserva hasta 8 h, sin «Actualizar datos ·…» (Daniel 13/10)')
    falta(not re.search(r'[Tt]e queda\b', sc) and not re.search(r'[Tt]e queda\b', re.sub(r'//[^\n]*', '', rj)), 'nunca «te queda»: «le queda a la empresa» (Daniel 08/10)')
    falta('<b id="ai-fab-n"></b>' in t and "'Revisar bandeja · '" in t and 'aiCopiarParaClaude(' in t, 'asistente: contador de la bandeja dentro del círculo, Revisar bandeja y Copiar para Claude (Daniel 07/10)')
    falta('.tp-albaran{color:' in t and '.tp-proforma{color:' in t and '.fc-tipo-albaran' in t, 'albarán, factura, proforma y presupuesto siempre de su color (Daniel 06/10)')
    falta('grid-auto-rows:calc(520px / var(--filas, 5))' in t and 'c3-leyenda' not in t, 'Planificación: calendario siempre del tamaño de un mes de 5 semanas y sin leyenda (Daniel 05/10)')
    falta(not re.search(r'(Compra por estimar|Seguro sin datos|ITV sin datos)', sc), 'Maquinaria: ningún chip sin dato («Compra por estimar», «Seguro sin datos», «ITV sin datos») (Daniel 23/11)')
    falta('Previsión del 4T' not in sc, 'Impuestos: un dato («Acumulado hasta hoy»), nunca la línea explicativa «Previsión del 4T a…» (Daniel 06/11)')
    falta(t.count('impSinJustificante') >= 4, 'Impuestos: «Antes de cerrar» y la lista de pendientes de justificante usan el mismo criterio (impSinJustificante), igual que Control (revisor 26/12)')
    falta("'A favor · se presenta ' + _plz" in t, 'Impuestos: con el total a favor nunca «Se paga» (Daniel 11/11; revisor 26/12)')
    falta("',' + d + '\\u00a0€'; }" in t, 'impEur con espacio fijo antes de € (el € nunca solo en otra línea; revisor 26/12)')
    falta(t.count('flParsear(m.fichaTecnica, m.name, m.itv_vence)') >= 4 and 'function flParsear(txt, nombre, itvVence)' in t, 'Flota: la ITV sale de flota.itv_vence, no de la «Próxima ITV» de la ficha (regla itv_de_la_ficha, revisor 26/12)')
    falta('vigente_hasta >= hoy' in t and 'const flChipSeguro' in t, 'Flota: una póliza terminada nunca se enseña como vigente; si no hay otra, «Seguro … vencido» (regla seguro_vigente, revisor 26/12)')
    return out
DESC['norma-daniel-5'] = 'Una norma de Daniel (oct, 5.º bloque) ha desaparecido (regla lint_normas_26dic)'
def normas_27_12():
    # Revisor 27/12: normas de Daniel (oct, 6.º bloque) convertidas en comprobación (regla lint_normas_27dic)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []; sc = re.sub(r'//[^\n]*', '', t)
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-6', 'txt': txt})
    i = t.find('id="view-control"'); j = t.find('<div class="view', i + 10); vc = t[i:j] if i > 0 else ''
    falta(vc and not re.search(r'<h3[^>]*>\s*Correo', vc), 'Control sin apartado de Correo: el correo se vigila por detrás y lo que pide algo va a Tareas (Daniel 19/10)')
    falta("'En pausa'" in t and "TB_ESTADOS = ['Pendiente', 'Empezado', 'Activo', 'En pausa'" in t, 'Trabajos: existe el estado «En pausa» y sigue en Activos (Daniel 31/10)')
    falta(not re.search(r'[Ll]o que retira|[Ll]o que cobran? (Rafa|Manolo)', sc) and "'Gasto personal ' + etq" in t, 'Rafa y Manolo: «Gasto personal», nunca «lo que retira» ni salario (Daniel 12/10)')
    for fn in ('function formatMoneda(', 'function costeEur('):
        k = t.find(fn); cuerpo = t[k:t.find('\n}', k) + 2] if fn == 'function formatMoneda(' else t[k:t.find('\n', k)]
        falta(k > 0 and "' €'" not in cuerpo and '\\u00a0€' in cuerpo, fn + ' con espacio fijo antes de € (el € nunca solo en otra línea; revisor 27/12)')
    k = t.find('const resaltar = t => escHtml(t)'); falta(k > 0 and '\\u00a0€' in t[k:t.find('\n', k)], 'notas de tareas: los importes resaltados llevan espacio fijo antes de € (revisor 27/12)')
    falta('summary .rec-fila > :is(.rec-pil,.rec-nueva){flex-shrink:0;}' in t, 'Tareas: en la fila plegada la fecha nunca se corta; se acorta el estado (revisor 27/12)')
    falta("TB_EST_TRAMITES.includes(j.estado)" in t and "'Hacer albarán'" in t and "'Hacer factura'" in t, 'Trámites: cada trabajo ofrece directamente hacer el albarán o la factura (Daniel 14/10)')
    return out
DESC['norma-daniel-6'] = 'Una norma de Daniel (oct, 6.º bloque) ha desaparecido (regla lint_normas_27dic)'
def normas_28_12():
    # Revisor 28/12 (reporte de Daniel 27/12: «ni las flechitas ni esos bordes»): lo que se toca (desplegables sin flecha .cm-sel) no lleva recuadro alrededor
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    for m in re.finditer(r'\.cm-sel(?:\.imp-rel)?\{([^}]*)\}', t):
        c = m.group(1)
        if re.search(r'border\s*:\s*(?!0|none)[^;]+', c) or re.search(r'background\s*:\s*var\(--paper\)', c):
            out.append({'f': 'index.html', 'regla': 'norma-daniel-7', 'txt': 'Desplegable sin flecha (.cm-sel) con recuadro: ' + c[:80]})
    return out
DESC['norma-daniel-7'] = 'Lo que se toca no lleva recuadro alrededor: ni flechitas ni bordes (reporte de Daniel 27/12, regla lint_normas_28dic)'
def normas_29_12():
    # Revisor 29/12 (Daniel 06/11: «solo debe haber un formato de fecha, dd/mm/aa»; reportes ee2e84a3 y 4afc1fef del 28/12)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []; sc = re.sub(r'//[^\n]*', '', t)
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-8', 'txt': txt})
    for m in re.finditer(r"\.split\('-'\)\.reverse\(\)\.join\('/'\)(?!\.replace\()", sc):
        out.append({'f': 'index.html', 'regla': 'norma-daniel-8', 'txt': 'Fecha dd/mm/aaaa (split-reverse sin acortar el año): ' + sc[max(0, m.start() - 60):m.start()].replace('\n', ' ')})
    for m in re.finditer(r"toLocaleDateString\('es-ES'\)", sc):
        ctx = sc[max(0, m.start() - 200):m.start()]
        if not re.search(r'cel\.|doc\.text|fecha_devengo', ctx): out.append({'f': 'index.html', 'regla': 'norma-daniel-8', 'txt': 'toLocaleDateString sin formato dd/mm/aa: ' + ctx[-70:].replace('\n', ' ')})
    falta('function fApp(' in t and 'function fechasCortas(' in t, 'Falta el formateador común fApp / fechasCortas (dd/mm/aa)')
    falta('Saldo según el aviso del banco' not in sc and 'Datos del banco hasta el' not in sc, 'Control: el saldo y el sello del banco son «Saldo fecha hora» y «Banco hasta fecha hora», nada más (reporte 28/12)')
    falta('class="cm-hero-det"' in t, 'Control: al tocar «Dinero en cuenta» se despliegan debajo los últimos movimientos del banco (reporte 28/12)')
    falta("g('Pagos pendientes de factura'" not in t and "g('Gastos pendientes de justificante'" not in t and "filaD('Pendientes de factura'" in t, 'Control: una sola fila «Pendientes de factura» (pagos sin factura y facturas que no valen), con el motivo debajo (reporte 28/12)')
    return out
DESC['norma-daniel-8'] = 'Un solo formato de fecha (dd/mm/aa) y Control compacto con «Pendientes de factura» en una fila (Daniel 06/11 y reportes 28/12, regla lint_normas_29dic)'
def normas_29_12b():
    # Revisor 29/12: normas de Daniel que decían «tiene que / solo debe / no puede…» y el revisor no veía (regla lint_normas_29dic_b)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    tj = open(os.path.join(RAIZ, 'tiempo', 'tiempo.js'), encoding='utf-8').read() if os.path.exists(os.path.join(RAIZ, 'tiempo', 'tiempo.js')) else ''
    th = open(os.path.join(RAIZ, 'tiempo.html'), encoding='utf-8').read() if os.path.exists(os.path.join(RAIZ, 'tiempo.html')) else ''
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-9', 'txt': txt})
    falta('Reparto recomendado' in t and 'Para qué sirve' in t and 'meses de gastos fijos' in t, 'Control: «Reparto recomendado» y el fondo de reserva con su objetivo (6 meses de gastos fijos) y para qué sirve (Daniel 22/12)')
    falta('(vMax - v) / rg' in t, 'Control: la franja de Posición neta usa toda la altura, escala de mínimo a máximo (Daniel 22/12)')
    falta('TB_LUGAR_SEP' in t, 'Nuevo trabajo: el Lugar se elige con pastillas, hasta 2 (Daniel 26/11)')
    falta(t.count('Logos') >= 1, 'Empresa: apartado Logos (Daniel 19/11)')
    falta('l/m²' in tj, 'Tiempo: en los 7 días salen los litros por metro cuadrado (Daniel 16/11)')
    falta('safe-area-inset-top' in th or 'safe-area-inset-top' in tj, 'Tiempo: lo de arriba no va pegado a la barra de estado del iPhone (Daniel 16/11)')
    falta('safe-area-inset-bottom' in t, 'La barra de abajo baja hasta el borde de la pantalla (Daniel 09/11)')
    falta(t.count('Imprimir en la oficina') >= 2, '«Imprimir en la oficina» también en los tres puntos de cada documento (Daniel 15/10)')
    falta('Total estimado' in t, 'Trabajos: «Total estimado» (Daniel 31/10)')
    return out
DESC['norma-daniel-9'] = 'Una norma de Daniel («tiene que», «solo debe»…) ha desaparecido (regla lint_normas_29dic_b)'
def normas_30_12():
    # Revisor 30/12: normas de Daniel que no se vigilaban (regla lint_normas_30dic y telefono_fijo_fuera)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    sc = re.sub(r'<style[\s\S]*?</style>', '', t)
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-10', 'txt': txt})
    for m in re.finditer(r"toLocale(?:Date)?String\('es-ES', ?\{[^}]*month: ?'(?:short|long)'[^}]*\}", sc):
        o = m.group(0)
        if 'day' in o and 'weekday' not in o and "month: 'long'" not in o and "month:'long'" not in o:
            out.append({'f': 'index.html', 'regla': 'norma-daniel-10', 'txt': 'Fecha con el nombre del mes («04 dic 2026»): tiene que ser dd/mm/aa: ' + sc[max(0, m.start() - 60):m.start()].replace('\n', ' ')})
    for m in re.finditer(r"getDate\(\) ?\+ ?' ' ?\+ ?MESES_(?:ABREV|CORTOS|CORTO_ES)\[", sc):
        ctx = sc[max(0, m.start() - 120):m.start()]
        if 'DIAS_SEMANA' not in ctx: out.append({'f': 'index.html', 'regla': 'norma-daniel-10', 'txt': 'Fecha «4 dic» hecha a mano: tiene que ser dd/mm: ' + ctx[-60:].replace('\n', ' ')})
    for f in ('index.html', 'subir.html', 'tiempo.html'):
        fp = os.path.join(RAIZ, f)
        if os.path.exists(fp) and re.search(r'957 ?58 ?40 ?84', open(fp, encoding='utf-8').read()): out.append({'f': f, 'regla': 'norma-daniel-10', 'txt': 'Sale el teléfono fijo 957 584 084 (en desuso: solo el móvil 670 983 221, Daniel 06/10)'})
    falta("rg.textContent = ' · ' + dm(ini) + ' – ' + dm(fin)" in t, 'Impuestos: «Simulador del trimestre · 01/10 – 31/12», el rango en el título y sin año (Daniel 13/11)')
    falta('Fijos' in t and 'Variables' in t, 'Simulador del trimestre: un recuadro con «Fijos X €» y «Variables Y €» (Daniel 13/11)')
    falta('imp-anio' in t, 'Impuestos › Trimestres: el año se elige con la pastilla «Año» (Daniel 26/10)')
    falta('A qué se va el dinero' not in sc, 'Gastos: título serio «Gastos», nunca «A qué se va el dinero» (Daniel 13/10)')
    falta("['otros', 'Otros']" not in t and "return 'otros'; }" not in t, 'Tareas: la categoría «Otros» no se usa; cada tarea en su apartado real (Daniel 02/11)')
    return out
DESC['norma-daniel-10'] = 'Fechas siempre dd/mm/aa (nunca «04 dic 2026»), sin el teléfono fijo, sin «Otros» en Tareas y normas de Impuestos/Gastos (regla lint_normas_30dic)'
def normas_31_12():
    # Revisor 31/12: normas de Daniel de oct-nov que no se vigilaban (regla lint_normas_31dic)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    rp = os.path.join(RAIZ, 'rentabilidad', 'rent.js'); rj = open(rp, encoding='utf-8').read() if os.path.exists(rp) else ''
    sc = re.sub(r'<style[\s\S]*?</style>', '', t)
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-11', 'txt': txt})
    falta('Coste por máquina' in t and 'Gastos financieros' in t, 'Gastos › Resumen: «Coste por máquina» y el préstamo dentro de «Gastos financieros» (Daniel 03/11)')
    falta('Análisis de gestión' in t, 'Economía: el «Análisis de gestión» no se quita (Daniel 02/11)')
    falta(not re.search(r'>\s*Normalizaci[oó]n\s*<', sc) and 'Préstamos' in t and 'Recurrentes' in t, 'Gastos: pestañas Lista, Proveedores, Resumen, Combustible, Préstamos y Recurrentes; «Normalización» no existe (Daniel 31/10)')
    falta('Camacho' in t, 'Combustible: las ofertas se comparan con la referencia García-Camacho (Daniel 22/10)')
    falta('valoracion_flota' in rj, 'Rentabilidad: lo invertido sale de Valor flota (valoracion_flota), no se pide otra vez (Daniel 14/10)')
    falta("Salario ' + nom" in rj and 'Coste real' in rj, 'Ren. obras: «Salario» de Rafa y Manolo y aparte su «Coste real» (Daniel 13/10 y 14/10)')
    falta('oportunidad' in rj, 'Ren. obras: el coste real lleva el coste de oportunidad de las horas perdidas (Daniel 14/10)')
    falta('Salario neto' in rj and 'Salario bruto' in rj and 'Coste para la empresa' in rj, 'Coste de personal: bruto, neto y coste calculados cada uno por su lado (Daniel 14/10)')
    falta('rt-nd' in rj, 'Ren. obras: lo que se despliega se abre tocando toda la línea (Daniel 13/10)')
    falta('Estamos en precio' in rj, 'Rentabilidad: «¿Estamos en precio?» una línea por máquina con su mínimo (Daniel 13/10)')
    falta('CON MÁQUINA' in t and 'AI_SUST' in t, 'Asistente: la línea propuesta va como en el albarán (mayúsculas, sustantivo, «CON MÁQUINA») (Daniel 13/10)')
    falta('abd09215' in t, 'Documentos pendientes: cabecera de una sola línea (Daniel 13/10)')
    falta('Rectificativa' in t and "'Por revisar'" in t, 'Documentos pendientes: todos los no cobrados, con Por revisar, Aceptado y Rectificativa (Daniel 06/10)')
    falta('(sin facturar)' in t, 'Pendiente de cobrar incluye lo de la Administración sin facturar, marcado «(sin facturar)» (Daniel 05/10)')
    falta('fca2991a' in t, 'Menú lateral sin hueco en medio: EXG y el usuario abajo con los apartados (Daniel 14/10)')
    falta('Dani: 100 € por día' in t, 'Horas de Dani: 100 € por día y los días anteriores al pago (Daniel 14/10)')
    falta('ceJor' in t, 'Empleado: con jornada parcial la diferencia En B / Con alta cambia (Daniel 01/11)')
    falta('2b34cc1b' in t, 'Todo apartado con título se puede plegar (Daniel 15/10)')
    m = re.search(r'select:not\(\.cm-sel select\)\{([^}]*)\}', t)
    falta(bool(m) and 'border:0' in m.group(1), 'Desplegables sin recuadro: ni flechitas ni bordes en ningún sitio (reporte de Daniel 27/12)')
    return out
DESC['norma-daniel-11'] = 'Normas de Daniel de oct-nov (Gastos, Economía, Ren. obras, Documentos pendientes, menú) que no se vigilaban (regla lint_normas_31dic)'
def normas_01_01():
    # Revisor 01/01/2027: normas de Daniel dichas con «quiere que / hay que / no quiere» que la regla normas_sin_comprobar no veía (regla lint_normas_01ene)
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-12', 'txt': txt})
    falta('id="imp-a-renta"' in t, 'Impuestos › IRPF anual: arriba y destacado lo que saldrá a pagar o a devolver en la Renta (Daniel 11/12)')
    falta('function tbDocPrevia' in t and "' línea' : ' líneas'" in t, 'Añadir un trabajo a un documento: bajo cada opción obra · fechas · nº de líneas y sus líneas al tocarla (Daniel 23/12)')
    falta('function impPeriodoDefecto' in t and 'anio = new Date().getFullYear(), $ = id' not in t, 'Impuestos: en el plazo de presentación abre el trimestre que se presenta (en enero el 4T del año anterior) y «Preparar para el gestor» usa el año elegido, no el de hoy (revisor 01/01/2027)')
    falta("['sl', 'Autónomo o SL']" in t, 'Dirección: pestaña que compara el neto como autónomo frente a SL (Daniel 14/10)')
    return out
DESC['norma-daniel-12'] = 'Normas de Daniel dichas con «quiere que / hay que» (IRPF anual con la Renta, previa al añadir un trabajo, autónomo frente a SL) (regla lint_normas_01ene)'
def normas_02_01():
    # Daniel 02/01/2027 (muy enfadado): sellos de fecha iguales en toda la app, sin pastillas inventadas para ordenar ni títulos que no aportan
    t = open(os.path.join(RAIZ, 'index.html'), encoding='utf-8').read(); out = []
    def falta(ok, txt):
        if not ok: out.append({'f': 'index.html', 'regla': 'norma-daniel-13', 'txt': txt})
    falta(not re.search(r'Banco hasta|Última actualización|Calculado con los correos', t), 'Sello de fecha siempre «Actualizado dd/mm/aa hh:mm» (Daniel 02/01/2027)')
    falta('Datos por completar' not in t, 'Sin el título «Datos por completar»: solo «Pendientes de factura» (Daniel 02/01/2027)')
    falta("[['fecha', 'Fecha'], ['comercio', 'Comercio']]" not in t, 'Ordenar con el icono de Ordenar, no con pastillas Fecha/Comercio (Daniel 02/01/2027)')
    return out
DESC['norma-daniel-13'] = 'Normas de Daniel del 02/01/2027: sellos «Actualizado», icono de Ordenar, sin títulos de más'
if __name__ == '__main__':
    h = hallazgos() + nombre_fila_plegada() + hoja_movil() + control_desglosable() + reportes_18_12() + normas_23_12() + normas_24_12() + normas_25_12() + normas_26_12() + normas_27_12() + normas_28_12() + normas_29_12() + normas_29_12b() + normas_30_12() + normas_31_12() + normas_01_01() + normas_02_01(); c = cuenta(h)
    if '--baseline' in sys.argv:
        json.dump(c, open(BASE, 'w'), indent=0); print('baseline guardada:', len(h)); sys.exit(0)
    if '--todo' in sys.argv:
        for x in h: print(x['regla'], x['f'], x['txt'])
    base = json.load(open(BASE)) if os.path.exists(BASE) else {}
    malos = [k for k, v in c.items() if v > base.get(k, 0)]
    if malos:
        print('❌ DISEÑO: se ha AÑADIDO algo que incumple la GUÍA DE DISEÑO EXG de Daniel (herramientas/lint_diseno.py --todo para ver dónde):')
        for k in malos:
            f, r = k.split('|'); print(' -', DESC[r], '| %s | antes %d, ahora %d' % (f, base.get(k, 0), c[k]))
        sys.exit(1)
    print('✓ Diseño: nada nuevo que incumpla la guía (por repasar de antes:', len(h), ')')
