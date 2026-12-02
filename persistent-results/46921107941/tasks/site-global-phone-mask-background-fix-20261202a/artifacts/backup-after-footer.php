








<script>








(function(){








  const header=document.querySelector('.site-header');








  const nav=document.getElementById('primary-nav');








  const mobileButton=document.querySelector('.mobile-menu-toggle');








  const servicesButton=document.querySelector('.nav-services-toggle');








  const megaMenu=document.getElementById('services-mega');








  const cards=Array.from(document.querySelectorAll('.mega-card'));








  if(!header||!nav||!mobileButton||!servicesButton||!megaMenu)return;








  const mobileQuery=window.matchMedia('(max-width: 1100px)');








  function setMega(open){








    megaMenu.hidden=!open;








    servicesButton.setAttribute('aria-expanded',String(open));








  }








  function setMobile(open){








    header.classList.toggle('is-mobile-open',open);








    document.body.classList.toggle('nav-open',open&&mobileQuery.matches);








    mobileButton.setAttribute('aria-expanded',String(open));








    mobileButton.setAttribute('aria-label',open?'Закрыть меню':'Открыть меню');








  }








  function syncCards(){








    cards.forEach(card=>{card.open=!mobileQuery.matches;});








    if(!mobileQuery.matches){setMobile(false);}








    setMega(false);








  }








  mobileButton.addEventListener('click',function(){








    const open=mobileButton.getAttribute('aria-expanded')!=='true';








    setMobile(open);








    if(!open)setMega(false);








  });








  servicesButton.addEventListener('click',function(){








    const open=megaMenu.hidden;








    setMega(open);








  });








  nav.addEventListener('click',function(event){








    const link=event.target.closest('a[href^="#"]');








    if(link){setMega(false);if(mobileQuery.matches)setMobile(false);}








  });








  document.addEventListener('click',function(event){








    if(!nav.contains(event.target)&&!mobileButton.contains(event.target)){








      setMega(false);








      if(mobileQuery.matches)setMobile(false);








    }








  });








  document.addEventListener('keydown',function(event){








    if(event.key==='Escape'){setMega(false);setMobile(false);}








  });








  if(mobileQuery.addEventListener)mobileQuery.addEventListener('change',syncCards);








  else mobileQuery.addListener(syncCards);








  syncCards();








})();








</script>


























<!-- CONTACT_EXPERIENCE_V2 -->








<button class="drawer-backdrop" type="button" data-close-contacts aria-label="Закрыть панель контактов" hidden></button>








<aside class="contact-drawer" id="contact-drawer" role="dialog" aria-modal="true" aria-label="Контакты Servis-Remstroi" aria-hidden="true">








  <div class="drawer-head">








    <div><span class="drawer-eyebrow">SERVIS-REMSTROI</span><h2>Свяжитесь с нами</h2><p>Обсудим ремонт или строительство вашего дома</p></div>








    <button class="drawer-close" type="button" data-close-contacts aria-label="Закрыть контакты">×</button>








  </div>








  <div class="drawer-body">








    <div class="drawer-phone-card">








      <span class="drawer-label">Телефон для связи</span>








      <a class="drawer-phone" href="tel:+79152925564">8 (915) 292-55-64</a>








      <span class="drawer-hours">Москва и Московская область</span>








    </div>








    <div class="drawer-contact-list">








      <a class="drawer-contact-row" href="mailto:alex_stroy2015@mail.ru"><span class="drawer-row-icon" aria-hidden="true">✉</span><span><small>Электронная почта</small><strong>alex_stroy2015@mail.ru</strong></span></a>








      <a class="drawer-contact-row" href="tel:+79152925564"><span class="drawer-row-icon" aria-hidden="true">☎</span><span><small>Позвонить</small><strong>8 (915) 292-55-64</strong></span></a>








    </div>








    <div class="drawer-socials" aria-label="Мессенджеры">





      <a href="https://wa.me/79152925564" target="_blank" rel="noopener noreferrer" class="drawer-social drawer-social-wa" aria-label="Открыть WhatsApp"><img src="assets/images/icons/social-whatsapp.svg" alt="" width="30" height="30"></a>





      <a href="https://max.ru/" target="_blank" rel="noopener noreferrer" class="drawer-social drawer-social-max" aria-label="Открыть MAX"><img src="assets/images/icons/social-max.svg" alt="" width="30" height="30"></a>





    </div>








    <div class="drawer-map-heading"><strong>Москва и Подмосковье</strong><span>Выезжаем на объекты по региону</span></div>








    <div class="drawer-map">








      <iframe title="Карта Москвы и Московской области" data-map-src="https://yandex.ru/map-widget/v1/?ll=37.6176%2C55.7558&z=9&lang=ru_RU" loading="lazy" referrerpolicy="no-referrer-when-downgrade" allowfullscreen></iframe>








    </div>








    <button class="drawer-callback" type="button" data-open-callback>Заказать обратный звонок <span aria-hidden="true">→</span></button>








    <p class="drawer-footnote">Напишите нам удобным способом — ответим и поможем сориентироваться по вашей задаче</p>








  </div>








</aside>

















