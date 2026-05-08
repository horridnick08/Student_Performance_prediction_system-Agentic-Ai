/* main.js — Shared utilities */
document.addEventListener('DOMContentLoaded',()=>{
  // Mobile nav
  const t=document.getElementById('navToggle'),l=document.getElementById('navLinks');
  if(t&&l){t.addEventListener('click',()=>l.classList.toggle('open'));l.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>l.classList.remove('open')))}

  // Theme toggle
  const btn=document.getElementById('themeToggle');
  const saved=localStorage.getItem('theme')||'dark';
  document.documentElement.setAttribute('data-theme',saved);
  if(btn){
    btn.innerHTML=saved==='dark'?'&#9788;':'&#9790;';
    btn.addEventListener('click',()=>{
      const cur=document.documentElement.getAttribute('data-theme');
      const next=cur==='dark'?'light':'dark';
      document.documentElement.setAttribute('data-theme',next);
      localStorage.setItem('theme',next);
      btn.innerHTML=next==='dark'?'&#9788;':'&#9790;';
    });
  }

  // Request notification permission
  if('Notification' in window && Notification.permission==='default'){
    setTimeout(()=>Notification.requestPermission(),3000);
  }
});

// Chart.js defaults
if(typeof Chart!=='undefined'){
  Chart.defaults.color='#a0a0b8';
  Chart.defaults.borderColor='rgba(255,255,255,0.06)';
  Chart.defaults.font.family="'Inter',sans-serif";
}

// Loading helpers
function showLoading(t){const o=document.getElementById('loadingOverlay'),l=document.getElementById('loadingText');if(l)l.textContent=t||'Loading...';if(o)o.classList.add('active')}
function hideLoading(){const o=document.getElementById('loadingOverlay');if(o)o.classList.remove('active')}

// Notification helper
function notify(title,body){
  if('Notification' in window && Notification.permission==='granted'){
    new Notification(title,{body,icon:'/static/favicon.ico'});
  }
}

// Format seconds to Xh Ym
function fmtDur(sec){const h=Math.floor(sec/3600),m=Math.floor((sec%3600)/60);return h?h+'h '+m+'m':m+'m'}
