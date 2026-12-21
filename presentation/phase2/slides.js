// Drawings and small animations that belong to one slide.
$$('[data-case]').forEach(column=>{
  const {editor,picks}=R.examples[column.dataset.case];
  for(const [selector,phrases] of [['.editor',editor],['.predictions',picks]]){
    for(const phrase of phrases){
      const chip=document.createElement('span');
      chip.className=editor.includes(phrase)&&picks.includes(phrase)?'chip hit':'chip';
      chip.textContent=phrase;
      $(selector,column).append(chip);
    }
  }
});
const NS='http://www.w3.org/2000/svg';
const AR=['تعويض','اختصاص','عقد اداري','حجية الامر المقضي','سبق الفصل في الدعوي','الضرر الاحتمالي','دعوي','قرار اداري'];
$('.rain').innerHTML=AR.map((t,i)=>`<span class="${[1,3,4].includes(i)?'lit':''}">${t}</span>`).join('');
const later=(s,ms,f)=>setTimeout(()=>s.classList.contains('on')&&f(),ms);
onEnter.cover=s=>{const sp=$$('.rain span');sp.forEach(e=>e.classList.remove('lit'));[1,3,4].forEach((j,i)=>later(s,600+i*500,()=>sp[j].classList.add('lit')))};
$('.waffle').innerHTML=Array.from({length:100},(_,i)=>`<i style="transition-delay:${i*9}ms" class="${i<54?'a':i<67?'b':'c'}"></i>`).join('');
$('.picks').innerHTML=['تعويض','دعوي','عقد','اختصاص','قرار اداري','سبق الفصل في الدعوي','نزع ملكية','عقار','رفض الدعوي','حجية الامر المقضي','مسؤولية','ايجار'].map((t,i)=>`<span class="chip ${[0,1,3,5,9].includes(i)?'sel':''}" style="transition-delay:${.5+i*.06}s">${t}</span>`).join('');
function typeOut(s){const w=$$('.write .w',s);w.forEach((e,i)=>{e.classList.remove('in');later(s,900+i*320,()=>e.classList.add('in'))})}
onEnter.pickwrite=typeOut;
$$('.write').forEach(e=>{e.innerHTML=T5_2030.split(' ').map(x=>`<span class="w">${x} </span>`).join('')+'<i class="caret"></i>'});
const box=(x,y,w,h,o={})=>`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${o.r??12}" fill="${o.f||'#263931'}"/>`;
const txt=(x,y,t,o={})=>`<text x="${x}" y="${y}" style="font-size:${o.s||28}px;fill:${o.c||'#F4EEDF'};font-weight:${o.w||400};${o.ar?'font-family:Amiri;direction:rtl;':''}" text-anchor="${o.a||'middle'}">${t}</text>`;
const arrow=(x1,y,x2)=>`<path d="M${x1} ${y}H${x2-3}m-12-9 12 9-12 9" fill="none" stroke="#C3BEAE" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>`;
$('#howsvg').innerHTML=
 box(0,210,300,200)+txt(150,300,'Case summary',{w:600})+txt(150,342,'up to 384 pieces',{s:24,c:'#C3BEAE'})+arrow(312,310,368)+
 box(380,210,250,200)+txt(505,300,'Encoder',{w:600})+txt(505,342,'reads',{s:24,c:'#C3BEAE'})+arrow(642,310,698)+
 box(710,210,250,200,{f:'#5a2f41'})+txt(835,300,'Decoder',{w:600})+txt(835,342,'writes',{s:24,c:'#E6D2DB'})+
 T5_BEAMS.map((b,i)=>`<g>${arrow(972,102+i*104,1018)}${box(1030,66+i*104,430,74)}${txt(1440,112+i*104,b,{s:27,ar:1,a:'start'})}</g>`).join('')+
 txt(1245,36,'5 best answers (beam search)',{s:24,c:'#C3BEAE'})+arrow(1472,310,1518)+
 txt(1700,36,'merged, in order',{s:24,c:'#C3BEAE',a:'end'})+T5_LIST.map((b,i)=>box(1530,66+i*104,170,74,{f:'#cc6a8e'})+txt(1615,112+i*104,b,{s:24,ar:1,c:'#0E1814'})).join('');