<div class="callback-overlay" id="callback-modal" hidden aria-hidden="true">








  <section class="callback-dialog" role="dialog" aria-modal="true" aria-labelledby="callback-title">








    <div class="callback-visual">








      <img src="assets/images/hero/servis-hero-house-hq.png" alt="Деревянный дом после профессиональной реставрации">








      <div class="callback-visual-caption"><span>ОТ ФУНДАМЕНТА ДО КРОВЛИ</span><strong>Ваш дом —<br>наша забота</strong><small>Москва и Московская область</small></div>








    </div>








    <div class="callback-content">








      <button class="callback-close" type="button" data-close-callback aria-label="Закрыть форму">×</button>








      <span class="callback-eyebrow">ОБРАТНЫЙ ЗВОНОК</span>








      <h2 id="callback-title">Оставьте заявку</h2>








      <p class="callback-intro">Укажите имя, телефон и направление работ — мы получим заявку по электронной почте и свяжемся с вами.</p>








      <form id="callback-form" action="/submit-application.php" method="post" accept-charset="UTF-8">
        <input type="hidden" name="form_type" value="callback">
        <div aria-hidden="true" style="position:absolute!important;left:-10000px!important;top:auto!important;width:1px;height:1px;overflow:hidden"><label>Не заполняйте это поле<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>








        <label class="callback-field"><span>Ваше имя</span><input name="name" type="text" autocomplete="name" placeholder="Как к вам обращаться" required maxlength="80"></label>








        <label class="callback-field"><span>Номер телефона</span><input name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="+7 (___) ___-__-__" data-phone-mask required></label>








        <label class="callback-field"><span>Какая работа требуется?</span>








          <select name="service">








            <option value="Нужна консультация">Нужна консультация</option>








            <option value="Фундаментные работы">Фундаментные работы</option>








            <option value="Кровельные работы">Кровельные работы</option>








            <option value="Наружная отделка">Наружная отделка</option>








            <option value="Внутренняя отделка">Внутренняя отделка</option>








            <option value="Ремонт и реконструкция">Ремонт и реконструкция</option>








            <option value="Пристройки и террасы">Пристройки и террасы</option>








          </select>








        </label>








        <label class="callback-consent"><input type="checkbox" name="agreement" value="1" required><span>Даю согласие на обработку персональных данных по <a href="/privacy/" target="_blank" rel="noopener">Политике обработки персональных данных</a></span></label>








        <button class="callback-submit" type="submit">Отправить заявку <span aria-hidden="true">→</span></button>








        <p class="callback-note">Заявка будет отправлена на электронную почту. После успешной отправки вы увидите страницу подтверждения.</p>








        <a class="callback-email" href="mailto:alex_stroy2015@mail.ru">Или напишите на alex_stroy2015@mail.ru</a>








        <p class="callback-status" id="callback-status" role="status" aria-live="polite"></p>








      </form>








    </div>








  </section>








</div>

















<div class="floating-actions" aria-label="Быстрые действия">








  <button class="floating-action floating-phone" type="button" data-open-contacts aria-label="Открыть контакты">








    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5.2 3.8h3.1l1.5 4.1-2 1.8a15 15 0 0 0 6.5 6.5l1.8-2 4.1 1.5v3.1c0 1-.8 1.8-1.8 1.8A15.4 15.4 0 0 1 3.4 5.6c0-1 .8-1.8 1.8-1.8Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>








  </button>








  <a class="floating-action floating-whatsapp" href="https://wa.me/79152925564" target="_blank" rel="noopener noreferrer" aria-label="Написать в WhatsApp"><img src="assets/images/icons/social-whatsapp.svg" alt="" width="28" height="28"></a>








  <button class="floating-action floating-top" type="button" aria-label="Наверх" title="Наверх"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m5 14 7-7 7 7M12 7v12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>








</div>

















<script>

















/* CONTACT_EXPERIENCE_V2 */








