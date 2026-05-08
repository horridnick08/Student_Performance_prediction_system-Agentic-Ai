/* progress.js — Charts & insights */
document.addEventListener('DOMContentLoaded', loadProgress);

async function loadProgress(){
  const r=await fetch('/api/weekly-report');const d=await r.json();
  const r2=await fetch('/api/total-study-hours');const d2=await r2.json();
  if(d2.success) { document.getElementById('totalStudyHours').textContent = `Total Study Hours: ${d2.total_hours}h`; }
  
  if(!d.success)return;

  // Report card
  document.getElementById('rpHours').textContent=fmtDur(d.this_week_sec);
  const cp=d.change_pct;
  const rpC=document.getElementById('rpChange');
  rpC.textContent=(cp>=0?'+':'')+cp+'%';
  rpC.style.color=cp>=0?'var(--green)':'var(--red)';
  document.getElementById('rpStrongest').textContent=d.strongest?d.strongest.name+' ('+d.strongest.avg+'%)':'--';
  document.getElementById('rpWeakest').textContent=d.weakest?d.weakest.name+' ('+d.weakest.avg+'%)':'--';

  // Marks trend chart
  renderMarksChart(d.subjects);

  // Study hours chart
  renderStudyChart(d.daily);

  // Comparison cards
  renderComparison(d.subjects);
}

function renderMarksChart(subjects){
  const ctx=document.getElementById('marksChart');if(!ctx)return;
  const datasets=[];
  subjects.forEach(s=>{
    if(!s.marks.length)return;
    datasets.push({
      label:s.name,
      data:s.marks.map(m=>Math.round(m.score/m.max_score*100)),
      borderColor:s.color,
      backgroundColor:s.color+'33',
      tension:0.3,
      fill:false,
      pointRadius:4,
    });
  });
  if(!datasets.length){ctx.parentElement.innerHTML='<p class="muted" style="text-align:center;padding:40px">Add test scores to see trends</p>';return}
  const maxLen=Math.max(...subjects.map(s=>s.marks.length));
  const labels=Array.from({length:maxLen},(_,i)=>'Test '+(i+1));
  new Chart(ctx,{type:'line',data:{labels,datasets},options:{responsive:true,maintainAspectRatio:true,plugins:{legend:{position:'bottom',labels:{usePointStyle:true}}},scales:{y:{beginAtZero:true,max:100,title:{display:true,text:'%'}},x:{grid:{display:false}}}}});
}

function renderStudyChart(daily){
  const ctx=document.getElementById('studyChart');if(!ctx)return;
  const labels=[],data=[];
  for(let i=6;i>=0;i--){
    const dt=new Date();dt.setDate(dt.getDate()-i);
    const k=dt.toISOString().slice(0,10);
    labels.push(dt.toLocaleDateString('en',{weekday:'short'}));
    data.push(Math.round((daily[k]||0)/60));
  }
  new Chart(ctx,{type:'bar',data:{labels,datasets:[{label:'Minutes',data,backgroundColor:'rgba(6,182,212,0.5)',borderRadius:6}]},
    options:{responsive:true,maintainAspectRatio:true,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,title:{display:true,text:'min'}},x:{grid:{display:false}}}}});
}

function renderComparison(subjects){
  const grid=document.getElementById('compGrid');if(!grid)return;
  if(!subjects.length){grid.innerHTML='<div class="glass-card empty-state" style="grid-column:1/-1"><p>Add subjects and test scores to see comparisons</p></div>';return}
  grid.innerHTML=subjects.map(s=>{
    const marks=s.marks;
    const latest=marks.length?marks[marks.length-1]:null;
    const prev=marks.length>=2?marks[marks.length-2]:null;
    let changeHTML='<span class="muted">Not enough data</span>';
    if(latest&&prev){
      const lp=Math.round(latest.score/latest.max_score*100);
      const pp=Math.round(prev.score/prev.max_score*100);
      const diff=lp-pp;
      changeHTML=`<span class="comp-change ${diff>=0?'up':'down'}">${diff>=0?'+':''}${diff}%</span>`;
    }
    const hrs=fmtDur(s.total_study_sec);
    return `<div class="glass-card comp-card" style="border-left:4px solid ${s.color}">
      <div class="comp-name">${s.name}</div>
      <div class="comp-row"><span>Latest Score</span><span>${latest?Math.round(latest.score/latest.max_score*100)+'%':'--'}</span></div>
      <div class="comp-row"><span>Previous Score</span><span>${prev?Math.round(prev.score/prev.max_score*100)+'%':'--'}</span></div>
      <div class="comp-row"><span>Change</span>${changeHTML}</div>
      <div class="comp-row"><span>Total Study</span><span>${hrs}</span></div>
    </div>`;
  }).join('');
}