$('#lorasvg').innerHTML=
 box(120,60,360,360,{f:'#2f443b'})+txt(300,232,'W',{s:64,w:600})+txt(300,282,'frozen',{s:28,c:'#C3BEAE'})+txt(560,262,'+',{s:72})+
 `<g id="ab">${box(660,60,56,360,{f:'#cc6a8e',r:8})}${box(740,60,360,56,{f:'#cc6a8e',r:8})}</g>`+txt(688,248,'B',{s:36,w:700,c:'#0E1814'})+txt(920,100,'A',{s:36,w:700,c:'#0E1814'})+
 txt(920,180,'16 numbers wide',{s:28,c:'#C3BEAE'})+txt(920,218,'the only part that learns',{s:28,c:'#C3BEAE'})+
 `<g>${box(1230,60,470,360,{f:'#2f443b'})}${box(1230,60+360*(1-.0181),470,360*.0181,{f:'#cc6a8e',r:2})}</g>`+txt(1465,206,'374 million weights',{s:34,w:600})+txt(1465,254,'6.8 million trained (pink line)',{s:28,c:'#C3BEAE'});
const COL={arabert:'#5a9be0',arat5:'#cc6a8e',combined:'#c4942c'},NAME={arabert:'AraBERT',arat5:'AraT5',combined:'Combined'},SYS=['arabert','arat5','combined'];
// lines: [{name,color,pts:[[x,y]...]}]; end labels are nudged apart
function lineChart(id,lines,{xs,xl,y0,y1,dy,xt}){const L=70,Rt=820,T=20,B=530,X=v=>L+(v-xs[0])/(xs.at(-1)-xs[0])*(Rt-L-10),Y=v=>B-(v-y0)/(y1-y0)*(B-T);let h='';
  for(let v=y0;v<=y1;v+=dy)h+=`<line x1="${L}" x2="${Rt}" y1="${Y(v)}" y2="${Y(v)}" stroke="#3A4C44"/><text x="${L-16}" y="${Y(v)+8}" text-anchor="end">${v}</text>`;
  xs.forEach((v,i)=>{if(!xt||xt(v))h+=`<text x="${X(v)}" y="${B+42}" text-anchor="middle">${xl?xl[i]:v}</text>`});
  const ends=lines.map(l=>({l,y:Y(l.pts.at(-1)[1])})).sort((a,b)=>a.y-b.y);ends.forEach((e,i)=>{if(i&&e.y-ends[i-1].y<36)e.y=ends[i-1].y+36});
  lines.forEach(l=>{h+=`<path d="M${l.pts.map(p=>X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)).join('L')}" fill="none" stroke="${l.color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" pathLength="1" class="draw"/>`+l.pts.map(p=>`<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="7" fill="${l.color}" stroke="#17241F" stroke-width="2"><title>${l.name}: ${f1(p[1])}</title></circle>`).join('')});
  ends.forEach(({l,y})=>{h+=`<text x="${X(l.pts.at(-1)[0])+22}" y="${y+9}" style="fill:#F4EEDF;font-size:27px">${l.name} <tspan font-weight="700">${f1(l.pts.at(-1)[1])}</tspan></text>`});$(id).innerHTML=h}
{const H=R.t5.history,key='val_F1@5_'+R.comb.arat5_decoding,B=R.llm.history,n=Math.max(H.length,B.length);
 const run=(h,k)=>h.map(e=>[e.epoch,e[k]]);
 lineChart('#curve',[{name:'AraBERT',color:COL.arabert,pts:run(B,'val_F1@5')},{name:'AraT5',color:COL.arat5,pts:run(H,key)}],{xs:Array.from({length:n},(_,i)=>i+1),y0:20,y1:45,dy:5,xt:v=>v==1||v%5==0});
 $('#bestep').textContent=H.reduce((a,e)=>Math.max(e['val_F1@5_best_beam'],e['val_F1@5_merged_beams'])>Math.max(a['val_F1@5_best_beam'],a['val_F1@5_merged_beams'])?e:a).epoch}
