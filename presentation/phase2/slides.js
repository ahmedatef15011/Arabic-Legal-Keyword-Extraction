// Test case alcd_2030, in saved beam order.
const T5_BEAMS=["اختصاص، ما يخرج عن الاختصاص الولائي", "اختصاص، ما يخرج عن الاختصاص الولائي، حقوق ارتفاق", "اختصاص، ما يخرج عن الاختصاص الولائي، حق ارتفاق", "اختصاص، ما يخرج عن الاختصاص الولائي، طلب ازالة سور", "اختصاص، ما يخرج عن الاختصاص الولائي، حق الارتفاق"];
const T5_2030=T5_BEAMS[0];
// Drawings and small animations that belong to one slide.
const signed2=x=>(x>0?'+':'')+x.toFixed(2).replace('-','−');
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
 box(0,145,340,280)+txt(170,217,'Encoder',{s:35,w:600})+txt(170,266,'reads the summary')+
 txt(170,337,'Decoder',{s:35,w:600})+txt(170,386,'writes each answer')+arrow(355,285,420)+
 txt(805,36,'Five candidate answers in rank order',{s:29})+
 T5_BEAMS.map((b,i)=>box(430,66+i*106,750,82,i?{}:{f:'#3d5a4c'})+txt(461,119+i*106,i+1)+txt(1158,119+i*106,b,{s:32,ar:1,a:'start'})).join('')+
 arrow(1195,285,1255)+txt(1480,36,'Top answer, split at commas',{s:29})+
 T5_2030.split('، ').map((b,i)=>box(1265,66+i*106,430,82,{f:'#cc6a8e'})+txt(1480,119+i*106,b,{s:31,ar:1,c:'#0E1814'})).join('');
$('#lorasvg').innerHTML=
 box(120,60,360,360,{f:'#2f443b'})+txt(300,232,'W',{s:64,w:600})+txt(300,282,'frozen',{s:28,c:'#C3BEAE'})+txt(560,262,'+',{s:72})+
 `<g id="ab">${box(660,60,56,360,{f:'#cc6a8e',r:8})}${box(740,60,360,56,{f:'#cc6a8e',r:8})}</g>`+txt(688,248,'B',{s:36,w:700,c:'#0E1814'})+txt(920,100,'A',{s:36,w:700,c:'#0E1814'})+
 txt(920,180,'16 numbers wide',{s:28,c:'#C3BEAE'})+txt(920,218,'the only part that learns',{s:28,c:'#C3BEAE'})+
 `<g>${box(1230,60,470,360,{f:'#2f443b'})}${box(1230,60+360*(1-.0181),470,360*.0181,{f:'#cc6a8e',r:2})}</g>`+txt(1465,206,'374 million weights',{s:34,w:600})+txt(1465,254,'6.8 million trained (pink line)',{s:28,c:'#C3BEAE'});
