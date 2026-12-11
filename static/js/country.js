document.addEventListener('DOMContentLoaded',()=>{
const code=location.pathname.split('/').pop().toUpperCase();
let ctl=null, token=0; const charts={};
initYear($('year'),()=>go());
$('csel').onchange=()=>go();
function go(){location.href=`/country/${$('csel').value}?year=${$('year').value}`}
$('export').onclick=e=>{const y=$('year').value;download(`/api/export?year=${y}&countries=${code}`,`SDG7b1_${code}_${y}.xlsx`,e.currentTarget)};
document.querySelectorAll('.back').forEach(a=>a.href=`/?year=${$('year').value}`);
const busy=b=>{$('loading').classList.toggle('hidden',!b);$('content').classList.toggle('busy',b);$('year').disabled=b;$('csel').disabled=b};
function pie(id,labels,vals,colors,unit){
  if(charts[id])charts[id].destroy();
  const tot=vals.reduce((a,b)=>a+b,0);
  charts[id]=new Chart($(id),{type:'pie',data:{labels,datasets:[{data:vals,backgroundColor:colors,borderColor:'#fff',borderWidth:2}]},
    options:{responsive:true,maintainAspectRatio:false,animation:{duration:300},plugins:{legend:{position:'bottom',labels:{boxWidth:12,font:{size:11}}},
      tooltip:{callbacks:{label:c=>` ${c.label}：${fi(c.parsed)} ${unit}（${n1.format(c.parsed/tot*100)}%）`}}}}});
}
function items(list){const v=list.filter(i=>i.mw>0);return{labels:v.map(i=>i.name_zh),vals:v.map(i=>i.mw),colors:v.map((i,n)=>colorFor(i.name_zh,n))}}
async function load(){
  if(ctl)ctl.abort();ctl=new AbortController();const my=++token;busy(true);
  try{
    const d=await fetchData($('year').value,false,ctl.signal);
    if(my!==token)return;
    while(!window.Chart)await new Promise(r=>setTimeout(r,100));
    renderStatus(d);
    const r=d.countries.find(c=>c.code===code);
    if(!r||r.capacity_mw==null){$('content').classList.add('hidden');$('empty').classList.remove('hidden');$('empty').innerHTML=`<h2>${d.year} 年尚無此國的容量資料</h2><p class="sub">請改選其他年份。</p>`}
    else{
      $('content').classList.remove('hidden');$('empty').classList.add('hidden');
      $('k1').textContent=f1(r.w_per_capita);$('k2').textContent=fi(r.capacity_mw);$('k3').textContent=fi(r.non_mw);
      $('k4').textContent=fi(r.population);$('k4s').textContent=`${d.year} 年 · ${r.population_source}`;
      if(r.non_mw!=null)pie('p0',['再生能源','非再生能源'],[r.capacity_mw,r.non_mw],['#10b981','#6366f1'],'MW');
      const a=items(r.ren_items), b=items(r.non_items);
      pie('p1',a.labels,a.vals,a.colors,'MW');pie('p2',b.labels,b.vals,b.colors,'MW');
      $('t1').innerHTML=`<p class="sub">合計 ${fi(r.capacity_mw)} MW · 來源 ${esc(r.capacity_source)}</p>`+itemTable(r.ren_items);
      $('t2').innerHTML=`<p class="sub">合計 ${fi(r.non_mw)} MW</p>`+itemTable(r.non_items);
      $('t3').innerHTML=(r.types||[]).length?`<table class="mini"><thead><tr><th>能源類別</th><th class="n">容量 (MW)</th><th class="n">人均 (W／人)</th></tr></thead><tbody>${r.types.map(t=>`<tr><td><span class="sw" style="background:${TYPE_COLORS[t.key]}"></span>${esc(t.name_zh)} <small>${esc(t.name_en)}</small></td><td class="n">${fi(t.mw)}</td><td class="n">${f1(t.w)}</td></tr>`).join('')}</tbody></table>`:'<p class="note">此年份無分項資料。</p>';
    }
  }catch(e){if(e.name==='AbortError')return;$('stSum').textContent='這個年份暫時無法載入，請稍後重新整理。'}
  if(my===token)busy(false);
}
load();
});
