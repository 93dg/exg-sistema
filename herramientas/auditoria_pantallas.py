# AUDITORÍA DE PANTALLAS (control de diseño renderizado). Basado en verif.py: prueba la web REAL con los datos REALES (solo lectura): sesión simulada de administrador, toda lectura de la base pasa por exg-prueba-lectura y nada se escribe.
# Uso: EXG_CLAVE=... python3 herramientas/verif.py [espera_ms] "js|nombre" ...  (capturas en /tmp/x_nombre.png). Necesita playwright + chromium.
import re,asyncio,threading,http.server,functools,sys,json,base64,time,urllib.request,os
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
threading.Thread(target=http.server.ThreadingHTTPServer(("",8768),functools.partial(Q,directory=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).serve_forever,daemon=True).start()
from playwright.async_api import async_playwright
import os
U="https://sshctqnpuolawtcujxkt.supabase.co";_cf=os.path.join(os.path.dirname(os.path.abspath(__file__)),".clave_lectura")
CL=os.environ.get("EXG_CLAVE") or (open(_cf).read().strip() if os.path.exists(_cf) else "")
if not CL:
    print("❌ Falta la clave de lectura para la auditoría de pantallas. Sácala con SQL: select valor from exg_claves where nombre='correo-adjuntos'; y guárdala en herramientas/.clave_lectura (no se sube al repo)"); sys.exit(1)   # exg_claves.correo-adjuntos
b64=lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
exp=int(time.time())+86400*30
user={"id":"00000000-0000-0000-0000-0000000000dg","email":"dg@exg.local","aud":"authenticated","role":"authenticated","user_metadata":{"rol":"admin"},"app_metadata":{}}
tok=b64({"alg":"HS256","typ":"JWT"})+"."+b64({"sub":user["id"],"email":user["email"],"exp":exp,"role":"authenticated","user_metadata":{"rol":"admin"}})+".x"
ses={"access_token":tok,"token_type":"bearer","expires_in":86400*30,"expires_at":exp,"refresh_token":"r","user":user}
def abrir(cuerpo):   # V11.63: hasta 4 intentos si el proxy corta la conexión (SSL EOF): sin esto la auditoría salía distinta en cada pasada
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(U+"/functions/v1/exg-prueba-lectura",data=cuerpo,headers={"x-exg-clave":CL,"Content-Type":"application/json"}),timeout=60)
        except urllib.error.HTTPError: raise
        except Exception:
            if i==3: raise
            time.sleep(1+i)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(**({'executable_path':'/opt/pw-browsers/chromium-1194/chrome-linux/chrome'} if __import__('os').path.exists('/opt/pw-browsers/chromium-1194/chrome-linux/chrome') else {}))
        ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=True,is_mobile=True)
        await ctx.add_init_script("localStorage.setItem('sb-sshctqnpuolawtcujxkt-auth-token',"+json.dumps(json.dumps(ses))+");")
        errs=[]
        bloqueadas=[]
        async def ruta(route,req):
            u=req.url
            if '/auth/v1/' in u:
                if 'user' in u: return await route.fulfill(status=200,content_type='application/json',body=json.dumps(user))
                return await route.fulfill(status=200,content_type='application/json',body=json.dumps(ses))
            # V15.75 (Daniel 18/12: «¿por qué el revisor no se da cuenta?»): las funciones de la base con parámetros (detalle_mes…) antes se bloqueaban y la revisión
            # veía esas partes vacías; ahora se piden como lectura (GET con los parámetros en la dirección): la base solo lo permite en funciones que no escriben
            _arg=None
            if req.method=='POST' and '/rest/v1/rpc/' in u and (req.post_data or '{}').strip() not in ('{}',''):
                try:
                    _o=json.loads(req.post_data)
                    if isinstance(_o,dict) and all(not isinstance(x,(dict,list)) for x in _o.values()): _arg=urllib.parse.urlencode({k:('' if x is None else str(x).lower() if isinstance(x,bool) else str(x)) for k,x in _o.items()})
                except Exception: _arg=None
            if req.method=='POST' and '/rest/v1/rpc/' in u and ((req.post_data or '{}').strip() in ('{}','') or _arg):
                u2=u+(('&' if '?' in u else '?')+_arg if _arg else ''); h=req.headers;cuerpo=json.dumps({"ruta":u2[len(U):],"range":h.get('range'),"prefer":None,"accept":h.get('accept')}).encode()
                def llamar2():
                    try:
                        r=abrir(cuerpo)
                        return r.status,r.read(),r.headers.get('content-type')
                    except urllib.error.HTTPError as e: return e.code,e.read(),'application/json'
                st,bd,ct=await asyncio.get_event_loop().run_in_executor(None,llamar2)
                return await route.fulfill(status=st,headers={'content-type':ct or 'application/json'},body=bd)
            if req.method!='GET':
                bloqueadas.append(req.method+' '+u.split('/rest/v1/')[-1][:60] if '/rest/v1/' in u else req.method+' '+u[:80])
                return await route.fulfill(status=200,content_type='application/json',body='[]')
            if '/rest/v1/' in u:
                h=req.headers;cuerpo=json.dumps({"ruta":u[len(U):],"range":h.get('range'),"prefer":h.get('prefer'),"accept":h.get('accept')}).encode()
                def llamar():
                    try:
                        r=abrir(cuerpo)
                        return r.status,r.read(),r.headers.get('x-content-range'),r.headers.get('content-type')
                    except urllib.error.HTTPError as e: return e.code,e.read(),None,'application/json'
                st,bd,cr,ct=await asyncio.get_event_loop().run_in_executor(None,llamar)
                hd={'content-type':ct or 'application/json'}
                if cr: hd['content-range']=cr
                return await route.fulfill(status=st,headers=hd,body=bd)
            return await route.continue_()
        await ctx.route(U+"/**",ruta)
        AUD=open(os.environ.get('AUD_JS') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'auditoria.js'),encoding='utf-8').read()
        res=[]
        async def tanda(vistas):   # V11.34: varias pestañas a la vez para revisar todas las pantallas sin pasar del tiempo del deploy
            pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
            await pg.goto('http://localhost:8768/index.html');await pg.wait_for_timeout(15000)
            for v in vistas:
                try:
                    vv,sub=(v.split(':')+[''])[:2]
                    await pg.evaluate("v=>{const b=document.querySelector('.nav button[data-view='+v+']')||document.querySelector('[data-view='+v+']'); if(b) b.click();}", vv)
                    if sub: await pg.wait_for_timeout(1500); await pg.evaluate(sub)
                    await pg.wait_for_timeout(22000 if ':' in v else 2500)
                    prev=-1; quieto=0; t0=time.time()
                    while time.time()-t0 < (40 if ':' in v else 20):   # espera a que la pantalla deje de cambiar (datos cargados)
                        n=await pg.evaluate("document.body.innerText.length")
                        quieto = quieto+1 if n==prev else 0
                        if quieto>=3: break
                        prev=n; await pg.wait_for_timeout(800)
                    # V15.63 (Daniel 15/12): una pantalla sin datos no se da por buena; se espera y si sigue vacía cuenta como fallo
                    lon="(v=>{const e=document.getElementById('view-'+v); return e && e.offsetParent!==null ? e.innerText.replace(/Cargando…|Cargando\\.\\.\\./g,'').trim().length : -1;})"
                    n=await pg.evaluate(lon+"('"+vv+"')")
                    for _ in range(12):   # hasta 60 s más: con 4 pestañas a la vez la carga puede tardar
                        if not (0<=n<60): break
                        await pg.wait_for_timeout(5000); n=await pg.evaluate(lon+"('"+vv+"')")
                    if 0<=n<60: res.append({'vista':v,'regla':'no_carga','txt':'La pantalla no cargó sus datos ('+str(n)+' letras)'})
                    await pg.evaluate("document.fonts.ready.then(()=>1)"); await pg.wait_for_timeout(600)   # V16.30: medir con las fuentes ya cargadas (los «partido en dos líneas» variaban de 22 a 29 entre pasadas)
                    r=await pg.evaluate(AUD)
                    for x in r: res.append({'vista':v,'regla':x[0],'txt':x[1]})
                except Exception as e: print('EVAL',v,str(e)[:200]); res.append({'vista':v,'regla':'error_revision','txt':'La revisión no pudo ejecutarse: '+str(e)[:120]})   # V15.75: un fallo de la propia revisión bloquea, nunca pasa como «todo bien»
            await pg.close()
        N=int(os.environ.get('TANDAS','4'))
        await asyncio.gather(*[tanda(VISTAS[k::N]) for k in range(N)])
        await b.close()
        return res