(function(){








  const header=document.querySelector('.site-header');








  const drawer=document.getElementById('contact-drawer');








  const backdrop=document.querySelector('.drawer-backdrop');








  const modal=document.getElementById('callback-modal');








  const form=document.getElementById('callback-form');








  const topButton=document.querySelector('.floating-top');








  const phoneButtons=[...document.querySelectorAll('[data-open-contacts]')];








  let lastY=window.scrollY;








  let previousFocus=null;

















  function openDrawer(){








    if(!drawer||!backdrop)return;








    previousFocus=document.activeElement;








    backdrop.hidden=false;








    drawer.classList.add('is-open');








    drawer.setAttribute('aria-hidden','false');








    document.body.classList.add('drawer-open');








    phoneButtons.forEach(b=>b.setAttribute('aria-expanded','true'));








    const map=drawer.querySelector('iframe[data-map-src]');








    if(map&&!map.src)map.src=map.dataset.mapSrc;








    const close=drawer.querySelector('[data-close-contacts]');








    if(close)close.focus();








  }








  function closeDrawer(){








    if(!drawer||!backdrop)return;








    drawer.classList.remove('is-open');








    drawer.setAttribute('aria-hidden','true');








    backdrop.hidden=true;








    document.body.classList.remove('drawer-open');








    phoneButtons.forEach(b=>b.setAttribute('aria-expanded','false'));








    if(previousFocus&&typeof previousFocus.focus==='function')previousFocus.focus();








  }








  function openModal(service){








    if(!modal)return;








    closeDrawer();








    previousFocus=document.activeElement;








    modal.hidden=false;








    modal.setAttribute('aria-hidden','false');








    document.body.classList.add('modal-open');








    const select=form&&form.querySelector('[name="service"]');








    if(select&&service){








      const option=[...select.options].find(o=>o.value===service||o.textContent.trim()===service);








      if(option)select.value=option.value;








    }








    const first=form&&form.querySelector('input[name="name"]');








    if(first)first.focus();








  }








  function closeModal(){








    if(!modal)return;








    modal.hidden=true;








    modal.setAttribute('aria-hidden','true');








    document.body.classList.remove('modal-open');








    if(previousFocus&&typeof previousFocus.focus==='function')previousFocus.focus();








  }

















  phoneButtons.forEach(button=>button.addEventListener('click',openDrawer));








  document.querySelectorAll('[data-close-contacts]').forEach(button=>button.addEventListener('click',closeDrawer));








  document.querySelectorAll('[data-open-callback]').forEach(button=>button.addEventListener('click',function(event){








    event.preventDefault();








    const card=event.target.closest('[data-service]');








    openModal(card?card.dataset.service:null);








  }));








  document.querySelectorAll('[data-close-callback]').forEach(button=>button.addEventListener('click',closeModal));








  if(modal){








    modal.addEventListener('click',function(event){if(event.target===modal)closeModal();});








  }








  document.querySelectorAll('a[data-service]').forEach(link=>link.addEventListener('click',function(){








    const select=form&&form.querySelector('[name="service"]');








    if(select){








      const option=[...select.options].find(o=>o.value===link.dataset.service);








      if(option)select.value=option.value;








    }








  }));

















  document.addEventListener('keydown',function(event){








    if(event.key==='Escape'){closeDrawer();closeModal();}








  });

















  function onScroll(){








    const y=window.scrollY||0;








    if(header){








      if(y<90){








        header.classList.remove('is-sticky','is-compact','is-hidden');








      }else{








        header.classList.add('is-sticky','is-compact');








        if(y>lastY+5&&y>180&&!header.classList.contains('is-mobile-open')){








          header.classList.add('is-hidden');








        }else if(y<lastY-3){








          header.classList.remove('is-hidden');








        }








      }








    }








    if(topButton)topButton.classList.toggle('is-visible',y>420);








    lastY=y;








  }








  let scrollQueued=false;








  window.addEventListener('scroll',function(){








    if(!scrollQueued){








      scrollQueued=true;








      window.requestAnimationFrame(function(){onScroll();scrollQueued=false;});








    }








  },{passive:true});








  if(topButton)topButton.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'});});








  onScroll();

















  function phoneMask(value){








    let digits=String(value||'').replace(/\D/g,'');








    if(!digits)return '';








    if(digits.charAt(0)==='8')digits='7'+digits.slice(1);








    else if(digits.charAt(0)!=='7')digits='7'+digits;








    digits=digits.slice(0,11);








    const rest=digits.slice(1);








    let result='+7';








    if(rest.length)result+=' ('+rest.slice(0,3);








    if(rest.length>=3)result+=')';








    if(rest.length>3)result+=' '+rest.slice(3,6);








    if(rest.length>6)result+='-'+rest.slice(6,8);








    if(rest.length>8)result+='-'+rest.slice(8,10);








    return result;








  }








  const phoneInput=form&&form.querySelector('[data-phone-mask]');








  if(phoneInput){








    phoneInput.addEventListener('input',function(){








      const formatted=phoneMask(phoneInput.value);








      phoneInput.value=formatted;








      phoneInput.setCustomValidity('');








    });








    phoneInput.addEventListener('blur',function(){








      const digits=phoneInput.value.replace(/\D/g,'');








      if(digits.length!==11)phoneInput.setCustomValidity('Введите номер полностью: 11 цифр.');








      else phoneInput.setCustomValidity('');








    });








  }








  if(form){
    form.addEventListener('submit',function(event){
      if(!form.reportValidity()){event.preventDefault();return;}
      const phoneInput=form.querySelector('input[name="phone"]');
      const digits=phoneInput ? phoneInput.value.replace(/[^0-9]/g,'') : '';
      if(phoneInput && (digits.length<10 || digits.length>15)){
        event.preventDefault();
        phoneInput.setCustomValidity('Введите корректный номер телефона.');
        phoneInput.reportValidity();
        return;
      }
      if(phoneInput)phoneInput.setCustomValidity('');
      const submit=form.querySelector('button[type="submit"]');
      if(submit){submit.disabled=true;submit.setAttribute('aria-busy','true');}
      const status=document.getElementById('callback-status');
      if(status)status.textContent='Отправляем заявку…';
    });
  }
})();

















</script>









