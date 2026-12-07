const $=id=>document.getElementById(id), nf=new Intl.NumberFormat('zh-TW'), n1=new Intl.NumberFormat('zh-TW',{maximumFractionDigits:1});
const ALL=window.COUNTRIES.map(c=>c.code);
let selected=new Set(ALL), data=null, c1=null, c2=null;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

(function(){const s=$('year');for(let y=window.CY;y>=2015;y--){const o=document.createElement('option');o.value=y;o.textContent=y+' 年';s.appendChild(o)}s.value=window.CY-2;s.onchange=load})();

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
$('refresh').onclick=async()=>{await fetch('/api/refresh',{method:'POST'});load()};
$('export').onclick=()=>{
  if(!selected.size){alert('請至少選擇一個國家');return}
  location.href=`/api/export?year=${$('year').value}&countries=${[...selected].join(',')}`};

async function load(){
  const b=$('err');b.classList.add('hidden');$('refresh').disabled=true;$('tb').innerHTML='<tr><td colspan="8" class="c">連線資料源中…</td></tr>';
  try{
    const r=await fetch('/api/metrics?year='+$('year').value),d=await r.json();
    if(!r.ok)throw new Error(d.error||'載入失敗');
    data=d;render();
    if(d.errors.length){b.innerHTML=d.errors.map(esc).join('<br>');b.classList.remove('hidden')}
  }catch(e){b.textContent='無法載入：'+e.message;b.classList.remove('hidden')}
  $('refresh').disabled=false;
}

function render(){
  if(!data)return;
  const rows=data.countries.filter(r=>selected.has(r.code)).map(r=>({...r,rank:null}));
  const ranked=rows.filter(r=>r.w_per_capita).sort((a,b)=>b.w_per_capita-a.w_per_capita);
  ranked.forEach((r,i)=>r.rank=i+1);
  const order=[...ranked,...rows.filter(r=>!r.w_per_capita)];
  const top=ranked[0];
  $('k1').textContent=top?top.name_zh:'—';$('k1s').textContent=top?n1.format(top.w_per_capita)+' W／人':'';
  $('k2').textContent=ranked.length?n1.format(ranked.reduce((s,r)=>s+r.w_per_capita,0)/ranked.length):'—';
  $('k3').textContent=nf.format(Math.round(rows.reduce((s,r)=>s+(r.capacity_mw||0),0)));
  $('k4').textContent=`${ranked.length} / ${rows.length}`;$('k4s').textContent='國容量與人口皆有資料';
  $('tableSub').textContent=`${data.year} 年 · 所選 ${rows.length} 國 · ${new Date(data.generated_at).toLocaleString('zh-TW',{hour12:false})} 擷取`;
  $('tb').innerHTML=order.length?order.map(r=>{
    const y=r.yoy_pct==null?'—':`<span class="${r.yoy_pct>=0?'up':'down'}">${r.yoy_pct>=0?'▲':'▼'} ${Math.abs(r.yoy_pct)}%</span>`;
    return `<tr><td><span class="rk ${r.rank&&r.rank<=3?'t':''}">${r.rank?'#'+r.rank:'—'}</span></td><td>${esc(r.name_zh)}<small>${esc(r.name_en)}</small></td>
    <td class="n">${r.capacity_mw==null?'—':nf.format(Math.round(r.capacity_mw))}</td><td class="n">${r.population==null?'—':nf.format(Math.round(r.population))}</td>
    <td class="n"><span class="w">${r.w_per_capita==null?'—':n1.format(r.w_per_capita)}</span></td><td class="n">${y}</td>
    <td>${esc(r.capacity_source)}</td><td>${esc(r.population_source)}</td></tr>`}).join(''):'<tr><td colspan="8" class="c">請至少選擇一個國家</td></tr>';
  if(c1)c1.destroy();if(c2)c2.destroy();
  const opt=(unit)=>({indexAxis:'y',responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>' '+n1.format(c.parsed.x)+' '+unit}}},
    scales:{x:{grid:{color:'#edf0f6'},border:{display:false}},y:{grid:{display:false}}}});
  c1=new Chart($('c1'),{type:'bar',data:{labels:ranked.map(r=>r.name_zh),datasets:[{data:ranked.map(r=>r.w_per_capita),backgroundColor:ranked.map((r,i)=>i===0?'#fcc30b':'#13396b'),borderRadius:4}]},options:opt('W／人')});
  const byCap=rows.filter(r=>r.capacity_mw).sort((a,b)=>b.capacity_mw-a.capacity_mw);
  c2=new Chart($('c2'),{type:'bar',data:{labels:byCap.map(r=>r.name_zh),datasets:[{data:byCap.map(r=>r.capacity_mw),backgroundColor:'#5b7fb5',borderRadius:4}]},options:opt('MW')});
}
drawChips();load();