VISTAS_TODAS=['control','trabajos','planificacion',"trabestad:teSub('costes')",'economia','documentos','albaranes','proformas','facturas','presupuestos','gastospro','impuestos','clientes','flota','direccion','empresa','personal','archivos','entradas','gastosrec','proyectos','tarifas','calcempleado','ayuntamiento','reportes']   # correo necesita entrar en Google: se revisa en el revisor nocturno con la cuenta real   # V11.34: todas las pantallas (Empresa no se revisaba y por eso volvían las minúsculas)
VISTAS=[v for v in VISTAS_TODAS if not os.environ.get('SOLO') or v==os.environ.get('SOLO')]
DESC={'emoji':'Emoji en la pantalla: la app no lleva emojis (Daniel 23/12)','sin_nombre':'Fila de una lista sin nombre («—»): dice qué es (Daniel 18/12)','sin_miles':'Importe sin punto de miles (revisor 21/12)','etiqueta_repetida':'Dos etiquetas iguales en la misma tarjeta (Daniel 14/12)','palabra_rota':'Una sola palabra partida en varias líneas (revisor 20/12)','largo':'Texto largo (más de 70 letras): etiquetas y una línea por cosa','minuscula':'Texto que empieza en minúscula (todo texto empieza con mayúscula)','partido':'Texto corto partido en dos líneas','desborda':'Texto que se sale de la pantalla','circulo':'Botón de solo icono con círculo o borde alrededor','marcado':'Algo marcado con fondo oscuro (solo borde naranja)','lupa':'Lupa que no está en un extremo de su línea','no_carga':'Pantalla que no carga sus datos (no se puede revisar)','fuera_caja':'Texto que se sale de su caja (regla estricta, Daniel 15/12)','flecha_plegar':'Flecha de plegar/desplegar (prohibidas, Daniel 18/12)','error_revision':'La revisión de la pantalla falló (no se puede dar por buena)','duplicado':'El mismo bloque de cifras sale dos veces en la pantalla (Daniel 18/12)','correo_mayus':'Correo o enlace que sale con la primera letra en mayúscula (ponle class no-cap)','pastilla_hueco':'Pastilla con hueco vacío: más ancha que su texto (Daniel 23/12)','pastilla_partida':'Pastilla con el texto en dos líneas (Daniel 23/12)','solape':'Textos montados uno encima de otro (Daniel 23/12)','altura_distinta':'Pastillas iguales con distinta altura en la misma pantalla (consistencia, Daniel 23/12)','scroll_lateral':'La pantalla se mueve de lado (Daniel 23/12)','imagen_rota':'Imagen que no carga (Daniel 23/12)','etiqueta_recuadro':'Etiqueta dentro de un recuadro con borde (reporte de Daniel 27/12)','fecha_formato':'Fecha con el año en 4 cifras: un solo formato, dd/mm/aa (Daniel 06/11; reporte 28/12)'}
BASE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'auditoria_baseline.json')
res=asyncio.run(main())
c={}
for x in res: k=x['vista']+'|'+x['regla']; c[k]=c.get(k,0)+1
if '--todo' in sys.argv:
    for x in res: print(x['regla'],x['vista'],'|',x['txt'])
