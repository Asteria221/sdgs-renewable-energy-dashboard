const $=id=>document.getElementById(id), nf=new Intl.NumberFormat('zh-TW'), n1=new Intl.NumberFormat('zh-TW',{maximumFractionDigits:1});
const ALL=window.COUNTRIES.map(c=>c.code);
const REN=['#7f9d9d','#8fa8b8','#a9bcc4','#6f8c8c','#9fb2ab','#b6c4bf','#8795ad','#a5a8bd','#c3cfd4','#7a909e','#9aa9b5','#b3c2bd'];
const NON=['#4d5a66','#66737f','#7d8995','#95a0a9','#aab3ba','#bcc3c9','#5b6772','#717d89','#8a959f','#a2abb3','#b3bcc2'];
let selected=new Set(ALL), data=null, c1=null, c2=null;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f1=v=>v==null?'—':n1.format(v), fi=v=>v==null?'—':nf.format(Math.round(v));
const pct=v=>v==null?'—':n1.format(v)+'%';

(function(){const s=$('year');for(let y=window.CY-1;y>=2015;y--){const o=document.createElement('option');o.value=y;o.textContent=y+' 年';s.appendChild(o)}s.value=2024;s.onchange=()=>load()})();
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
$('export').onclick=()=>{
  if(!selected.size){alert('請至少選擇一個國家');return}
  location.href=`/api/export?year=${$('year').value}&countries=${[...selected].join(',')}`};

