/* revisa una raíz: valores raros, desbordes, botones pequeños e inputs que hacen zoom en iOS */
window.errs=window.errs||[];if(!window.__e){window.__e=1;addEventListener('error',e=>errs.push(e.message));addEventListener('unhandledrejection',e=>errs.push('rej '+(e.reason&&(e.reason.msg||e.reason.message)||e.reason)))}
window.mira=raiz=>{const p=new Set(),W=document.documentElement.clientWidth;
  if(/undefined|NaN|\[object/.test(raiz.innerText))p.add('valor raro');
  if(raiz.scrollWidth>raiz.clientWidth+1)p.add('desborda '+raiz.scrollWidth+'>'+raiz.clientWidth);
  raiz.querySelectorAll('*').forEach(e=>{if(e.closest('svg'))return;const r=e.getBoundingClientRect();if(!r.width)return;const s=e.closest('.cmarcas,.gente,.tabla,.seg');
    if(!s&&(r.right>W+1||r.left<-1))p.add('fuera: '+e.tagName+'#'+e.id+' '+Math.round(r.right)+' '+(e.textContent||'').trim().slice(0,25));
    if(e.tagName==='BUTTON'&&r.height<35.5&&!e.matches('.ib'))p.add('boton bajo '+Math.round(r.height)+' '+e.textContent.trim().slice(0,20));
    if(e.matches('input:not([type=checkbox]):not([type=color]):not([type=range]),select,textarea')){if(parseFloat(getComputedStyle(e).fontSize)<16)p.add('zoom iOS: '+e.id+' '+getComputedStyle(e).fontSize);const c=e.closest('label');if(c&&r.right>c.getBoundingClientRect().right+1)p.add('campo se sale: '+e.id)}});
  return [...p]};
window.barridoI=()=>{const o={};
  for(const t of ['inicio','partidos','stats','palas','progreso','gastos','ajustes','fisico','catalogo']){tab=t;pintar();const r=mira($('vista'));if(r.length)o[t]=r}
  const f=xs.filter(jugado).at(-1),D={form:()=>formulario(),editar:()=>formulario(f),ficha:()=>ficha(f.id),pala:()=>formPala(palas[0]),verpala:()=>verPala(palas[0].id),gasto:()=>formGasto(),entreno:()=>formEntreno(),well:()=>formWell(),nivel:()=>nivel(),reto:()=>retoNuevo(),metas:()=>retoMetas(),instalar:()=>instalar(),pasar:()=>pasar(f.id),filtros:()=>filtrosCat(),reco:()=>recoForm(),fichacat:()=>fichaCat(CAT[3].id),compara:()=>{ccmpL=CAT.slice(0,3).map(c=>c.id);compara()},crear:()=>formCrear(),unir:()=>formUnir('ABCD2345')};
  for(const k in D){try{D[k]();dlg.querySelectorAll('details').forEach(d=>d.open=true);const r=mira(dlg);if(dlg.getBoundingClientRect().top<0||dlg.getBoundingClientRect().bottom>innerHeight+1)r.push('ventana fuera de pantalla '+Math.round(dlg.getBoundingClientRect().top)+'..'+Math.round(dlg.getBoundingClientRect().bottom)+' de '+innerHeight);if(r.length)o['v:'+k]=r}catch(e){o['v:'+k]=['ERROR '+e.message]}cierra()}
  ccmpL=[];tab='inicio';pintar();return o};
window.avisoVisto=()=>{const r=TOAST.getBoundingClientRect(),e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return [TOAST.textContent,!TOAST.hidden&&TOAST.contains(e)]};
