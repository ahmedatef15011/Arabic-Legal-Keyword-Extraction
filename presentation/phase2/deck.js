// R = results injected by build.py. Every number in [data-v] and every chart is read from it.
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const get=p=>p.split('.').reduce((o,k)=>o?.[k.replace(/~/g,'.')],R);
const f1=x=>Number(x).toFixed(1).replace('-','−'),sgn=x=>(x>0?'+':'')+f1(x);
$$('[data-v]').forEach(e=>{const v=get(e.dataset.v);if(v==null)throw Error('missing '+e.dataset.v);e.textContent=e.dataset.f==='two'?v.toFixed(2):e.dataset.f==='s'?sgn(v):e.dataset.f==='n'?v.toLocaleString('en'):f1(v)});
// horizontal bars: data-bars='[["label","path","class"],...]' data-max
$$('[data-bars]').forEach(e=>{const max=+e.dataset.max,w=+(e.dataset.w||900);e.classList.add('bars');
  e.innerHTML=JSON.parse(e.dataset.bars).map(([l,p,c],i)=>`<div>${l}</div><div class="barw"><div class="bar ${c}" style="width:${get(p)/max*w}px;transition-delay:${i*.12}s"></div><span>${get(p).toFixed(2)}</span></div>`).join('')});
const slides=$$('.slide');let cur=0,step=0,pw=null,t0=null;
slides.forEach((s,i)=>{if(i)s.insertAdjacentHTML('beforeend',`<div class="foot"><span>${s.dataset.src||''}</span><span>${i+1}</span></div>`)});
const steps=s=>Math.max(0,...$$('[data-step]',s).map(e=>+e.dataset.step));
const onEnter={};
function show(n,st=0){n=Math.max(0,Math.min(slides.length-1,n));const ch=n!==cur||!slides[n].classList.contains('on');
  slides.forEach((s,i)=>s.classList.toggle('on',i===n));cur=n;step=st;
  $$('[data-step]',slides[n]).forEach(e=>e.classList.toggle('in',+e.dataset.step<=st));
  $('#bar').style.width=(n+1)/slides.length*100+'%';history.replaceState(null,'','#'+(n+1));
  if(ch)onEnter[slides[n].id]?.(slides[n]);presenter()}
const next=()=>step<steps(slides[cur])?show(cur,step+1):cur<slides.length-1&&show(cur+1);
const prev=()=>step>0?show(cur,step-1):cur>0&&show(cur-1,steps(slides[cur-1]));
function key(e){const k=e.key;if(['ArrowRight','ArrowDown','PageDown',' ','Enter'].includes(k)){e.preventDefault();t0??=Date.now();next()}
  else if(['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(k)){e.preventDefault();prev()}
  else if(k==='Home')show(0);else if(k==='End')show(slides.length-1);
  else if(k==='f'||k==='F')document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
  else if(k==='s'||k==='S'){pw=open('','notes','width=980,height=760');if(pw){presenter();pw.document.onkeydown=key}}}
addEventListener('keydown',key);$('#stage').addEventListener('click',next);
function presenter(){if(!pw||pw.closed)return;const s=slides[cur],n=slides[cur+1],m=t0?Math.floor((Date.now()-t0)/1000):0;
  pw.document.body.innerHTML=`<style>body{font:22px/1.5 sans-serif;background:#111;color:#eee;margin:28px}h3{color:#E3BC6A;margin:22px 0 6px}small{color:#aaa}</style><small>Slide ${cur+1}/${slides.length} · click ${step}/${steps(s)} · <span id=t>${Math.floor(m/60)}:${String(m%60).padStart(2,'0')}</span> · next: ${n?($('h2',n)?.textContent||''):'end'}</small>${$('aside',s)?.innerHTML||''}`}
setInterval(()=>{const e=pw&&!pw.closed&&pw.document.getElementById('t');if(e&&t0){const m=Math.floor((Date.now()-t0)/1000);e.textContent=Math.floor(m/60)+':'+String(m%60).padStart(2,'0')}},1000);
function fit(){const k=Math.min(innerWidth/1920,innerHeight/1080);$('#stage').style.transform=`scale(${k}) translate(-50%,-50%)`}
addEventListener('resize',fit);
