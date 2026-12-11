const $=id=>document.getElementById(id);
const nf=new Intl.NumberFormat('zh-TW'), n1=new Intl.NumberFormat('zh-TW',{maximumFractionDigits:1});
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const f1=v=>v==null?'—':n1.format(v), fi=v=>v==null?'—':nf.format(Math.round(v)), pct=v=>v==null?'—':n1.format(v)+'%';
const COLORS={'水力（再生）':'#2563eb','慣常水力':'#2563eb','太陽光電':'#f59e0b','風力':'#06b6d4','陸域風力':'#06b6d4','離岸風力':'#0e7490','生質能':'#22c55e','固態生質燃料':'#22c55e','液態生質燃料':'#84cc16','氣態生質燃料':'#14b8a6','廢棄物':'#a3a635','可再生廢棄物':'#a3a635','地熱':'#ef4444','太陽熱能發電':'#f97316','海洋能':'#8b5cf6',
 '煤':'#334155','燃煤':'#334155','天然氣':'#7c3aed','燃氣':'#7c3aed','石油':'#be123c','燃油':'#be123c','其他化石燃料':'#db2777','核能':'#0d9488','抽蓄水力':'#0284c7','非再生廢棄物':'#a16207','其他非再生能源':'#64748b','油頁岩／油砂':'#9a3412','泥煤':'#65a30d','其他／彙總差額':'#cbd5e1'};
const TYPE_COLORS={hydro:'#2563eb',solar_pv:'#f59e0b',wind:'#06b6d4',bio:'#22c55e',waste:'#a3a635',geothermal:'#ef4444',solar_thermal:'#f97316',marine:'#8b5cf6'};
const FALLBACK=['#2563eb','#f59e0b','#06b6d4','#22c55e','#ef4444','#8b5cf6','#ec4899','#14b8a6'];
const colorFor=(name,i)=>COLORS[name]||FALLBACK[i%FALLBACK.length];
const urlYear=()=>{const y=parseInt(new URLSearchParams(location.search).get('year'));return y>=2005&&y<=window.CY-1?y:2024};
function initYear(sel,onchange){
  for(let y=window.CY-1;y>=2015;y--){const o=document.createElement('option');o.value=y;o.textContent=y+' 年';sel.appendChild(o)}
  sel.value=urlYear();sel.onchange=onchange;
}
async function fetchData(year,force,signal){
  const r=await fetch(`/api/metrics?year=${year}${force?'&force=1':''}`,{signal,cache:'no-store'});
  const d=await r.json();
  if(!r.ok)throw new Error(d.error||'載入失敗');
  return d;
}
function renderStatus(data){
  const s=data.status, ok=s.filter(x=>x.level==='ok').length;
  $('stSum').textContent=`資料來源狀態：${ok} / ${s.length} 項即時取得${ok<s.length?'（展開查看說明）':''}`;
  $('stList').innerHTML=s.map(x=>`<div class="st"><b><span class="dot ${x.level}"></span>${esc(x.name)}</b><span>${esc(x.text)}</span></div>`).join('');
}
async function download(url,filename,btn){
  const old=btn.textContent;btn.disabled=true;btn.textContent='匯出中…';
  const ctl=new AbortController();const t=setTimeout(()=>ctl.abort(),90000);
  try{
    const r=await fetch(url,{signal:ctl.signal,cache:'no-store'});
    if(!r.ok){let m='匯出失敗';try{m=(await r.json()).error||m}catch(e){}throw new Error(m)}
    const b=await r.blob(),a=document.createElement('a');
    a.href=URL.createObjectURL(b);a.download=filename;document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),4000);
  }catch(e){alert(e.name==='AbortError'?'匯出逾時，請稍後再試':'匯出失敗：'+e.message)}
  finally{clearTimeout(t);btn.disabled=false;btn.textContent=old}
}
function itemTable(items){
  if(!items.length)return '<p class="note">此年份來源無分項資料。</p>';
  return `<table class="mini"><thead><tr><th>項目</th><th class="n">容量 (MW)</th><th class="n">占該類</th><th class="n">占總容量</th></tr></thead><tbody>${items.map((i,n)=>`<tr><td><span class="sw" style="background:${colorFor(i.name_zh,n)}"></span>${esc(i.name_zh)} <small>${esc(i.name_en)}</small></td><td class="n">${fi(i.mw)}</td><td class="n">${pct(i.pct_group)}</td><td class="n">${pct(i.pct_total)}</td></tr>`).join('')}</tbody></table>`;
}
