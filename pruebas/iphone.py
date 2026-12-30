import json, os, subprocess, sys, time, urllib.request, urllib.error
B='http://localhost:4444'; U=os.environ['UDID']; OUT='salida'; os.makedirs(OUT,exist_ok=True); R={}
def ped(m,p,b=None,t=120):
    q=urllib.request.Request(B+p,method=m,data=None if b is None else json.dumps(b).encode(),headers={'Content-Type':'application/json'})
    try: return json.load(urllib.request.urlopen(q,timeout=t))['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode()[:600])
S=None
for i in range(4):
    try:
        S=ped('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'Safari','platformName':'iOS','safari:useSimulator':True,'safari:deviceUDID':U}}},240); break
    except Exception as e: print('sesion',i,e); time.sleep(10)
if not S: sys.exit('No hay sesion con Safari')
P='/session/'+S['sessionId']; R['equipo']=S['capabilities']
def js(c,*a): return ped('POST',P+'/execute/sync',{'script':c,'args':list(a)})
def jsa(c): return ped('POST',P+'/execute/async',{'script':'const fin=arguments[arguments.length-1];(async()=>{'+c+'})().then(fin,e=>fin("ERROR "+(e.msg||e.message||e)))','args':[]})
def ve(u): ped('POST',P+'/url',{'url':u}); time.sleep(2); js(open('pruebas/revisa.js').read())
def el(s): return list(ped('POST',P+'/element',{'using':'css selector','value':s}).values())[0]
def toca(s): ped('POST',f'{P}/element/{el(s)}/click',{}); time.sleep(.6)
def escribe(s,t): ped('POST',f'{P}/element/{el(s)}/value',{'text':t}); time.sleep(.5)
def foto(n): time.sleep(.4); subprocess.run(['xcrun','simctl','io',U,'screenshot',f'{OUT}/{n}.png'],check=False,capture_output=True)
def paso(n,f):
    try: R[n]=f()
    except Exception as e: R[n]='FALLO '+str(e)[:500]; foto('fallo-'+n)
    print(n,'->',json.dumps(R[n],ensure_ascii=False)[:1500],flush=True)
ped('POST',P+'/timeouts',{'script':40000,'pageLoad':60000,'implicit':0})
L='http://localhost:8765/'
def arranque():
    ve(L); foto('01-inicio-vacio'); return js('return {ua:navigator.userAgent,ancho:innerWidth,alto:innerHeight,titulo:document.title,errs}')
def avisos():
    toca('[data-a=nuevo]'); foto('02-formulario'); escribe('#s00','6'); foto('03-teclado')
    foco=js('return document.activeElement.id'); toca('[data-a=guardar]'); v=js('return avisoVisto()'); foto('04-aviso')
    fechas=js("return ['f-fecha','f-hora'].map(i=>{const r=$(i).getBoundingClientRect(),c=$(i).closest('label').getBoundingClientRect();return [i,Math.round(r.width),Math.round(c.width),Math.round(r.height)]})")
    escribe('#s01','3'); toca('[data-a=cancelar]'); d=js('return [dlg.open,avisoVisto()]'); toca('.pie [data-a=cancelar]')
    return {'salta_a':foco,'aviso':v,'fechas':fechas,'descartar':d,'cerrado':not js('return dlg.open'),'errs':js('return errs')}
def demo():
    js("xs=[];pintar();document.querySelector('[data-a=demo]').click()"); jsa('await cargaCat()'); r=js('return barridoI()'); return {'problemas':r,'errs':js('return errs')}
def capturas():
    for i,t in enumerate(['inicio','partidos','stats','fisico','palas','catalogo','gastos','progreso']):
        js("cierra();tab=arguments[0];pintar();scrollTo(0,0)",t); foto(f'1{i}-{t}')
    return 'ok'
def filtros():
    js("cierra();cf=CF0();tab='catalogo';pintar();scrollTo(0,0)"); toca('[data-a=cfiltros]'); toca('#cfcuerpo [data-k=perfil][data-v=potencia]'); toca('#cfcuerpo [data-k=precio][data-v="200"]'); foto('20-filtros')
    b=js("return $('cver').textContent"); toca('#cver'); foto('21-filtrado'); c=js("return $('ccount').textContent"); js('scrollTo(0,0)'); toca('[data-a=cmarca][data-k=Adidas]'); foto('22-posibles')
    d=js("return document.querySelector('#cgrid h2').textContent"); js('scrollTo(0,0)'); toca('[data-a=cfborra]'); escribe('#cq','hack04'); foto('23-buscar')
    return [b,c,d,js("return $('ccount').textContent"),js('return errs')]
def oscuro():
    js("document.activeElement.blur();cfg.tema='brasa';tema();tab='inicio';pintar();scrollTo(0,0)"); foto('30-oscuro'); js("formulario()"); foto('31-oscuro-form'); js("cierra();cfg.tema='laser';tema()"); return 'ok'
def calentar():
    js("cierra();if(!demo)document.querySelector('[data-a=demo]')?.click();tab='inicio';pintar();if(!demo)document.querySelector('[data-a=demo]')?.click();cfg.well=true;tab='fisico';pintar();scrollTo(0,0)"); toca('[data-a=nivcal][data-k=pro]'); foto('50-fisico')
    js("$('cejs').open=true;document.querySelector('[data-k=\"ej-equilibrio\"]').scrollIntoView({block:'center'})"); toca('[data-k="ej-equilibrio"]'); time.sleep(1); foto('51-ejercicio-i'); i=js("return [document.querySelectorAll('.ipan .mun').length,mira($('vista'))]")
    js("scrollTo(0,0)"); toca('[data-a=ramp]'); time.sleep(1); foto('52-guia'); a=js("return document.querySelector('#guia .m2').getAttribute('d')"); time.sleep(.4); b=js("return document.querySelector('#guia .m2').getAttribute('d')")
    m=js("const g=$('guia'),o=[];R.L.forEach((e,i)=>{irR(i);const n=g.querySelector('.wnav').getBoundingClientRect();if(g.scrollWidth>g.clientWidth||n.bottom>innerHeight+1||g.scrollHeight>g.clientHeight+1)o.push([e.id,g.scrollHeight,g.clientHeight,Math.round(n.bottom),innerHeight])});return o")
    js("irR(R.L.findIndex(e=>e.id==='rotext'))"); time.sleep(1); foto('53-goma'); toca('#guia .ib'); foto('54-goma-i'); js("irR(R.L.findIndex(e=>e.id==='globo'))"); time.sleep(1); foto('55-globo'); toca('[data-a=rfin]')
    js("formWell()"); toca('dialog [data-k=dolor]'); js("document.querySelectorAll('[data-a=wdolor]')[7].click();$('w-int').scrollIntoView()"); foto('56-dolor'); w=js("return mira(dlg)"); js("cierra()")
    return {'panel':i,'se_mueve':a!=b,'no_cabe':m,'wellness':w,'errs':js('return errs')}
def entrenador():
    js("cierra();if(demo)document.querySelector('[data-a=salirdemo]')?.click();document.activeElement.blur();cfg.tema='laser';tema();tab='inicio';pintar();scrollTo(0,0)"); toca('[data-a=tab][data-k=entrenador]'); jsa('await cargaEj()'); time.sleep(1); foto('60-ejercicios'); n=js("return [EJE.length,mira($('vista'))]")
    toca('[data-a=epara][data-k=nino]'); foto('61-ninos'); toca('[data-a=ever]'); time.sleep(1.5); foto('62-ficha'); a=js("return document.querySelector('.pcap').textContent+document.querySelector('.ba').getAttribute('cx')+document.querySelector('[data-j=A]').getAttribute('transform')"); time.sleep(1); b=js("return document.querySelector('.pcap').textContent+document.querySelector('.ba').getAttribute('cx')+document.querySelector('[data-j=A]').getAttribute('transform')")
    f=js("cierra();const m=[];for(const e of EJE){fichaEj(e.id);const x=mira(dlg);if(x&&x.length)m.push([e.id,x])}cierra();return m.slice(0,8)")
    js("filtrosEj()"); foto('63-filtros'); js("cierra();ef=EF0();pintar();scrollTo(0,0)"); toca('[data-a=emas]'); foto('64-barra'); toca('[data-a=evista][data-k=montar]'); escribe('#snom','Prueba'); foto('65-montar'); js("document.activeElement.blur()"); toca('[data-a=spista]'); time.sleep(1); toca('#pt-go'); time.sleep(2); foto('66-pista'); t=js("return [$('pt-reloj').textContent,$('pt-go').textContent,$('guia').scrollWidth<=$('guia').clientWidth]")
    toca('#guia .wnav [data-a=ptfin]'); foto('67-notas'); toca('[data-a=nguarda]'); s=js("return JSON.stringify(sesiones)"); foto('68-sesiones'); js("['padel.ejfav','padel.sesiones','padel.sesborr','padel.pista'].forEach(k=>localStorage.removeItem(k));leeEntr()")
    return {'lista':n,'se_mueve':a!=b,'fichas_mal':f,'reloj':t,'guardada':s,'errs':js('return errs')}
def primeros():
    js("cierra();if(demo)document.querySelector('[data-a=salirdemo]')?.click();document.activeElement.blur();Object.keys(localStorage).filter(k=>k.startsWith('padel.')).forEach(k=>localStorage.removeItem(k));xs=[];niveles=[];entrenos=[];sesiones=[];palas=[];gastos=[];cfg={tema:'laser'};tab='inicio';pintar();scrollTo(0,0)"); foto('70-hola'); a=js("return mira($('vista'))")
    toca('[data-a=hola]'); toca('[data-a=hniv][data-k=intermedio]'); toca('[data-a=hmeta][data-k=mejorar]'); foto('71-sobre-ti'); b=js("return mira(dlg)"); toca('[data-a=ponhola]'); foto('72-inicio')
    toca('[data-a=nuevo]'); foto('73-corto'); toca('[data-a=fmodo][data-k=por]'); foto('74-por-jugar'); toca('[data-a=fmodo][data-k=ya]'); js("$('f-fmt').value='ame';$('f-fmt').dispatchEvent(new Event('change',{bubbles:true}))"); escribe('#s00','18'); escribe('#s01','14'); foto('75-americano'); js("document.activeElement.blur();$('f-mas').open=true;$('f-fis').open=true;$('f-mas').scrollIntoView()"); foto('76-detalles'); c=js("return mira(dlg)"); toca('[data-a=guardar]')
    d=js("return JSON.stringify([xs[0].fmt,xs[0].sets,cfg])"); foto('77-guardado'); js("cierra();xs=[];Object.keys(localStorage).filter(k=>k.startsWith('padel.')).forEach(k=>localStorage.removeItem(k));cfg={tema:'laser'};pintar()")
    return {'inicio':a,'sobre_ti':b,'form':c,'guardado':d,'errs':js('return errs')}
def liga():
    js("cierra();if(demo)document.querySelector('[data-a=salirdemo]')?.click();xs=[];tab='grupos';pintar()")
    a=jsa(r'''const P=ms=>new Promise(r=>setTimeout(r,ms)),K=s=>document.querySelector(s).click();
formCrear();$("g-n").value="Prueba iPhone";$("g-yo").value="Ana";K("[data-a=grcrearok]");for(let i=0;i<80&&!misGr.length;i++)await P(200);await P(800);cierra();
const g=misGr[0];for(const n of ["Berto","Carla","Dario"])await rpc("g_invitado",{p_grupo:g.id,p_nombre:n});await traeGr();
formulario();$("f-comp1").value="Berto";$("f-r1").value="Carla";$("f-r2").value="Dario";$("f-r2").dispatchEvent(new Event("input",{bubbles:true}));
["s00","s01","s10","s11"].forEach((i,n)=>$(i).value=[6,3,6,4][n]);return $("f-gr").innerText''')
    foto('40-liga-form')
    b=jsa(r'''const P=ms=>new Promise(r=>setTimeout(r,ms));document.querySelector("[data-a=guardar]").click();for(let i=0;i<60&&!/Elo/.test(TOAST.textContent);i++)await P(200);return TOAST.textContent''')
    js("tab='grupos';pintar();scrollTo(0,0)"); time.sleep(2); foto('41-ranking'); m=js("return mira($('vista'))")
    p={}
    for n,c in [('42-lista',"lgLista(misGr[0].id)"),('43-detalle',"lgDet(misGr[0].id,ligas[misGr[0].id].partidos[0].id)"),('44-corregir',"lgCorr(misGr[0].id,ligas[misGr[0].id].partidos[0].id)"),('45-ficha',"cierra();ficha(xs[0].id)")]:
        js(c); foto(n); p[n]=js("return mira(dlg)")
    z=jsa("cierra();await rpc('g_borrarme');guardaSes(null);guardaRecu('');misGr=[];return 'borrado'")
    return {'casilla':a,'aviso':b,'ranking':m,'ventanas':p,'limpieza':z,'errs':js('return errs')}
def real():
    ve('https://apps-diarias.github.io/Ese-eres-tu/'); time.sleep(5)
    a=jsa("const r=await navigator.serviceWorker.getRegistration();return {sw:r&&(r.active||r.installing||{}).state,caches:await caches.keys()}")
    g=jsa("const P=ms=>new Promise(r=>setTimeout(r,ms));tab='grupos';pintar();formCrear();$('g-n').value='Prueba';$('g-yo').value='Prueba';document.querySelector('[data-a=grcrearok]').click();for(let i=0;i<20&&!misGr.length;i++)await P(500);const n=misGr.length;await P(600);await rpc('g_borrarme');guardaSes(null);guardaRecu('');cierra();return {creado:n,errs}")
    return {'sin_conexion':a,'grupos':g}
for n,f in [('arranque',arranque),('avisos',avisos),('demo',demo),('capturas',capturas),('filtros',filtros),('oscuro',oscuro),("calentar",calentar),("entrenador",entrenador),("primeros",primeros),("liga",liga),('web_real',real)]: paso(n,f)
json.dump(R,open(OUT+'/resultado.json','w'),ensure_ascii=False,indent=1)
try: ped('DELETE',P)
except Exception: pass