<script>
(function(){
  const root=document.querySelector('[data-review-carousel]');
  const viewport=root&&root.querySelector('[data-review-viewport]');
  const track=root&&root.querySelector('[data-review-track]');
  const prev=root&&root.querySelector('[data-review-prev]');
  const next=root&&root.querySelector('[data-review-next]');
  const counter=root&&root.querySelector('[data-review-counter]');
  const cards=track?[...track.querySelectorAll('[data-review-slide]')]:[];
  if(root&&viewport&&track&&cards.length){
    let index=0;
    let pointerId=null;
    let startX=0;
    let deltaX=0;
    const setIndex=(value)=>{
      index=Math.max(0,Math.min(cards.length-1,value));
      track.style.transition='transform .48s cubic-bezier(.22,.75,.22,1)';
      track.style.transform='translate3d('+(-index*100)+'%,0,0)';
      if(counter)counter.innerHTML=String(index+1).padStart(2,'0')+' <i>/</i> '+String(cards.length).padStart(2,'0');
      if(prev)prev.disabled=index===0||cards.length<2;
      if(next)next.disabled=index===cards.length-1||cards.length<2;
      cards.forEach((card,i)=>card.setAttribute('aria-hidden',String(i!==index)));
    };
    prev&&prev.addEventListener('click',()=>setIndex(index-1));
    next&&next.addEventListener('click',()=>setIndex(index+1));
    viewport.addEventListener('keydown',event=>{
      if(event.key==='ArrowLeft'){event.preventDefault();setIndex(index-1);}
      if(event.key==='ArrowRight'){event.preventDefault();setIndex(index+1);}
    });
    viewport.addEventListener('pointerdown',event=>{
      if(cards.length<2||event.button!==0&&event.pointerType==='mouse')return;
      pointerId=event.pointerId;startX=event.clientX;deltaX=0;
      track.style.transition='none';
      viewport.classList.add('is-dragging');
      if(viewport.setPointerCapture)viewport.setPointerCapture(pointerId);
    });
    viewport.addEventListener('pointermove',event=>{
      if(pointerId===null||event.pointerId!==pointerId)return;
      deltaX=event.clientX-startX;
      track.style.transform='translate3d(calc('+(-index*100)+'% + '+deltaX+'px),0,0)';
    });
    const finishDrag=event=>{
      if(pointerId===null||event.pointerId!==pointerId)return;
      if(viewport.releasePointerCapture&&viewport.hasPointerCapture&&viewport.hasPointerCapture(pointerId))viewport.releasePointerCapture(pointerId);
      viewport.classList.remove('is-dragging');
      if(Math.abs(deltaX)>48)setIndex(index+(deltaX<0?1:-1));
      else setIndex(index);
      pointerId=null;deltaX=0;
    };
    viewport.addEventListener('pointerup',finishDrag);
    viewport.addEventListener('pointercancel',finishDrag);
    setIndex(0);
  }

  const modal=document.querySelector('[data-reviews-modal]');
  const openButton=document.querySelector('[data-reviews-open]');
  const closeButtons=modal?[...modal.querySelectorAll('[data-reviews-close]')]:[];
  let previousFocus=null;
  function openModal(){
    if(!modal)return;
    previousFocus=document.activeElement;
    modal.hidden=false;
    modal.setAttribute('aria-hidden','false');
    document.body.classList.add('reviews-modal-open');
    const close=modal.querySelector('.reviews-modal-close');
    if(close)close.focus();
  }
  function closeModal(){
    if(!modal||modal.hidden)return;
    modal.hidden=true;
    modal.setAttribute('aria-hidden','true');
    document.body.classList.remove('reviews-modal-open');
    if(previousFocus&&typeof previousFocus.focus==='function')previousFocus.focus();
  }
  openButton&&openButton.addEventListener('click',openModal);
  closeButtons.forEach(button=>button.addEventListener('click',closeModal));
  document.addEventListener('keydown',event=>{if(event.key==='Escape')closeModal();});
})();
</script>


<script>

