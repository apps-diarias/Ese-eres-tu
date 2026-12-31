const C='padel-v48', ESPERA=3000;
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll([new Request('./',{cache:'reload'}),'manifest-padel.json','marca.svg','marca-48.png','marca-180.png','marca-192.png','marca-512.png','marca-mask.png','catalogo-palas.json','ejercicios-padel.json','gimnasio.json','fuente-titulos.woff2','fuente-500.woff2','fuente-600.woff2','fuente-800.woff2','privacidad.html'])));self.skipWaiting()});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('padel-')&&n!==C).map(n=>caches.delete(n)))).then(()=>clients.claim())));
/* Red primero, pero si tarda más de 3 s (mala cobertura en el club) se usa la copia guardada.
   La descarga sigue en segundo plano y actualiza la copia para la próxima vez. */
self.addEventListener('fetch',e=>{
  /* solo lo de la app: lo de otros servidores va directo y no se guarda */
  if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin)return;
  /* la página se pide siempre a la web: sin esto, el navegador podía dar la de hace 10 minutos */
  const red=e.request.mode==='navigate'?fetch(e.request,{cache:'no-cache'}):fetch(e.request);
  e.waitUntil(red.then(r=>{if(r.ok){const x=r.clone();return caches.open(C).then(c=>c.put(e.request,x))}}).catch(()=>{}));
  e.respondWith(new Promise(ok=>{
    let hecho=false;const da=r=>{if(!hecho&&r){hecho=true;ok(r)}};
    const copia=()=>caches.match(e.request,{ignoreSearch:true});
    const t=setTimeout(()=>copia().then(da),ESPERA);
    red.then(r=>{clearTimeout(t);da(r)}).catch(()=>{clearTimeout(t);copia().then(c=>da(c||Response.error()))});
  }));
});
