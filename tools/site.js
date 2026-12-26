{
  const top = document.querySelector('.top');
  const burger = document.querySelector('.burger');
  burger.addEventListener('click', () => {
    const open = top.classList.toggle('menu-open');
    burger.setAttribute('aria-expanded', open);
  });
  for (const btn of document.querySelectorAll('.has-sub > button')) {
    btn.addEventListener('click', e => {
      const li = btn.parentElement;
      const open = !li.classList.contains('open');
      for (const o of document.querySelectorAll('.has-sub.open')) { o.classList.remove('open'); o.firstElementChild.setAttribute('aria-expanded', 'false'); }
      if (open) { li.classList.add('open'); btn.setAttribute('aria-expanded', 'true'); }
      e.stopPropagation();
    });
  }
  document.addEventListener('click', e => {
    if (!e.target.closest('.has-sub')) for (const o of document.querySelectorAll('.has-sub.open')) o.classList.remove('open');
  });
}
{
  // Tap or click an image to view it full size; tap again to zoom to its actual size.
  const box = document.createElement('div');
  box.className = 'lightbox';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', 'Image viewer');
  box.innerHTML = '<button type="button" class="lb-close" aria-label="Close">×</button><div class="lb-scroll"><img alt=""></div><p class="lb-hint">Tap the picture to zoom · pinch to zoom on phones</p>';
  document.body.appendChild(box);
  const big = box.querySelector('img');
  const close = () => { box.classList.remove('show', 'zoomed'); document.body.style.overflow = ''; };
  const open = img => {
    big.src = img.currentSrc || img.src;
    big.alt = img.alt || '';
    box.classList.add('show');
    document.body.style.overflow = 'hidden';
    box.querySelector('.lb-close').focus();
  };
  for (const img of document.querySelectorAll('main img')) {
    const link = img.closest('a[href]');
    const href = link ? link.getAttribute('href') || '' : '';
    // pictures that link to another page keep working as links
    if (link && !/\.(png|jpe?g|gif|webp)$/i.test(href.split('?')[0])) continue;
    img.classList.add('zoomable');
    img.tabIndex = 0;
    const go = e => { e.preventDefault(); open(img); };
    (link || img).addEventListener('click', go);
    img.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') go(e); });
  }
  big.addEventListener('click', e => { e.stopPropagation(); box.classList.toggle('zoomed'); });
  box.querySelector('.lb-close').addEventListener('click', close);
  box.addEventListener('click', e => { if (e.target === box || e.target.classList.contains('lb-scroll')) close(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && box.classList.contains('show')) close(); });
}
{
  // very small images (icons, logos) keep their own size on phones and tablets
  const mark = img => { if (img.naturalWidth && img.naturalWidth < 160) img.classList.add('tiny'); };
  for (const img of document.querySelectorAll('main img')) img.complete ? mark(img) : img.addEventListener('load', () => mark(img));
}

// click-to-play YouTube: privacy-enhanced player, no related videos from other channels, back to thumbnail when finished
(function(){
  function thumb(box){
    var id=box.getAttribute('data-id');
    box.innerHTML='<button type="button" aria-label="Play video" style="background-image:url(https://i.ytimg.com/vi/'+id+'/hqdefault.jpg)"><span class="play">▶</span></button>';
  }
  document.addEventListener('click',function(e){
    var btn=e.target.closest('.yt-lite button'); if(!btn) return;
    var box=btn.parentNode, id=box.getAttribute('data-id');
    var f=document.createElement('iframe');
    f.src='https://www.youtube-nocookie.com/embed/'+id+'?autoplay=1&rel=0&playsinline=1&iv_load_policy=3&enablejsapi=1&origin='+encodeURIComponent(location.origin);
    f.title='Video'; f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen=true;
    box.innerHTML=''; box.appendChild(f);
    f.addEventListener('load',function(){
      try{f.contentWindow.postMessage(JSON.stringify({event:'listening',id:id,channel:'widget'}),'*');}catch(_){}
    });
  });
  window.addEventListener('message',function(e){
    if(!/^https:\/\/www\.youtube(-nocookie)?\.com$/.test(e.origin||'')) return;
    var d; try{d=typeof e.data==='string'?JSON.parse(e.data):e.data;}catch(_){return;}
    var ended=(d.event==='onStateChange'&&d.info===0)||(d.event==='infoDelivery'&&d.info&&d.info.playerState===0);
    if(!ended) return;
    document.querySelectorAll('.yt-lite iframe').forEach(function(f){ if(f.contentWindow===e.source) thumb(f.parentNode); });
  });
})();