if '--baseline' in sys.argv:
    if os.path.exists(BASE) and '--nueva' not in sys.argv:
        old=json.load(open(BASE)); c={k:max(c.get(k,0),old.get(k,0)) for k in set(c)|set(old)}   # se guarda el máximo visto: una pantalla que tarda en cargar no rebaja la línea base
    json.dump(c,open(BASE,'w'),indent=0); print('baseline de pantallas guardada:',sum(c.values())); sys.exit(0)
# V15.63: el resultado de cada regla se guarda en Sistema › Reglas (cumple / no cumple) cuando se revisan todas las pantallas
if not os.environ.get('SOLO'):
    try:
        import urllib.request as _u
        _k=re.search(r'SUPABASE_ANON_KEY="([^"]+)"',open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','deploy.sh')).read()).group(1)
        _p={}
        for x in res: _p.setdefault(x['regla'],[]).append(x['vista']+': '+x['txt'])
        _rq=_u.Request(U+'/rest/v1/rpc/exg_reglas_visual',data=json.dumps({'p':_p}).encode(),headers={'apikey':_k,'Authorization':'Bearer '+_k,'Content-Type':'application/json'},method='POST')
        _u.urlopen(_rq,timeout=30).read()
    except Exception as e: print('aviso: no se guardó en Sistema › Reglas:',str(e)[:120])
base=json.load(open(BASE)) if os.path.exists(BASE) else {}
malos=[k for k,v in c.items() if v>(0 if k.split('|')[1] in ('minuscula','correo_mayus','lupa','marcado','circulo','fuera_caja','no_carga','duplicado','error_revision','flecha_plegar','palabra_rota','etiqueta_repetida','sin_nombre','sin_miles','pastilla_hueco','pastilla_partida','scroll_lateral','imagen_rota','emoji') else base.get(k,0))]   # V11.34: ninguna minúscula al principio, ni nueva ni de antes
if malos:
    print('❌ PANTALLAS: aparece algo nuevo que incumple la guía de Daniel (python3 herramientas/auditoria_pantallas.py --todo):')
    for k in malos:
        vi,r=k.split('|'); print(' -',DESC[r],'| vista',vi,'| antes',base.get(k,0),'ahora',c[k])
        for x in res:
            if x['vista']==vi and x['regla']==r: print('     ·',x['txt'])
    sys.exit(1)
print('✓ Pantallas: nada nuevo que incumpla la guía (por repasar de antes:',len(res),')')
