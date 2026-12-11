import { createClient } from "jsr:@supabase/supabase-js@2";
// V8 (09/12/2026, Daniel: sección Licitaciones para ver y controlar si el aviso funciona). Igual que V7 y además:
// - Pide el fichero sin caché (parámetro y cabeceras) porque desde el 30/11 devolvía siempre la misma versión.
// - Guarda en sistema licitaciones_estado el historial de las últimas 60 revisiones (fecha, páginas, entradas, entrada más nueva, coincidencias, tareas, error).
// - Si la entrada más nueva del fichero tiene más de 48 h, lo marca como fichero parado (la sección lo enseña en rojo) y crea una tarea una sola vez.
// - Body {cabecera:true} devuelve el principio del fichero para diagnosticar.
// V7: aviso automático de licitaciones de Fuente Obejuna y sus 14 pedanías desde el fichero abierto (ATOM) de la Plataforma de Contratación del
// Sector Público (perfiles del contratante, sin contratos menores); UNA tarea por licitación nueva en sistema (recordatorio, tema licitaciones).
// Acceso: x-exg-clave = exg_claves.licitaciones-vigilar. Body opcional: {prueba:true} no crea tareas; {horas:N}; {extra:["texto"]}.
const FEED = "https://contrataciondelestado.es/sindicacion/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom";
const FUERTES = ["FUENTE OBEJUNA", "ARGALLON", "CANADA DEL GAMO", "CARDENCHOSA", "LA CORONADA", "NAVALCUERVO", "OJUELOS ALTOS", "OJUELOS BAJOS", "LOS PANCHEZ", "PICONCILLO", "POSADILLA"];
const AMBIGUAS = ["CUENCA", "LOS MORENOS", "EL PORVENIR", "ALCORNOCAL", "OJUELOS"];
const J = { "Content-Type": "application/json" };
const resp = (o: unknown, s = 200) => new Response(JSON.stringify(o), { status: s, headers: J });
const norm = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toUpperCase();
const dec = (s: string) => s.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, "&");
const tag = (x: string, t: string) => { const m = x.match(new RegExp("<(?:[a-z-]+:)?" + t + "[^>]*>([\\s\\S]*?)</(?:[a-z-]+:)?" + t + ">", "i")); return m ? dec(m[1].replace(/<!\[CDATA\[|\]\]>/g, "").trim()) : ""; };
const sinCache = (u: string) => u + (u.includes("?") ? "&" : "?") + "_=" + Date.now();
const HDR = { "User-Agent": "Mozilla/5.0 EXG-licitaciones", "Accept": "application/atom+xml, application/xml, text/xml", "Cache-Control": "no-cache", "Pragma": "no-cache" };