(function(){
 const section=document.querySelector('[data-works-gallery]');
 if(!section||section.dataset.interactiveInit==='true')return;
 section.dataset.interactiveInit='true';
 const track=section.querySelector('[data-works-track]');
 const cards=Array.from(section.querySelectorAll('[data-works-card]'));
 const prev=section.querySelector('[data-works-prev]'),next=section.querySelector('[data-works-next]');
 const counter=section.querySelector('[data-works-current]'),progress=section.querySelector('[data-works-progress]');
 const allButton=section.querySelector('[data-works-all]');
 const allModal=document.querySelector('[data-works-all-modal]'),allGrid=allModal&&allModal.querySelector('[data-works-all-grid]');
 const lightbox=document.querySelector('[data-works-lightbox]'),stage=lightbox&&lightbox.querySelector('[data-works-lightbox-stage]');
 const image=lightbox&&lightbox.querySelector('[data-works-lightbox-image]');
 const title=lightbox&&lightbox.querySelector('[data-works-lightbox-title]');
 const category=lightbox&&lightbox.querySelector('[data-works-lightbox-category]');
 const count=lightbox&&lightbox.querySelector('[data-works-lightbox-count]');
 const lightPrev=lightbox&&lightbox.querySelector('[data-works-lightbox-prev]');
 const lightNext=lightbox&&lightbox.querySelector('[data-works-lightbox-next]');
 if(!track||!cards.length)return;
 let index=0,focusBeforeAll=null,focusBeforeLightbox=null,ignoreClickUntil=0,drag=null,swipe=null,gridBuilt=false;
 function step(){return cards[0].getBoundingClientRect().width+(parseFloat(getComputedStyle(track).columnGap)||0);}
 function update(){
  const s=step(),max=Math.max(0,track.scrollWidth-track.clientWidth);
  const first=Math.min(cards.length,Math.max(1,Math.floor((track.scrollLeft+s*.18)/s)+1));
  const visible=Math.max(1,Math.round((track.clientWidth+(s-cards[0].getBoundingClientRect().width))/s));
  if(counter)counter.textContent=String(first).padStart(2,'0')+'–'+String(Math.min(cards.length,first+visible-1)).padStart(2,'0');
  if(progress)progress.style.width=(max?Math.max(0,Math.min(100,track.scrollLeft/max*100)):100)+'%';
  if(prev)prev.disabled=track.scrollLeft<=3;
  if(next)next.disabled=track.scrollLeft>=max-3;
 }
 function move(dir){track.scrollBy({left:step()*dir,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});}
 prev&&prev.addEventListener('click',()=>move(-1));next&&next.addEventListener('click',()=>move(1));
 track.addEventListener('scroll',()=>requestAnimationFrame(update),{passive:true});
 track.addEventListener('keydown',e=>{if(e.key==='ArrowRight'){e.preventDefault();move(1)}if(e.key==='ArrowLeft'){e.preventDefault();move(-1)}});
 addEventListener('resize',update,{passive:true});
 if('ResizeObserver'in window)new ResizeObserver(update).observe(track);

 track.addEventListener('pointerdown',e=>{
  if(e.pointerType==='mouse'&&e.button!==0)return;
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,scroll:track.scrollLeft,lastX:e.clientX,lastT:performance.now(),v:0,active:false};
 });
 document.addEventListener('pointermove',e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(!drag.active){
   if(Math.max(Math.abs(dx),Math.abs(dy))<6)return;
   if(Math.abs(dy)>Math.abs(dx)){drag=null;return;}
   drag.active=true;track.classList.add('is-dragging');track.style.scrollSnapType='none';track.style.scrollBehavior='auto';
  }
  if(drag.active){
   if(e.cancelable)e.preventDefault();
   track.scrollLeft=drag.scroll-dx;
   const now=performance.now(),elapsed=Math.max(1,now-drag.lastT);
   drag.v=(e.clientX-drag.lastX)/elapsed;drag.lastX=e.clientX;drag.lastT=now;
  }
 },{passive:false});
 function endDrag(e){
  if(!drag||e.pointerId!==drag.id)return;
  const d=drag;drag=null;if(!d.active)return;
  ignoreClickUntil=Date.now()+90;track.classList.remove('is-dragging');
  track.style.scrollSnapType='';track.style.scrollBehavior='';
  const max=Math.max(0,track.scrollWidth-track.clientWidth);
  track.scrollTo({left:Math.max(0,Math.min(max,track.scrollLeft-d.v*145)),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
 }
 document.addEventListener('pointerup',endDrag);document.addEventListener('pointercancel',endDrag);
 track.addEventListener('click',e=>{if(Date.now()<ignoreClickUntil){e.preventDefault();e.stopImmediatePropagation();}},true);

 function lock(){document.body.classList.toggle('works-gallery-modal-open',!!((allModal&&!allModal.hidden)||(lightbox&&!lightbox.hidden)));}
 function buildGrid(){
  if(!allGrid||gridBuilt)return;
  cards.forEach((card,i)=>{
   const clone=card.cloneNode(true),trigger=clone.querySelector('[data-works-open-lightbox]');
   clone.classList.add('works-all-card');
   if(trigger)trigger.dataset.worksIndex=String(i);
   allGrid.appendChild(clone);
  });
  gridBuilt=true;
 }
 function openAll(){
  if(!allModal)return;buildGrid();focusBeforeAll=document.activeElement;
  allModal.hidden=false;allModal.setAttribute('aria-hidden','false');lock();
  allModal.querySelector('.works-all-close')?.focus();
 }
 function closeAll(){
  if(!allModal||allModal.hidden)return;
  if(lightbox&&!lightbox.hidden)closeLight(false);
  allModal.hidden=true;allModal.setAttribute('aria-hidden','true');lock();
  focusBeforeAll?.focus?.();
 }
 allButton&&allButton.addEventListener('click',openAll);
 allModal&&allModal.querySelectorAll('[data-works-all-close]').forEach(x=>x.addEventListener('click',closeAll));

 function render(i,dir=0,animate=false){
  index=(i+cards.length)%cards.length;const card=cards[index],photo=card.querySelector('img');
  const h=card.querySelector('h3'),cat=card.querySelector('.works-gallery-category');
  if(animate&&image){image.style.transition='none';image.style.opacity='0';image.style.transform='translateX('+(dir>0?22:-22)+'px)';}
  if(image){image.src=photo.currentSrc||photo.src;image.alt=photo.alt||h?.textContent.trim()||'Фотография работ';}
  if(title)title.textContent=h?.textContent.trim()||'';
  if(category)category.textContent=cat?.textContent.trim()||'';
  if(count)count.textContent=String(index+1).padStart(2,'0')+' / '+String(cards.length).padStart(2,'0');
  if(animate&&image)requestAnimationFrame(()=>{image.style.transition='transform .28s ease,opacity .2s ease';image.style.opacity='1';image.style.transform='translateX(0)';});
  else if(image){image.style.transition='';image.style.opacity='1';image.style.transform='translateX(0)';}
 }
 function openLight(i){
  if(!lightbox)return;focusBeforeLightbox=document.activeElement;
  lightbox.hidden=false;lightbox.setAttribute('aria-hidden','false');render(i,0,false);lock();
  lightbox.querySelector('.works-lightbox-close')?.focus();
 }
 function closeLight(restore=true){
  if(!lightbox||lightbox.hidden)return;
  lightbox.hidden=true;lightbox.setAttribute('aria-hidden','true');lock();
  if(restore)focusBeforeLightbox?.focus?.();
 }
 function changeLight(dir){render(index+dir,dir,true);}
 section.addEventListener('click',e=>{
  const t=e.target.closest('[data-works-open-lightbox]');
  if(!t||!section.contains(t)||Date.now()<ignoreClickUntil)return;
  e.preventDefault();openLight(Number(t.dataset.worksIndex)||0);
 });
 allGrid&&allGrid.addEventListener('click',e=>{
  const t=e.target.closest('[data-works-open-lightbox]');
  if(!t)return;e.preventDefault();openLight(Number(t.dataset.worksIndex)||0);
 });
 lightPrev&&lightPrev.addEventListener('click',()=>changeLight(-1));
 lightNext&&lightNext.addEventListener('click',()=>changeLight(1));
 lightbox&&lightbox.querySelectorAll('[data-works-lightbox-close]').forEach(x=>x.addEventListener('click',()=>closeLight()));
 stage&&stage.addEventListener('pointerdown',e=>{
  if(e.target.closest('button'))return;
  if(e.pointerType==='mouse'&&e.button!==0)return;
  swipe={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0,active:false};
 });
 document.addEventListener('pointermove',e=>{
  if(!swipe||e.pointerId!==swipe.id)return;
  const dx=e.clientX-swipe.x,dy=e.clientY-swipe.y;
  if(!swipe.active){
   if(Math.max(Math.abs(dx),Math.abs(dy))<5)return;
   if(Math.abs(dy)>Math.abs(dx)){swipe=null;return;}
   swipe.active=true;stage.classList.add('is-dragging');image.style.transition='none';
  }
  if(swipe.active){if(e.cancelable)e.preventDefault();swipe.dx=dx;image.style.transform='translateX('+dx+'px)';}
 },{passive:false});
 function endSwipe(e){
  if(!swipe||e.pointerId!==swipe.id)return;
  const s=swipe;swipe=null;stage.classList.remove('is-dragging');
  if(s.active&&Math.abs(s.dx)>52)changeLight(s.dx<0?1:-1);
  else if(image){image.style.transition='transform .24s ease';image.style.transform='translateX(0)';}
 }
 document.addEventListener('pointerup',endSwipe);document.addEventListener('pointercancel',endSwipe);
 document.addEventListener('keydown',e=>{
  if(lightbox&&!lightbox.hidden){
   if(e.key==='Escape'){e.preventDefault();closeLight();}
   if(e.key==='ArrowLeft'){e.preventDefault();changeLight(-1);}
   if(e.key==='ArrowRight'){e.preventDefault();changeLight(1);}
  }else if(allModal&&!allModal.hidden&&e.key==='Escape'){e.preventDefault();closeAll();}
 });
 update();
})();

