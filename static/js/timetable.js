/* timetable.js — Weekly planner CRUD */
document.addEventListener('DOMContentLoaded',loadTimetable);

async function loadTimetable(){
  const r=await fetch('/api/timetable');const d=await r.json();
  // Clear all slots
  for(let i=0;i<7;i++){document.getElementById('ttDay'+i).innerHTML=''}
  if(!d.entries.length){
    for(let i=0;i<7;i++){document.getElementById('ttDay'+i).innerHTML='<div class="muted" style="font-size:.75rem;text-align:center;padding:8px">No slots</div>'}
    return;
  }
  d.entries.forEach(e=>{
    const slot=document.createElement('div');
    slot.className='tt-slot';
    slot.innerHTML=`<span class="tt-time">${e.start_time} - ${e.end_time}</span><span class="tt-subj">${e.subject_name}</span><button class="tt-del" onclick="deleteTT(${e.id})">&times;</button>`;
    const container=document.getElementById('ttDay'+e.day);
    if(container)container.appendChild(slot);
  });
}

function openTTModal(){document.getElementById('modalBackdrop').classList.add('active');document.getElementById('ttModal').classList.add('active')}
function closeTTModal(){document.querySelectorAll('.modal,.modal-backdrop').forEach(e=>e.classList.remove('active'))}

async function saveTT(){
  const day=document.getElementById('ttDaySelect').value;
  const start=document.getElementById('ttStart').value;
  const end=document.getElementById('ttEnd').value;
  const subj=document.getElementById('ttSubject').value.trim();
  if(!subj)return alert('Enter subject name');
  if(start>=end)return alert('End time must be after start time');
  await fetch('/api/timetable',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({day:parseInt(day),start_time:start,end_time:end,subject_name:subj})});
  closeTTModal();loadTimetable();
}

async function deleteTT(id){
  if(!confirm('Remove this time slot?'))return;
  await fetch('/api/timetable/'+id,{method:'DELETE'});
  loadTimetable();
}
