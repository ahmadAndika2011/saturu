(function(){
  var b=document.getElementById('burger'),m=document.getElementById('menu'),o=document.getElementById('overlay');
  function set(open){b.setAttribute('aria-expanded',open);m.hidden=!open;o.hidden=!open;document.body.classList.toggle('menu-open',open)}
  b.addEventListener('click',function(){set(b.getAttribute('aria-expanded')!=='true')});
  o.addEventListener('click',function(){set(false)});
  m.addEventListener('click',function(e){if(e.target.closest('a'))set(false)});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')set(false)});
  window.addEventListener('resize',function(){if(window.innerWidth>720)set(false)});
  var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  var vals=[].slice.call(document.querySelectorAll('.val'));
  function run(el,i){
    var t=+el.dataset.t,d=+el.dataset.d,s=el.dataset.s,dur=1500+i*80;
    function fmt(v){return v.toFixed(d)+s}
    if(reduce){el.textContent=fmt(t);return}
    setTimeout(function(){
      var st=performance.now();
      (function f(n){var p=Math.min(1,(n-st)/dur),e=1-Math.pow(1-p,3);el.textContent=fmt(t*e);if(p<1)requestAnimationFrame(f)})(st);
    },480+i*90);
  }
  var done=false;
  function go(){if(done)return;done=true;vals.forEach(run)}
  var stats=document.getElementById('stats');
  if(!stats)return;
  if('IntersectionObserver' in window){
    new IntersectionObserver(function(es,ob){es.forEach(function(e){if(e.isIntersecting){go();ob.disconnect()}})},{threshold:.25}).observe(stats);
  }else go();
})();