</script>

<script>

(function(){
 const section=document.querySelector('[data-works-gallery]');
 if(!section||section.dataset.interactiveInit==='true')return;
 section.dataset.interactiveInit='true';
 const track=section.querySelector('[data-works-track]');
 const cards=Array.from(section.querySelectorAll('[data-works-card]'));
 const prev=section.querySelector('[data-works-prev]'),next=section.querySelector('[data-works-next]');
 const counter=section.querySelector('[data-works-current]'),progress=section.querySelector('[data-works-progress]');
 const allButton=section.querySelector('[data-works-all]');
 const allModal=document.querySelector('[data-works-all-modal]'),allGrid=allModal&&allModal.querySelector('[data-works-all-grid]');
 const lightbox=document.querySelector('[data-works-lightbox]'),stage=lightbox&&lightbox.querySelector('[data-works-lightbox-stage]');
 const image=lightbox&&lightbox.querySelector('[data-works-lightbox-image]');
 const title=lightbox&&lightbox.querySelector('[data-works-lightbox-title]');
 const category=lightbox&&lightbox.querySelector('[data-works-lightbox-category]');
 const count=lightbox&&lightbox.querySelector('[data-works-lightbox-count]');
 const lightPrev=lightbox&&lightbox.querySelector('[data-works-lightbox-prev]');
 const lightNext=lightbox&&lightbox.querySelector('[data-works-lightbox-next]');
 if(!track||!cards.length)return;
 let index=0,focusBeforeAll=null,focusBeforeLightbox=null,ignoreClickUntil=0,drag=null,swipe=null,gridBuilt=false;
 function step(){return cards[0].getBoundingClientRect().width+(parseFloat(getComputedStyle(track).columnGap)||0);}
 function update(){
  const s=step(),max=Math.max(0,track.scrollWidth-track.clientWidth);
  const first=Math.min(cards.length,Math.max(1,Math.floor((track.scrollLeft+s*.18)/s)+1));
  const visible=Math.max(1,Math.round((track.clientWidth+(s-cards[0].getBoundingClientRect().width))/s));
  if(counter)counter.textContent=String(first).padStart(2,'0')+'–'+String(Math.min(cards.length,first+visible-1)).padStart(2,'0');
  if(progress)progress.style.width=(max?Math.max(0,Math.min(100,track.scrollLeft/max*100)):100)+'%';
  if(prev)prev.disabled=track.scrollLeft<=3;
  if(next)next.disabled=track.scrollLeft>=max-3;
 }
 function move(dir){track.scrollBy({left:step()*dir,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});}
 prev&&prev.addEventListener('click',()=>move(-1));next&&next.addEventListener('click',()=>move(1));
 track.addEventListener('scroll',()=>requestAnimationFrame(update),{passive:true});
 track.addEventListener('keydown',e=>{if(e.key==='ArrowRight'){e.preventDefault();move(1)}if(e.key==='ArrowLeft'){e.preventDefault();move(-1)}});
 addEventListener('resize',update,{passive:true});
 if('ResizeObserver'in window)new ResizeObserver(update).observe(track);

 track.addEventListener('pointerdown',e=>{
  if(e.pointerType==='mouse'&&e.button!==0)return;
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,scroll:track.scrollLeft,lastX:e.clientX,lastT:performance.now(),v:0,active:false};
 });
 document.addEventListener('pointermove',e=>{
  if(!drag||e.pointerId!==drag.id)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(!drag.active){
   if(Math.max(Math.abs(dx),Math.abs(dy))<6)return;
   if(Math.abs(dy)>Math.abs(dx)){drag=null;return;}
   drag.active=true;track.classList.add('is-dragging');track.style.scrollSnapType='none';track.style.scrollBehavior='auto';
  }
  if(drag.active){
   if(e.cancelable)e.preventDefault();
   track.scrollLeft=drag.scroll-dx;
   const now=performance.now(),elapsed=Math.max(1,now-drag.lastT);
   drag.v=(e.clientX-drag.lastX)/elapsed;drag.lastX=e.clientX;drag.lastT=now;
  }
 },{passive:false});
 function endDrag(e){
  if(!drag||e.pointerId!==drag.id)return;
  const d=drag;drag=null;if(!d.active)return;
  ignoreClickUntil=Date.now()+90;track.classList.remove('is-dragging');
  track.style.scrollSnapType='';track.style.scrollBehavior='';
  const max=Math.max(0,track.scrollWidth-track.clientWidth);
  track.scrollTo({left:Math.max(0,Math.min(max,track.scrollLeft-d.v*145)),behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
 }
 document.addEventListener('pointerup',endDrag);document.addEventListener('pointercancel',endDrag);
 track.addEventListener('click',e=>{if(Date.now()<ignoreClickUntil){e.preventDefault();e.stopImmediatePropagation();}},true);

 function lock(){document.body.classList.toggle('works-gallery-modal-open',!!((allModal&&!allModal.hidden)||(lightbox&&!lightbox.hidden)));}
 function buildGrid(){
  if(!allGrid||gridBuilt)return;
  cards.forEach((card,i)=>{
   const clone=card.cloneNode(true),trigger=clone.querySelector('[data-works-open-lightbox]');
   clone.classList.add('works-all-card');
   if(trigger)trigger.dataset.worksIndex=String(i);
   allGrid.appendChild(clone);
  });
  gridBuilt=true;
 }
 function openAll(){
  if(!allModal)return;buildGrid();focusBeforeAll=document.activeElement;
  allModal.hidden=false;allModal.setAttribute('aria-hidden','false');lock();
  allModal.querySelector('.works-all-close')?.focus();
 }
 function closeAll(){
  if(!allModal||allModal.hidden)return;
  if(lightbox&&!lightbox.hidden)closeLight(false);
  allModal.hidden=true;allModal.setAttribute('aria-hidden','true');lock();
  focusBeforeAll?.focus?.();
 }
 allButton&&allButton.addEventListener('click',openAll);
 allModal&&allModal.querySelectorAll('[data-works-all-close]').forEach(x=>x.addEventListener('click',closeAll));

 function render(i,dir=0,animate=false){
  index=(i+cards.length)%cards.length;const card=cards[index],photo=card.querySelector('img');
  const h=card.querySelector('h3'),cat=card.querySelector('.works-gallery-category');
  if(animate&&image){image.style.transition='none';image.style.opacity='0';image.style.transform='translateX('+(dir>0?22:-22)+'px)';}
  if(image){image.src=photo.currentSrc||photo.src;image.alt=photo.alt||h?.textContent.trim()||'Фотография работ';}
  if(title)title.textContent=h?.textContent.trim()||'';
  if(category)category.textContent=cat?.textContent.trim()||'';
  if(count)count.textContent=String(index+1).padStart(2,'0')+' / '+String(cards.length).padStart(2,'0');
  if(animate&&image)requestAnimationFrame(()=>{image.style.transition='transform .28s ease,opacity .2s ease';image.style.opacity='1';image.style.transform='translateX(0)';});
  else if(image){image.style.transition='';image.style.opacity='1';image.style.transform='translateX(0)';}
 }
 function openLight(i){
  if(!lightbox)return;focusBeforeLightbox=document.activeElement;
  lightbox.hidden=false;lightbox.setAttribute('aria-hidden','false');render(i,0,false);lock();
  lightbox.querySelector('.works-lightbox-close')?.focus();
 }
 function closeLight(restore=true){
  if(!lightbox||lightbox.hidden)return;
  lightbox.hidden=true;lightbox.setAttribute('aria-hidden','true');lock();
  if(restore)focusBeforeLightbox?.focus?.();
 }
 function changeLight(dir){render(index+dir,dir,true);}
 section.addEventListener('click',e=>{
  const t=e.target.closest('[data-works-open-lightbox]');
  if(!t||!section.contains(t)||Date.now()<ignoreClickUntil)return;
  e.preventDefault();openLight(Number(t.dataset.worksIndex)||0);
 });
 allGrid&&allGrid.addEventListener('click',e=>{
  const t=e.target.closest('[data-works-open-lightbox]');
  if(!t)return;e.preventDefault();openLight(Number(t.dataset.worksIndex)||0);
 });
 lightPrev&&lightPrev.addEventListener('click',()=>changeLight(-1));
 lightNext&&lightNext.addEventListener('click',()=>changeLight(1));
 lightbox&&lightbox.querySelectorAll('[data-works-lightbox-close]').forEach(x=>x.addEventListener('click',()=>closeLight()));
 stage&&stage.addEventListener('pointerdown',e=>{
  if(e.target.closest('button'))return;
  if(e.pointerType==='mouse'&&e.button!==0)return;
  swipe={id:e.pointerId,x:e.clientX,y:e.clientY,dx:0,active:false};
 });
 document.addEventListener('pointermove',e=>{
  if(!swipe||e.pointerId!==swipe.id)return;
  const dx=e.clientX-swipe.x,dy=e.clientY-swipe.y;
  if(!swipe.active){
   if(Math.max(Math.abs(dx),Math.abs(dy))<5)return;
   if(Math.abs(dy)>Math.abs(dx)){swipe=null;return;}
   swipe.active=true;stage.classList.add('is-dragging');image.style.transition='none';
  }
  if(swipe.active){if(e.cancelable)e.preventDefault();swipe.dx=dx;image.style.transform='translateX('+dx+'px)';}
 },{passive:false});
 function endSwipe(e){
  if(!swipe||e.pointerId!==swipe.id)return;
  const s=swipe;swipe=null;stage.classList.remove('is-dragging');
  if(s.active&&Math.abs(s.dx)>52)changeLight(s.dx<0?1:-1);
  else if(image){image.style.transition='transform .24s ease';image.style.transform='translateX(0)';}
 }
 document.addEventListener('pointerup',endSwipe);document.addEventListener('pointercancel',endSwipe);
 document.addEventListener('keydown',e=>{
  if(lightbox&&!lightbox.hidden){
   if(e.key==='Escape'){e.preventDefault();closeLight();}
   if(e.key==='ArrowLeft'){e.preventDefault();changeLight(-1);}
   if(e.key==='ArrowRight'){e.preventDefault();changeLight(1);}
  }else if(allModal&&!allModal.hidden&&e.key==='Escape'){e.preventDefault();closeAll();}
 });
 update();
})();

</script>

<script id="site-button-sheen-init">
(function(){
  var selector = 'button, a.btn, [role="button"]';
  function enhance(root){
    if(!root) return;
    var elements = [];
    if(root.nodeType === 1 && root.matches && root.matches(selector)) elements.push(root);
    if(root.querySelectorAll) elements = elements.concat(Array.prototype.slice.call(root.querySelectorAll(selector)));
    elements.forEach(function(el){
      if(el.getAttribute('data-button-sheen-ready') === 'true') return;
      if(window.getComputedStyle(el).position === 'static') el.classList.add('button-sheen-position');
      el.classList.add('button-sheen-target');
      el.setAttribute('data-button-sheen-ready','true');
    });
  }
  enhance(document);
  var observer = new MutationObserver(function(records){
    records.forEach(function(record){
      record.addedNodes.forEach(function(node){
        if(node.nodeType === 1) enhance(node);
      });
    });
  });
  if(document.documentElement) observer.observe(document.documentElement,{childList:true,subtree:true});
})();
</script>

</body></html>