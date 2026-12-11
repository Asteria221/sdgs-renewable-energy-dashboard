document.addEventListener('DOMContentLoaded',()=>{
const ALL=window.COUNTRIES.map(c=>c.code);
let selected=new Set(ALL), data=null, ctl=null, token=0, metric='w', typeKey=null;
const charts={};
const area=['.kpis','.grid2','#types','#table','#cgrid'];
const busy=b=>{$('loading').classList.toggle('hidden',!b);area.forEach(s=>{const e=document.querySelector(s);e&&e.classList.toggle('busy',b)});$('year').disabled=b;$('refresh').disabled=b};

initYear($('year'),()=>{history.replaceState(null,'',`?year=${$('year').value}`);load()});
function drawChips(){
  $('chips').innerHTML=window.COUNTRIES.map(c=>`<span class="chip ${selected.has(c.code)?'on':''}" data-c="${c.code}">${esc(c.name_zh)} <small>${c.code}</small><i data-only="${c.code}">僅</i></span>`).join('');
  $('selCount').textContent=`已選 ${selected.size} / ${ALL.length}`;
}
$('chips').onclick=e=>{
  const only=e.target.closest('[data-only]');
  if(only){selected=new Set([only.dataset.only])}
  else{const ch=e.target.closest('.chip');if(!ch)return;const c=ch.dataset.c;selected.has(c)?selected.delete(c):selected.add(c)}
  drawChips();render();
};
$('all').onclick=()=>{selected=new Set(ALL);drawChips();render()};
$('none').onclick=()=>{selected=new Set();drawChips();render()};
$('refresh').onclick=()=>load(true);
$('export').onclick=e=>{
  if(!selected.size){alert('請至少選擇一個國家');return}
  const y=$('year').value;download(`/api/export?year=${y}&countries=${[...selected].join(',')}`,`SDG7b1_${y}.xlsx`,e.currentTarget);
};
$('m-w').onclick=()=>{metric='w';$('m-w').classList.add('on');$('m-mw').classList.remove('on');render()};
$('m-mw').onclick=()=>{metric='mw';$('m-mw').classList.add('on');$('m-w').classList.remove('on');render()};

async function load(force){
  if(ctl)ctl.abort();ctl=new AbortController();const my=++token;
  busy(true);
  try{
    const d=await fetchData($('year').value,force,ctl.signal);
    if(my!==token)return;
    data=d;render();
  }catch(e){
    if(e.name==='AbortError')return;
    $('stSum').textContent='這個年份暫時無法載入，請稍後按「重新擷取」。';
  }
  if(my===token)busy(false);
}
function mk(id,cfg){if(charts[id])charts[id].destroy();charts[id]=new Chart($(id),cfg)}
function render(){
  if(!data||!window.Chart){if(data)setTimeout(render,150);return}
  renderStatus(data);
  const y=data.year;
  const rows=data.countries.filter(r=>selected.has(r.code)).map(r=>({...r,rank:null}));
  const ranked=rows.filter(r=>r.w_per_capita).sort((a,b)=>b.w_per_capita-a.w_per_capita);
  ranked.forEach((r,i)=>r.rank=i+1);
  const order=[...ranked,...rows.filter(r=>!r.w_per_capita)];
  const top=ranked[0], sh=rows.filter(r=>r.ren_share!=null);
  $('k1').textContent=top?top.name_zh:'—';$('k1s').textContent=top?`${y} 年 · ${f1(top.w_per_capita)} W／人`:`${y} 年`;
  $('k2').textContent=sh.length?pct(sh.reduce((s,r)=>s+r.ren_share,0)/sh.length):'—';
  $('k3').textContent=fi(rows.reduce((s,r)=>s+(r.capacity_mw||0),0));
  $('k4').textContent=`${ranked.length} / ${rows.length}`;$('k4s').textContent=`${y} 年 · 容量與人口皆有資料`;
  $('y1').textContent=`${y} 年 · 單位：W／人`;
  $('tableSub').textContent=`${y} 年 · 所選 ${rows.length} 國 · 資料擷取於 ${new Date(data.generated_at).toLocaleString('zh-TW',{hour12:false})}`;
  $('tb').innerHTML=order.length?order.map(r=>{
    const yy=r.yoy_pct==null?'—':`<span class="${r.yoy_pct>=0?'up':'down'}">${r.yoy_pct>=0?'▲':'▼'} ${Math.abs(r.yoy_pct)}%</span>`;
    return `<tr><td><span class="rk ${r.rank&&r.rank<=3?'t':''}">${r.rank?'#'+r.rank:'—'}</span></td><td><a class="tl" href="/country/${r.code}?year=${y}">${esc(r.name_zh)}</a><small>${esc(r.name_en)}</small></td>
    <td class="n">${fi(r.capacity_mw)}</td><td class="n">${fi(r.non_mw)}</td><td class="n">${pct(r.ren_share)}</td><td class="n">${pct(r.non_share)}</td><td class="n">${fi(r.population)}</td>
    <td class="n"><span class="w">${f1(r.w_per_capita)}</span></td><td class="n">${yy}</td><td>${esc(r.capacity_source)}</td><td>${esc(r.population_source)}</td></tr>`}).join(''):'<tr><td colspan="11" class="c">請至少選擇一個國家</td></tr>';
  $('cgrid').innerHTML=order.map(r=>`<a class="cc" href="/country/${r.code}?year=${y}"><b>${esc(r.name_zh)}</b><small>${esc(r.name_en)}</small>
    <div class="v">W／人 <strong>${f1(r.w_per_capita)}</strong></div><div class="v">再生占比 <strong>${pct(r.ren_share)}</strong></div><div class="go">查看詳細 →</div></a>`).join('')||'<p class="note">請至少選擇一個國家</p>';
  const ax=(u,stack)=>({indexAxis:'y',responsive:true,maintainAspectRatio:false,animation:{duration:300},plugins:{legend:{display:stack},tooltip:{callbacks:{label:c=>` ${c.dataset.label?c.dataset.label+'：':''}${n1.format(c.parsed.x)} ${u}`}}},
    scales:{x:{stacked:stack,max:stack?100:undefined,grid:{color:'#e6edfb'},border:{display:false}},y:{stacked:stack,grid:{display:false}}}});
  mk('c1',{type:'bar',data:{labels:ranked.map(r=>r.name_zh),datasets:[{data:ranked.map(r=>r.w_per_capita),backgroundColor:ranked.map((r,i)=>i===0?'#f59e0b':'#2563eb'),borderRadius:5}]},options:ax('W／人',false)});
  const s=[...sh].sort((a,b)=>b.ren_share-a.ren_share);
  mk('c2',{type:'bar',data:{labels:s.map(r=>r.name_zh),datasets:[{label:'再生能源',data:s.map(r=>r.ren_share),backgroundColor:'#10b981'},{label:'非再生能源',data:s.map(r=>r.non_share),backgroundColor:'#6366f1'}]},options:ax('%',true)});
  typesSection(rows,order);
}
function typesSection(rows,order){
  const types=new Map();
  rows.forEach(r=>(r.types||[]).forEach(t=>{if(!types.has(t.key))types.set(t.key,t)}));
  const list=[...types.values()];
  if(!list.length){$('tabs').innerHTML='';$('matrix').innerHTML='<tr><td class="c">此年份無分項資料</td></tr>';['c3','c4'].forEach(id=>charts[id]&&charts[id].destroy());return}
  if(!typeKey||!types.has(typeKey))typeKey=list[0].key;
  $('tabs').innerHTML=list.map(t=>`<button class="tab ${t.key===typeKey?'on':''}" data-k="${t.key}" style="${t.key===typeKey?`background:${TYPE_COLORS[t.key]}`:''}"><span class="sw" style="background:${TYPE_COLORS[t.key]}"></span>${esc(t.name_zh)}</button>`).join('');
  $('tabs').onclick=e=>{const b=e.target.closest('.tab');if(!b)return;typeKey=b.dataset.k;typesSection(rows,order)};
  const val=(r,k)=>{const t=(r.types||[]).find(x=>x.key===k);return t?(metric==='w'?t.w:t.mw):null};
  const u=metric==='w'?'W／人':'MW', col=TYPE_COLORS[typeKey];
  const one=rows.filter(r=>val(r,typeKey)!=null).sort((a,b)=>val(b,typeKey)-val(a,typeKey));
  mk('c3',{type:'bar',data:{labels:one.map(r=>r.name_zh),datasets:[{label:types.get(typeKey).name_zh,data:one.map(r=>val(r,typeKey)),backgroundColor:col,borderRadius:5}]},
    options:{indexAxis:'y',responsive:true,maintainAspectRatio:false,animation:{duration:300},plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>` ${n1.format(c.parsed.x)} ${u}`}}},scales:{x:{grid:{color:'#e6edfb'},border:{display:false}},y:{grid:{display:false}}}}});
  const ord=[...order].filter(r=>(r.types||[]).length);
  mk('c4',{type:'bar',data:{labels:ord.map(r=>r.name_zh),datasets:list.map(t=>({label:t.name_zh,data:ord.map(r=>val(r,t.key)),backgroundColor:TYPE_COLORS[t.key],borderRadius:3}))},
    options:{responsive:true,maintainAspectRatio:false,animation:{duration:300},plugins:{tooltip:{callbacks:{label:c=>` ${c.dataset.label}：${c.parsed.y==null?'—':n1.format(c.parsed.y)} ${u}`}}},scales:{x:{grid:{display:false}},y:{grid:{color:'#e6edfb'},border:{display:false},title:{display:true,text:u}}}}});
  $('matrix').innerHTML=`<thead><tr><th>國家（${u}）</th>${list.map(t=>`<th class="n"><span class="sw" style="background:${TYPE_COLORS[t.key]}"></span>${esc(t.name_zh)}</th>`).join('')}</tr></thead><tbody>${ord.map(r=>`<tr><td>${esc(r.name_zh)}</td>${list.map(t=>`<td class="n">${metric==='w'?f1(val(r,t.key)):fi(val(r,t.key))}</td>`).join('')}</tr>`).join('')}</tbody>`;
}
drawChips();load();
});
