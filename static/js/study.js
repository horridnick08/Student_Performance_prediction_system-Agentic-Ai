/* study.js — Pomodoro Timer + Fullscreen + Session Logging */

let timerInterval=null, timerSec=25*60, timerTarget=25*60, timerRunning=false, isStopwatch=false;
let pomodoroCount=0, isBreak=false;
let selectedSubjectId=null, selectedSubjectName='';
let sessionStartTime=null;

document.addEventListener('DOMContentLoaded',async()=>{
  // Load subjects
  const r=await fetch('/api/subjects');const d=await r.json();
  const sel=document.getElementById('timerSubject');
  if(d.subjects.length){
    sel.innerHTML=d.subjects.map(s=>`<option value="${s.id}" data-name="${s.name}">${s.name}</option>`).join('');
    selectedSubjectId=d.subjects[0].id;
    selectedSubjectName=d.subjects[0].name;
    sel.addEventListener('change',()=>{
      const o=sel.options[sel.selectedIndex];
      selectedSubjectId=parseInt(o.value);
      selectedSubjectName=o.dataset.name;
    });
  } else {
    sel.innerHTML='<option>Add subjects first</option>';
  }
  updateDisplay();
  loadTodaySessions();
  loadWeekChart();
  
  // Auto-start timer from URL params
  const urlParams = new URLSearchParams(window.location.search);
  if (urlParams.has('timer')) {
    const mins = parseInt(urlParams.get('timer'));
    if (!isNaN(mins) && mins > 0) {
      setTimeout(() => {
        const btn = document.querySelector(`.mode-btn[data-min="${mins}"]`);
        if (btn) btn.click();
        else {
          isStopwatch = false;
          timerTarget = mins * 60;
          timerSec = timerTarget;
          document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
          updateDisplay();
        }
        if(selectedSubjectId) startTimer();
        window.history.replaceState({}, document.title, "/study");
      }, 500);
    }
  }
});

function setMode(btn){
  if(timerRunning)return;
  document.querySelectorAll('.mode-btn').forEach(b=>b.classList.remove('active'));
  btn.classList.add('active');
  const min=parseInt(btn.dataset.min);
  isStopwatch=min===0;
  timerTarget=min*60;
  timerSec=isStopwatch?0:timerTarget;
  isBreak=false;
  updateDisplay();
}

function toggleTimer(){
  if(!selectedSubjectId)return alert('Add a subject first!');
  if(timerRunning){pauseTimer()}else{startTimer()}
}

function startTimer(){
  timerRunning=true;
  sessionStartTime=sessionStartTime||Date.now();
  document.getElementById('btnStart').innerHTML='&#10074;&#10074; Pause';
  document.getElementById('timerStatus').textContent=isBreak?'Break time':'Focusing...';
  if(!isBreak && window.robotReact) window.robotReact('focus', "I'm focusing with you! You got this! 🤓");
  timerInterval=setInterval(()=>{
    if(isStopwatch){timerSec++}else{timerSec--;if(timerSec<=0){onTimerComplete();return}}
    updateDisplay();
    updateFullscreen();
  },1000);
}

function pauseTimer(){
  timerRunning=false;
  clearInterval(timerInterval);
  document.getElementById('btnStart').innerHTML='&#9654; Resume';
  document.getElementById('timerStatus').textContent='Paused';
  if(window.robotReact) window.robotReact('idle');
}

function resetTimer(){
  if(sessionStartTime && !isBreak){
    let dur = isStopwatch ? timerSec : (timerTarget - timerSec);
    if(dur >= 10){ logSession(dur); }
  }
  pauseTimer();
  const activeBtn=document.querySelector('.mode-btn.active');
  const min=activeBtn?parseInt(activeBtn.dataset.min):25;
  isStopwatch=min===0;
  timerSec=isStopwatch?0:min*60;
  timerTarget=min*60;
  sessionStartTime=null;
  isBreak=false;
  document.getElementById('btnStart').innerHTML='&#9654; Start';
  document.getElementById('timerStatus').textContent='Ready to focus';
  document.getElementById('pomBreak').style.display='none';
  updateDisplay();
  updateFullscreen();
}