const COL={arabert:'#5a9be0',arat5:'#cc6a8e'},NAME={arabert:'AraBERT',arat5:'AraT5'},SYS=['arabert','arat5'];
// lines: [{name,color,pts:[[x,y]...]}]; end labels are nudged apart
function lineChart(id,lines,{xs,xl,y0,y1,dy,xt}){const L=70,Rt=785,T=20,B=500,X=v=>L+(v-xs[0])/(xs.at(-1)-xs[0])*(Rt-L-10),Y=v=>B-(v-y0)/(y1-y0)*(B-T);let h='';
  for(let v=y0;v<=y1;v+=dy)h+=`<line x1="${L}" x2="${Rt}" y1="${Y(v)}" y2="${Y(v)}" stroke="#3A4C44"/><text x="${L-16}" y="${Y(v)+8}" text-anchor="end">${v}</text>`;
  xs.forEach((v,i)=>{if(!xt||xt(v))h+=`<text x="${X(v)}" y="${B+60}" text-anchor="middle">${xl?xl[i]:v}</text>`});
  const ends=lines.map(l=>({l,y:Y(l.pts.at(-1)[1])-(id==="#curve"&&l.name==="AraT5"?65:0)})).sort((a,b)=>a.y-b.y);ends.forEach((e,i)=>{if(i&&e.y-ends[i-1].y<36)e.y=ends[i-1].y+36});
  lines.forEach(l=>{h+=`<path d="M${l.pts.map(p=>X(p[0]).toFixed(1)+' '+Y(p[1]).toFixed(1)).join('L')}" fill="none" stroke="${l.color}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round" pathLength="1" class="draw"/>`+l.pts.map(p=>`<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="7" fill="${l.color}" stroke="#17241F" stroke-width="2"><title>${l.name}: ${f1(p[1])}</title></circle>`).join('')});
  ends.forEach(({l,y})=>{h+=`<text x="${X(l.pts.at(-1)[0])+22}" y="${y+9}" style="fill:${l.color};font-size:27px">${l.name} <tspan font-weight="700">${f1(l.pts.at(-1)[1])}</tspan></text>`});$(id).innerHTML=h}
{const H=R.t5.history,key='val_F1@5_'+R.comb.arat5_decoding,B=R.llm.history,n=Math.max(H.length,B.length);
 const run=(h,k)=>h.map(e=>[e.epoch,e[k]]);
 lineChart('#curve',[{name:'AraBERT',color:COL.arabert,pts:run(B,'val_F1@5')},{name:'AraT5',color:COL.arat5,pts:run(H,key)}],{xs:Array.from({length:n},(_,i)=>i+1),y0:20,y1:45,dy:5,xt:v=>v==1||v%5==0});
 $('#bestep').textContent=H.reduce((a,e)=>Math.max(e['val_F1@5_best_beam'],e['val_F1@5_merged_beams'])>Math.max(a['val_F1@5_best_beam'],a['val_F1@5_merged_beams'])?e:a).epoch}
{const T=R.comb.test,row=s=>`<tr><td><i class="sw" style="background:${COL[s]}"></i>${NAME[s]}</td>${[['exact','F1@5'],['partial','F1@5'],['exact','P@5'],['exact','R@5']].map(([m,k])=>`<td>${T[s][m][k].toFixed(2)}</td>`).join('')}</tr>`,d=R.comb.minus_arabert;

 $('#tblalone').innerHTML=`<table><tr><th></th><th>F1@5 exact</th><th>F1@5 with shared words</th><th>Precision@5</th><th>Recall@5</th></tr>${row('arabert')}${row('arat5')}</table>`}
{const A=R.comb.found_in_top5.availability,G=[["in training, under 5 uses",'In training, under 5 uses'],["never in training",'Never in training']];
 const B=500,Y=v=>v/10*380;let h=`<text x="0" y="30" style="font-size:26px">Share of these editor phrases each model matched exactly in its top five</text><line x1="0" x2="1700" y1="${B}" y2="${B}" stroke="#64786E"/>`;
 G.forEach(([k,t],g)=>{const x0=330+g*700;SYS.forEach((s,i)=>{const v=A[s][k].found_pct,x=x0+60+i*160,b=Math.max(Y(v),v>0?3:0);
  h+=`<path class="grow" d="M${x} ${B}v${-b}${b>6?'q0-4 4-4h72q4 0 4 4':'h80'}v${b}z" fill="${COL[s]}"/><text x="${x+40}" y="${B-b-18}" text-anchor="middle" style="fill:#F4EEDF;font-size:30px;font-weight:600">${f1(v)}%</text><text x="${x+40}" y="${B-b-58}" text-anchor="middle" style="font-size:24px">${Math.round(v*A[s][k].n/100)} of ${A[s][k].n}</text>`});
  h+=`<text x="${x0+180}" y="${B+46}" text-anchor="middle" style="fill:#F4EEDF;font-size:30px">${t}</text><text x="${x0+180}" y="${B+84}" text-anchor="middle">${A.arabert[k].n.toLocaleString('en')} editor phrases in the test set</text>`});
 $('#avail').innerHTML=h}

{const G=R.gate;
 for(const sys of SYS){const r=$('#semrows').insertRow();r.insertCell().innerHTML=`<i class="sw" style="background:${COL[sys]}"></i>${NAME[sys]}`;for(const k of ['SemP@5','SemR@5','SemF1@5'])r.insertCell().textContent=G[sys][k].toFixed(2)}}