$('#wt').textContent=R.comb.weight;
{const T=R.comb.test,row=s=>`<tr><td><i class="sw" style="background:${COL[s]}"></i>${NAME[s]}</td>${[['exact','F1@5'],['partial','F1@5'],['exact','F1@3'],['exact','P@3'],['exact','R@5']].map(([m,k])=>`<td>${f1(T[s][m][k])}</td>`).join('')}</tr>`,d=R.comb.minus_arabert;
 const diff=m=>{const x=d[`arat5 (${m})`];return`<td>${sgn(x.mean)} <span class="sub" style="font-size:24px">[${sgn(x.ci95[0])}, ${sgn(x.ci95[1])}]</span></td>`};
 $('#tblalone').innerHTML=`<table><tr><th></th><th>F1@5 exact</th><th>F1@5 with shared words</th><th>F1@3 exact</th><th>Precision@3</th><th>Recall@5</th></tr>${row('arabert')}${row('arat5')}<tr><td>Difference, 95% interval</td>${diff('exact')}${diff('partial')}<td></td><td></td><td></td></tr></table>`}
{const d=R.comb.minus_arabert,v=SYS.slice(1).map(s=>[s,d[s+' (exact)']]),lim=Math.max(2,Math.ceil(Math.max(...v.flatMap(([,x])=>x.ci95.map(Math.abs))))),X=q=>400+q/lim*300;
 $('#forest').innerHTML=[-lim,0,lim].map(q=>`<line x1="${X(q)}" x2="${X(q)}" y1="10" y2="250" stroke="${q?'#3A4C44':'#C3BEAE'}" stroke-width="${q?1:2}"/><text x="${X(q)}" y="292" text-anchor="middle">${q>0?'+':''}${String(q).replace('-','−')}</text>`).join('')+
 v.map(([s,x],i)=>{const y=90+i*105;return`<text x="${X((x.ci95[0]+x.ci95[1])/2)}" y="${y-26}" text-anchor="middle" style="fill:#F4EEDF;font-size:27px">${NAME[s]} ${sgn(x.mean)} [${sgn(x.ci95[0])}, ${sgn(x.ci95[1])}]</text><line x1="${X(x.ci95[0])}" x2="${X(x.ci95[1])}" y1="${y}" y2="${y}" stroke="${COL[s]}" stroke-width="5" stroke-linecap="round"/><circle cx="${X(x.mean)}" cy="${y}" r="11" fill="${COL[s]}" stroke="#17241F" stroke-width="3"/>`}).join('')}
{const A=R.comb.found_in_top5.availability,G=[["in AraBERT's list",'In AraBERT’s list'],["in training, under 5 uses",'In training, under 5 uses'],["never in training",'Never in training']];
 const B=500,Y=v=>v/80*440;let h=`<line x1="0" x2="1700" y1="${B}" y2="${B}" stroke="#64786E"/>`;
 G.forEach(([k,t],g)=>{const x0=60+g*570;SYS.forEach((s,i)=>{const v=A[s][k].found_pct,x=x0+i*140,b=Math.max(Y(v),v>0?3:0);
  h+=`<path class="grow" d="M${x} ${B}v${-b}${b>6?'q0-4 4-4h72q4 0 4 4':'h80'}v${b}z" fill="${COL[s]}"/><text x="${x+40}" y="${B-b-18}" text-anchor="middle" style="fill:#F4EEDF;font-size:30px;font-weight:600">${f1(v)}%</text>`});
  h+=`<text x="${x0+180}" y="${B+46}" text-anchor="middle" style="fill:#F4EEDF;font-size:30px">${t}</text><text x="${x0+180}" y="${B+84}" text-anchor="middle">${A.arabert[k].n.toLocaleString('en')} keyphrases</text>`});
 $('#avail').innerHTML=h}
{const P=R.comb.found_in_top5.position;lineChart('#pos',SYS.map(s=>({name:NAME[s],color:COL[s],pts:['1','2','3','4','5+'].map((k,i)=>[i+1,P[s][k].found_pct])})),{xs:[1,2,3,4,5],xl:['1st (general)','2nd','3rd','4th','5th or later'],y0:0,y1:100,dy:20})}
lineChart('#kchart',SYS.map(s=>({name:NAME[s],color:COL[s],pts:R.comb.test_f1_exact_by_k[s].map((v,i)=>[i+1,v])})),{xs:[1,2,3,4,5],xl:['top 1','top 2','top 3','top 4','top 5'],y0:20,y1:50,dy:10});