// V9 (11/12/2026, Daniel: «quiero ver toda la información sin meterme en el pliego»): se lee la ficha de la licitación en la Plataforma
// y se guardan todos sus campos (etiqueta: valor) y los documentos, para enseñarlos enteros en la sección.
// V9 (11/12/2026, Daniel: «quiero ver toda la información sin meterme en el pliego»): la ficha sale del propio aviso de la Plataforma
// (la web de la Plataforma bloquea las lecturas automáticas). Se guardan todos los datos útiles y los enlaces a los pliegos.
const TIPO: Record<string, string> = { "1": "Suministros", "2": "Servicios", "3": "Obras", "21": "Gestión de servicios públicos", "31": "Concesión de obras", "40": "Colaboración público-privada", "7": "Administrativo especial", "8": "Privado", "50": "Patrimonial" };
const PROC: Record<string, string> = { "1": "Abierto", "2": "Restringido", "3": "Negociado sin publicidad", "4": "Negociado con publicidad", "5": "Diálogo competitivo", "6": "Contrato menor", "100": "Normas internas" };
const UNI: Record<string, string> = { MON: "meses", DAY: "días", ANN: "años", WEE: "semanas" };
function fichaDe(e: string) {
  const f: [string, string][] = []; const add = (k: string, v: string) => { if (v && v.trim()) f.push([k, v.trim()]); };
  const blq = (t: string) => (e.match(new RegExp("<cac:" + t + "[ >][\\s\\S]*?</cac:" + t + ">")) ?? [""])[0];
  const eur = (v: string) => v ? Number(v).toLocaleString("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " €" : "";
  add("Expediente", tag(e, "ContractFolderID"));
  const pp = blq("ProcurementProject");
  add("Objeto", tag(pp, "Name") || tag(e, "title"));
  const tc = tag(pp, "TypeCode"); add("Tipo de contrato", TIPO[tc] || tc);
  const pr = tag(blq("TenderingProcess"), "ProcedureCode"); add("Procedimiento", PROC[pr] || (pr ? "Código " + pr : ""));
  const bud = blq("BudgetAmount");
  add("Presupuesto sin IVA", eur(tag(bud, "TaxExclusiveAmount"))); add("Presupuesto con IVA", eur(tag(bud, "TotalAmount"))); add("Valor estimado", eur(tag(bud, "EstimatedOverallContractAmount")));
  const per = blq("PlannedPeriod"); const dm = per.match(/<cbc:DurationMeasure[^>]*unitCode="([A-Z]+)"[^>]*>([^<]+)</);
  add("Duración", dm ? dm[2] + " " + (UNI[dm[1]] || dm[1]) : [tag(per, "StartDate"), tag(per, "EndDate")].filter(Boolean).join(" a "));
  const loc = blq("RealizedLocation"); add("Lugar de ejecución", [tag(loc, "CityName"), tag(loc, "CountrySubentity")].filter(Boolean).join(", "));
  const cpvs = [...pp.matchAll(/<cbc:ItemClassificationCode[^>]*>([^<]+)</g)].map((m) => m[1]); add("CPV", [...new Set(cpvs)].join(", "));
  const dl = blq("TenderSubmissionDeadlinePeriod"); add("Fin de presentación", [tag(dl, "EndDate"), tag(dl, "EndTime").slice(0, 5)].filter(Boolean).join(" a las "));
  const g = blq("RequiredFinancialGuarantee"); if (g) add("Garantía", (tag(g, "AmountRate") ? tag(g, "AmountRate") + " %" : "") || eur(tag(g, "LiabilityAmount")));
  const crit = [...e.matchAll(/<cac:AwardingCriteria>[\s\S]*?<\/cac:AwardingCriteria>/g)].map((m) => tag(m[0], "Description") + (tag(m[0], "WeightNumeric") ? " (" + tag(m[0], "WeightNumeric") + ")" : "")).filter((x) => x.trim());
  add("Criterios de adjudicación", crit.slice(0, 8).join(" · "));
  add("Estado", ({ PUB: "En plazo", EV: "En evaluación", ADJ: "Adjudicada", RES: "Resuelta", ANUL: "Anulada", PRE: "Anuncio previo" } as Record<string, string>)[tag(e, "ContractFolderStatusCode")] || tag(e, "ContractFolderStatusCode"));
  const docs: { nombre: string; url: string }[] = [];
  for (const [t, n] of [["LegalDocumentReference", "Pliego administrativo"], ["TechnicalDocumentReference", "Pliego técnico"], ["AdditionalDocumentReference", "Documento adicional"]]) {
    for (const m of e.matchAll(new RegExp("<cac:" + t + ">[\\s\\S]*?</cac:" + t + ">", "g"))) { const u = tag(m[0], "URI"); if (u) docs.push({ nombre: n + (tag(m[0], "ID") ? " · " + tag(m[0], "ID") : ""), url: u }); }
  }
  return { ficha: f, docs: docs.slice(0, 12) };
}
Deno.serve(async (req: Request) => {
  const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
  let est: any = null; let prueba = false;
  const guardar = async (fila: Record<string, unknown>, extra: Record<string, unknown> = {}) => {
    if (prueba) return;
    const prev = est?.data ?? {};
    const historial = [fila, ...(Array.isArray(prev.historial) ? prev.historial : [])].slice(0, 60);
    const nuevo = { ...prev, ...extra, revisado: fila.fecha, historial };
    if (est) await db.from("sistema").update({ data: nuevo }).eq("id", est.id); else await db.from("sistema").insert({ tipo: "licitaciones_estado", data: nuevo });
  };
  try {
    const clave = req.headers.get("x-exg-clave") ?? "";
    const { data: k } = await db.from("exg_claves").select("valor").eq("nombre", "licitaciones-vigilar").maybeSingle();
    if (!clave || !k?.valor || clave !== k.valor) return resp({ error: "no autorizado" }, 401);
    let b: any = {}; try { b = await req.json(); } catch (_) { /* sin cuerpo */ }
    prueba = b.prueba === true || b.cabecera === true;
    if (typeof b.detalle_html === "string") {   // diagnóstico V9: texto de la ficha de una licitación
      const r = await fetch(b.detalle_html, { headers: { "User-Agent": HDR["User-Agent"] } });
      const t = await r.text();
      const txt = t.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi, " ").replace(/<[^>]+>/g, "\n").replace(/&nbsp;/g, " ").replace(/[ \t]+/g, " ").replace(/\n\s*\n+/g, "\n");
      const docs = [...t.matchAll(/href="([^"]*(?:GetDocument|documento|\.pdf)[^"]*)"[^>]*>([\s\S]*?)<\/a>/gi)].slice(0, 20).map((m) => [dec(m[1]), m[2].replace(/<[^>]+>/g, "").trim()]);
      return resp({ status: r.status, texto: txt.slice(0, 9000), docs });
    }
    if (b.cabecera === true) {
      const r = await fetch(sinCache(FEED), { headers: HDR });
      const t = await r.text();
      return resp({ status: r.status, cabeceras: Object.fromEntries(r.headers), inicio: t.slice(0, 2500) });
    }
    const fuertes = b.prueba === true ? FUERTES.concat((b.extra ?? []).map((x: string) => norm(String(x)))) : FUERTES;
    const { data: e0 } = await db.from("sistema").select("id,data").eq("tipo", "licitaciones_estado").maybeSingle(); est = e0;
    const desdeMs = b.horas ? Date.now() - Number(b.horas) * 36e5 : est?.data?.ultima ? Date.parse(est.data.ultima) : Date.now() - 3 * 864e5;
    let url: string | null = sinCache(FEED), paginas = 0, vistas = 0, maxUpd = desdeMs, parar = false, masAntigua = "", masNueva = "";
    const t0 = Date.now(); const halladas: any[] = []; let errorFeed = "";
    while (url && !parar && paginas < 60 && Date.now() - t0 < 110000) {
      const r = await fetch(url, { headers: HDR });
      if (!r.ok) { errorFeed = "El fichero de la Plataforma respondió " + r.status; break; }
      const xml = await r.text(); paginas++;
      for (const m of xml.matchAll(/<entry[ >][\s\S]*?<\/entry>/g)) {
        const e = m[0]; vistas++;
        const updTxt = tag(e, "updated"); const upd = Date.parse(updTxt);
        if (!masNueva) masNueva = updTxt; masAntigua = updTxt;
        if (upd && upd <= desdeMs) { parar = true; continue; }
        if (upd > maxUpd) maxUpd = upd;
        const org = tag(e.slice(e.search(/LocatedContractingParty/i) >= 0 ? e.search(/LocatedContractingParty/i) : 0), "Name");
        const titulo = tag(e, "title");
        const nOrg = norm(org), nAll = norm(org + " " + titulo);
        const esEla = /ENTIDAD LOCAL|\bE\.?L\.?A\.?\b/.test(nOrg);
        if (!(fuertes.some((o) => nAll.includes(o)) || (esEla && AMBIGUAS.some((o) => nOrg.includes(o))))) continue;
        const lk = dec((e.match(/<link[^>]*href="([^"]+)"/) ?? [])[1] ?? "");
        const plazo = tag((e.match(/<cac:TenderSubmissionDeadlinePeriod>[\s\S]*?<\/cac:TenderSubmissionDeadlinePeriod>/) ?? [""])[0], "EndDate");
        halladas.push({ ...fichaDe(e), id: tag(e, "id"), titulo, org, link: lk, plazo, cpv: tag(e, "ItemClassificationCode"), importe: tag((e.match(/<cac:BudgetAmount>[\s\S]*?<\/cac:BudgetAmount>/) ?? [""])[0], "TotalAmount") || tag(e, "TaxExclusiveAmount"), upd: new Date(upd).toISOString() });
      }
      const nx = xml.match(/<link[^>]*rel="next"[^>]*href="([^"]+)"/) ?? xml.match(/<link[^>]*href="([^"]+)"[^>]*rel="next"/);
      url = nx ? dec(nx[1]) : null;
    }
    const ahora = new Date().toISOString(); const hoy = ahora.slice(0, 10);
    const nuevaMs = masNueva ? Date.parse(masNueva) : 0;
    const parado = !!nuevaMs && Date.now() - nuevaMs > 48 * 36e5;
    if (errorFeed && !paginas) {
      await guardar({ fecha: ahora, ok: false, error: errorFeed, paginas: 0, vistas: 0, coincidencias: 0, creadas: 0 }, { error: errorFeed });
      return resp({ ok: false, error: errorFeed }, 502);
    }
    const creadas: string[] = [];
    if (!prueba) {
      for (const h of halladas) {
        const clv = "licitacion:" + h.id;
        const { data: ya } = await db.from("sistema").select("id").eq("tipo", "recordatorio").contains("data", { clave: clv }).maybeSingle();
        if (ya) { if (b.rellenar === true) { const { data: rr } = await db.from("sistema").select("data").eq("id", ya.id).single(); if (rr) await db.from("sistema").update({ data: { ...rr.data, licitacion: { ...(rr.data.licitacion || {}), ficha: h.ficha, docs: h.docs } } }).eq("id", ya.id); creadas.push("ficha:" + h.id); } continue; }
        const venc = h.plazo ? h.plazo.slice(0, 10) : hoy;
        const corto = ("Licitación " + h.org.replace(/ayuntamiento de /i, "") + ": " + h.titulo).slice(0, 70);
        const { error } = await db.from("sistema").insert({ tipo: "recordatorio", data: { tema: "licitaciones", clave: clv, titulo: "Licitación nueva de " + h.org + ": " + h.titulo, titulo_corto: corto, vence: venc, vence_tipo: "limite", estado: "pendiente", estado_rec: "por_tramitar", estado_desde: hoy, fuente: "Aviso automático de la Plataforma de Contratación (Daniel 25/11/2026)", falta: "Mirar el pliego y decidir si EXG presenta oferta antes del plazo", claves: ["licitacion", h.id], descripcion: "Órgano: " + h.org + (h.cpv ? " · CPV " + h.cpv : "") + (h.importe ? " · presupuesto " + h.importe + " €" : "") + (h.plazo ? " · plazo de presentación hasta " + h.plazo : " · sin plazo en el aviso"), licitacion: { organo: h.org, objeto: h.titulo, importe: h.importe ? Number(h.importe) : null, plazo: h.plazo || null, cpv: h.cpv || null, enlace: h.link, publicada: h.upd, ficha: h.ficha, docs: h.docs }, vinculos: [{ k: clv, url: h.link, auto: true, fecha: hoy, etiqueta: "Plataforma de Contratación: " + h.titulo.slice(0, 80) }] } });
        if (!error) creadas.push(h.id);
      }
      if (parado) {
        const clv = "licitaciones:fichero-parado:" + masNueva.slice(0, 10);
        const { data: ya } = await db.from("sistema").select("id").eq("tipo", "recordatorio").contains("data", { clave: clv }).maybeSingle();
        if (!ya) await db.from("sistema").insert({ tipo: "recordatorio", data: { tema: "licitaciones", clave: clv, titulo: "El aviso de licitaciones no recibe novedades desde el " + masNueva.slice(8, 10) + "/" + masNueva.slice(5, 7), titulo_corto: "Aviso de licitaciones sin novedades", vence: hoy, vence_tipo: "limite", estado: "pendiente", estado_rec: "por_tramitar", estado_desde: hoy, fuente: "Control automático de licitaciones-vigilar", falta: "Revisar el fichero de la Plataforma de Contratación", claves: ["licitacion", "licitaciones-vigilar"], descripcion: "La revisión de cada 3 horas funciona, pero el fichero de la Plataforma trae como más reciente una entrada del " + masNueva.slice(0, 16).replace("T", " ") + "." } });
      }
      await guardar({ fecha: ahora, ok: !errorFeed, error: errorFeed || null, paginas, vistas, mas_nueva: masNueva || null, coincidencias: halladas.length, creadas: creadas.length, parado },
        { ultima: new Date(maxUpd).toISOString(), paginas, vistas, mas_nueva: masNueva || null, parado, error: errorFeed || null });
    }
    return resp({ ok: true, prueba, paginas, entradas_leidas: vistas, entrada_mas_nueva: masNueva, entrada_mas_antigua: masAntigua, parado_por_fecha: parar, fichero_parado: parado, error_feed: errorFeed || null, coincidencias: halladas.length, tareas_creadas: creadas.length, halladas: prueba ? halladas.slice(0, 5) : undefined });
  } catch (e) {
    try { await guardar({ fecha: new Date().toISOString(), ok: false, error: String(e) }, { error: String(e) }); } catch (_) { /* nada */ }
    return resp({ ok: false, error: String(e) }, 500);
  }
});