async function load(force){
  $('refresh').disabled=true;
  try{
    const r=await fetch(`/api/metrics?year=${$('year').value}${force?'&force=1':''}`),d=await r.json();
    if(!r.ok)throw new Error(d.error||'載入失敗');
    data=d;render();
  }catch(e){$('stSum').textContent='暫時無法載入資料，請稍後按「重新擷取」。'}
  $('refresh').disabled=false;
}
function status(){
  const s=data.status, ok=s.filter(x=>x.level==='ok').length;
  $('stSum').textContent=`資料來源狀態：${ok} / ${s.length} 項即時取得${ok<s.length?'（展開查看說明）':''}`;
  $('stList').innerHTML=s.map(x=>`<div class="st"><b><span class="dot ${x.level}"></span>${esc(x.name)}</b><span>${esc(x.text)}</span></div>`).join('');
}
function bar(items,key,colors){
  const it=items.filter(i=>i.mw>0&&!i.residual);
  return `<div class="bar">${it.map((i,n)=>`<i title="${esc(i.name_zh)} ${pct(i.pct_group)}" style="width:${i[key]}%;background:${colors[n%colors.length]}"></i>`).join('')}</div>`;
}
function itemTable(items,colors){
  if(!items.length)return '<p class="note">此年份來源無分項資料。</p>';
  const vis=items.filter(i=>i.mw>0&&!i.residual);
  const col=new Map(vis.map((i,n)=>[i,colors[n%colors.length]]));
  return `<table class="mini"><thead><tr><th>項目</th><th class="n">容量 (MW)</th><th class="n">占該類</th><th class="n">占總容量</th></tr></thead><tbody>${items.map(i=>`<tr><td>${col.has(i)?`<span class="sw" style="background:${col.get(i)}"></span>`:'<span class="sw" style="background:transparent"></span>'}${esc(i.name_zh)} <small>${esc(i.name_en)}</small></td><td class="n">${fi(i.mw)}</td><td class="n">${pct(i.pct_group)}</td><td class="n">${pct(i.pct_total)}</td></tr>`).join('')}</tbody></table>`;
}
function render(){
  if(!data)return;
  status();
  const rows=data.countries.filter(r=>selected.has(r.code)).map(r=>({...r,rank:null}));
  const ranked=rows.filter(r=>r.w_per_capita).sort((a,b)=>b.w_per_capita-a.w_per_capita);
  ranked.forEach((r,i)=>r.rank=i+1);
  const order=[...ranked,...rows.filter(r=>!r.w_per_capita)];
  const top=ranked[0], sh=rows.filter(r=>r.ren_share!=null);
  $('k1').textContent=top?top.name_zh:'—';$('k1s').textContent=top?f1(top.w_per_capita)+' W／人':'';
  $('k2').textContent=sh.length?pct(sh.reduce((s,r)=>s+r.ren_share,0)/sh.length):'—';
  $('k3').textContent=fi(rows.reduce((s,r)=>s+(r.capacity_mw||0),0));
  $('k4').textContent=`${ranked.length} / ${rows.length}`;$('k4s').textContent='國容量與人口皆有資料';
  $('tableSub').textContent=`${data.year} 年 · 所選 ${rows.length} 國 · 資料擷取於 ${new Date(data.generated_at).toLocaleString('zh-TW',{hour12:false})}`;
  $('tb').innerHTML=order.length?order.map(r=>{
    const y=r.yoy_pct==null?'—':`<span class="${r.yoy_pct>=0?'up':'down'}">${r.yoy_pct>=0?'▲':'▼'} ${Math.abs(r.yoy_pct)}%</span>`;
    return `<tr><td><span class="rk ${r.rank&&r.rank<=3?'t':''}">${r.rank?'#'+r.rank:'—'}</span></td><td>${esc(r.name_zh)}<small>${esc(r.name_en)}</small></td>
    <td class="n">${fi(r.capacity_mw)}</td><td class="n">${fi(r.non_mw)}</td><td class="n">${pct(r.ren_share)}</td><td class="n">${pct(r.non_share)}</td><td class="n">${fi(r.population)}</td>
    <td class="n"><span class="w">${f1(r.w_per_capita)}</span></td><td class="n">${y}</td><td>${esc(r.capacity_source)}</td><td>${esc(r.population_source)}</td></tr>`}).join(''):'<tr><td colspan="11" class="c">請至少選擇一個國家</td></tr>';
  if(!window.Chart){setTimeout(render,200)}else charts(ranked,sh);
  $('cards').innerHTML=order.map((r,i)=>`<details class="card" ${i===0?'open':''}><summary><span class="cn">${esc(r.name_zh)}<small>${esc(r.name_en)}</small></span>
    <span class="pill">W／人 <b>${f1(r.w_per_capita)}</b></span><span class="pill">再生占比 <b>${pct(r.ren_share)}</b></span><span class="pill">非再生占比 <b>${pct(r.non_share)}</b></span>
    <span class="pill">人口 <b>${fi(r.population)}</b></span></summary>
    <div class="body"><div><h3>再生能源<em>合計 ${fi(r.capacity_mw)} MW · 來源 ${esc(r.capacity_source)}</em></h3>${bar(r.ren_items,'pct_group',REN)}${itemTable(r.ren_items,REN)}</div>
    <div><h3>非再生能源<em>合計 ${fi(r.non_mw)} MW</em></h3>${bar(r.non_items,'pct_group',NON)}${itemTable(r.non_items,NON)}</div></div></details>`).join('')||'<p class="note">請至少選擇一個國家</p>';
}
function charts(ranked,sh){
  if(c1)c1.destroy();if(c2)c2.destroy();
  const ax=u=>({indexAxis:'y',responsive:true,maintainAspectRatio:false,animation:{duration:300},plugins:{legend:{display:u==='%'},tooltip:{callbacks:{label:c=>` ${c.dataset.label?c.dataset.label+'：':''}${n1.format(c.parsed.x)} ${u}`}}},
    scales:{x:{stacked:u==='%',max:u==='%'?100:undefined,grid:{color:'#e3e8ea'},border:{display:false}},y:{stacked:u==='%',grid:{display:false}}}});
  c1=new Chart($('c1'),{type:'bar',data:{labels:ranked.map(r=>r.name_zh),datasets:[{data:ranked.map(r=>r.w_per_capita),backgroundColor:ranked.map((r,i)=>i===0?'#6f8c8c':'#a9bcc4'),borderRadius:4}]},options:ax('W／人')});
  const s=[...sh].sort((a,b)=>b.ren_share-a.ren_share);
  c2=new Chart($('c2'),{type:'bar',data:{labels:s.map(r=>r.name_zh),datasets:[{label:'再生能源',data:s.map(r=>r.ren_share),backgroundColor:'#7f9d9d'},{label:'非再生能源',data:s.map(r=>r.non_share),backgroundColor:'#8795ad'}]},options:ax('%')});
}
drawChips();load();
