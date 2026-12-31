(() => {
 let theme='light'; try{theme=localStorage.getItem('business-theme')||'light'}catch{}
 if(theme!=='light'&&theme!=='dark') theme='light';
 document.documentElement.dataset.theme=theme;
 const b=document.getElementById('theme'); if(b)b.addEventListener('click',()=>{theme=theme==='light'?'dark':'light';document.documentElement.dataset.theme=theme;try{localStorage.setItem('business-theme',theme)}catch{}});
})();