function onTimerComplete(){
  clearInterval(timerInterval);
  timerRunning=false;
  if(!isBreak){
    // Focus session completed — log it
    const dur=timerTarget;
    logSession(dur);
    pomodoroCount++;
    document.getElementById('pomCount').textContent=pomodoroCount;
    notify('Focus session complete!',selectedSubjectName+' — '+Math.round(dur/60)+' min done');
    // Start break
    isBreak=true;
    timerSec=5*60;
    timerTarget=5*60;
    document.getElementById('pomBreak').style.display='inline';
    document.getElementById('timerStatus').textContent='Break time! Relax for 5 min';
    document.getElementById('btnStart').innerHTML='&#9654; Start Break';
  } else {
    // Break done
    isBreak=false;
    const activeBtn=document.querySelector('.mode-btn.active');
    const min=activeBtn?parseInt(activeBtn.dataset.min):25;
    timerSec=min*60;
    timerTarget=min*60;
    document.getElementById('pomBreak').style.display='none';
    document.getElementById('timerStatus').textContent='Ready for next session!';
    document.getElementById('btnStart').innerHTML='&#9654; Start';
    notify('Break over!','Time to focus on '+selectedSubjectName);
  }
  sessionStartTime=null;
  updateDisplay();
  updateFullscreen();
}

function stopTimerManual(){
  // For fullscreen stop / manual end — log elapsed time
  clearInterval(timerInterval);
  timerRunning=false;
  let dur;
  if(isStopwatch){dur=timerSec}
  else{dur=timerTarget-timerSec}
  if(dur>=10){logSession(dur)}
  resetTimer();
}

async function logSession(dur){
  await fetch('/api/save-session',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subject_id:selectedSubjectId,duration_sec:dur})});
  loadTodaySessions();
  loadWeekChart();
  if (window.robotReact) {
    const mins = Math.round(dur/60);
    window.robotReact('happy', `Awesome! You just completed ${mins} mins of ${selectedSubjectName}! 🔥`);
  }
}

function updateDisplay(){
  const s=Math.abs(timerSec);
  const mm=String(Math.floor(s/60)).padStart(2,'0');
  const ss=String(s%60).padStart(2,'0');
  document.getElementById('timerDisplay').textContent=mm+':'+ss;
}

// ── Today's sessions ───────────────────────────────────
async function loadTodaySessions(){
  const today=new Date().toISOString().slice(0,10);
  const r=await fetch('/api/sessions?date='+today);const d=await r.json();
  const list=document.getElementById('todaySessions');
  if(!d.sessions.length){list.innerHTML='<p class="muted">No sessions yet today.</p>';return}
  list.innerHTML=d.sessions.map(s=>`<div class="session-item"><span class="si-subj">${s.subject_name}</span><span class="si-dur">${fmtDur(s.duration_sec)}</span></div>`).join('');
}

// ── Week chart ─────────────────────────────────────────
async function loadWeekChart(){
  const r=await fetch('/api/sessions?days=7');const d=await r.json();
  const dayMap={};
  d.sessions.forEach(s=>{dayMap[s.date]=(dayMap[s.date]||0)+s.duration_sec});
  const labels=[],data=[];
  for(let i=6;i>=0;i--){
    const dt=new Date();dt.setDate(dt.getDate()-i);
    const k=dt.toISOString().slice(0,10);
    labels.push(dt.toLocaleDateString('en',{weekday:'short'}));
    data.push(Math.round((dayMap[k]||0)/60));
  }
  const ctx=document.getElementById('weekChart');
  if(!ctx)return;
  new Chart(ctx,{type:'bar',data:{labels,datasets:[{label:'Minutes',data,backgroundColor:'rgba(124,58,237,0.5)',borderRadius:6,barThickness:20}]},
    options:{responsive:true,maintainAspectRatio:true,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,title:{display:true,text:'min'}},x:{grid:{display:false}}}}});
}

// ── Fullscreen ─────────────────────────────────────────
function enterFullscreen(){
  const ov=document.getElementById('fullscreenOverlay');
  ov.classList.add('active');
  document.getElementById('fsSubject').textContent=selectedSubjectName||'Study';
  document.getElementById('mainNav').style.display='none';
  updateFullscreen();
  // Wire controls
  document.getElementById('fsPause').onclick=()=>{
    if(timerRunning){pauseTimer();document.getElementById('fsPause').textContent='Resume';document.getElementById('fsStatus').textContent='Paused'}
    else{startTimer();document.getElementById('fsPause').textContent='Pause';document.getElementById('fsStatus').textContent='Focusing...'}
  };
  document.getElementById('fsStop').onclick=()=>{stopTimerManual();exitFullscreen()};
  document.getElementById('fsExit').onclick=()=>exitFullscreen();
  if(!timerRunning&&timerSec>0){startTimer();document.getElementById('fsStatus').textContent='Focusing...'}
}

function exitFullscreen(){
  document.getElementById('fullscreenOverlay').classList.remove('active');
  document.getElementById('mainNav').style.display='';
}

function updateFullscreen(){
  const s=Math.abs(timerSec);
  const mm=String(Math.floor(s/60)).padStart(2,'0');
  const ss=String(s%60).padStart(2,'0');
  const el=document.getElementById('fsTimer');
  if(el)el.textContent=mm+':'+ss;
}
