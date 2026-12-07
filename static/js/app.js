const $=id=>document.getElementById(id), nf=new Intl.NumberFormat('zh-TW'), n1=new Intl.NumberFormat('zh-TW',{maximumFractionDigits:1});
let chart;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
(function(){const s=$('year');for(let y=window.CY;y>=2015;y--){const o=document.createElement('option');o.value=y;o.textContent=y+' 年';s.appendChild(o)}s.value=window.CY-2;s.onchange=load})();
$('refresh').onclick=async()=>{await fetch('/api/refresh',{method:'POST'});load()};
$('export').onclick=()=>location.href='/api/export?year='+$('year').value;
async function load(){
  const b=$('err');b.classList.add('hidden');$('refresh').disabled=true;
  try{
    const r=await fetch('/api/metrics?year='+$('year').value),d=await r.json();
    if(!r.ok)throw new Error(d.error||'載入失敗');
    render(d);
    if(d.errors.length){b.textContent=d.errors.join('；');b.classList.remove('hidden')}
  }catch(e){b.textContent='無法載入：'+e.message;b.classList.remove('hidden')}
  $('refresh').disabled=false;
}
function render(d){
  const s=d.summary,l=s.leader;
  $('k1').textContent=l?l.name_zh:'—';$('k1s').textContent=l?n1.format(l.w_per_capita)+' W／人':'';
  $('k2').textContent=s.avg==null?'—':n1.format(s.avg);$('k3').textContent=nf.format(Math.round(s.total_capacity_mw));$('k4').textContent=s.available;
  $('tb').innerHTML=d.countries.map(r=>{
    const y=r.yoy_pct==null?'—':`<span class="${r.yoy_pct>=0?'up':'down'}">${r.yoy_pct>=0?'▲':'▼'} ${Math.abs(r.yoy_pct)}%</span>`;
    return `<tr><td>${r.rank?'#'+r.rank:'—'}</td><td>${esc(r.name_zh)} <small>${r.code}</small></td>
    <td class="n">${r.capacity_mw==null?'—':nf.format(Math.round(r.capacity_mw))}</td><td class="n">${r.population==null?'—':nf.format(Math.round(r.population))}</td>
    <td class="n"><b class="w">${r.w_per_capita==null?'—':n1.format(r.w_per_capita)}</b></td><td class="n">${y}</td>
    <td>${esc(r.capacity_source)}</td><td>${esc(r.population_source)}</td><td>${esc(r.status)}</td></tr>`}).join('');
  if(chart)chart.destroy();
  chart=new Chart($('chart'),{type:'bar',data:{labels:d.ranked.map(r=>r.name_zh),datasets:[{data:d.ranked.map(r=>r.w_per_capita),backgroundColor:d.ranked.map((r,i)=>i<3?'#14532d':'#a8cdb5'),borderRadius:5}]},
    options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>' '+n1.format(c.parsed.y)+' W／人'}}}}});
}
load();
