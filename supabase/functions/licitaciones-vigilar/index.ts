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
        halladas.push({ id: tag(e, "id"), titulo, org, link: lk, plazo, cpv: tag(e, "ItemClassificationCode"), importe: tag((e.match(/<cac:BudgetAmount>[\s\S]*?<\/cac:BudgetAmount>/) ?? [""])[0], "TotalAmount") || tag(e, "TaxExclusiveAmount"), upd: new Date(upd).toISOString() });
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
        if (ya) continue;
        const venc = h.plazo ? h.plazo.slice(0, 10) : hoy;
        const corto = ("Licitación " + h.org.replace(/ayuntamiento de /i, "") + ": " + h.titulo).slice(0, 70);
        const { error } = await db.from("sistema").insert({ tipo: "recordatorio", data: { tema: "licitaciones", clave: clv, titulo: "Licitación nueva de " + h.org + ": " + h.titulo, titulo_corto: corto, vence: venc, vence_tipo: "limite", estado: "pendiente", estado_rec: "por_tramitar", estado_desde: hoy, fuente: "Aviso automático de la Plataforma de Contratación (Daniel 25/11/2026)", falta: "Mirar el pliego y decidir si EXG presenta oferta antes del plazo", claves: ["licitacion", h.id], descripcion: "Órgano: " + h.org + (h.cpv ? " · CPV " + h.cpv : "") + (h.importe ? " · presupuesto " + h.importe + " €" : "") + (h.plazo ? " · plazo de presentación hasta " + h.plazo : " · sin plazo en el aviso"), licitacion: { organo: h.org, objeto: h.titulo, importe: h.importe ? Number(h.importe) : null, plazo: h.plazo || null, cpv: h.cpv || null, enlace: h.link, publicada: h.upd }, vinculos: [{ k: clv, url: h.link, auto: true, fecha: hoy, etiqueta: "Plataforma de Contratación: " + h.titulo.slice(0, 80) }] } });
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
