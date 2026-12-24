const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)],root=document.documentElement;
const STILL=matchMedia('(prefers-reduced-motion: reduce)').matches,PHONE=/iPhone|iPad|Android/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1),WIN=/Win/.test(navigator.platform||navigator.userAgent);
root.classList.add(WIN&&!PHONE?'win':'mac');STILL&&root.classList.add('still');PHONE&&root.classList.add('phone');location.search==='?share'&&root.classList.add('share');
const PET=Object.fromEntries(PETS.map(p=>[p.id,p])),cl=(x,a=0,b=1)=>Math.min(Math.max(x,a),b),mix=(a,b,t)=>a+(b-a)*t,part=(x,a,b)=>cl((x-a)/(b-a)),ease=x=>x<.5?2*x*x:1-Math.pow(-2*x+2,2)/2;
const pen=document.createElement('canvas').getContext('2d'),LABEL=getComputedStyle(root).getPropertyValue('--disp'),COLS=12;
const small=()=>innerWidth<761;

/* One pet, drawn from its sheet. x is its middle, y its feet, or its hands when it hangs. */
class Sprite{
 constructor(p,file,home){this.p=p;this.el=document.createElement('div');this.el.className='pet';this.el.setAttribute('aria-hidden','true');this.i=document.createElement('i');this.el.append(this.i);this.i.style.backgroundImage=`url(${file})`;home.append(this.el)}
 size(k){if(k===this.k)return;this.k=k;const[w,h]=this.p.cell;this.el.style.width=w*k+'px';this.el.style.height=h*k+'px';this.i.style.backgroundSize=w*k*COLS+'px auto'}
 tall(c='idle'){const q=this.p.clips[c];return(q.ground-q.top)*this.k}
 reach(){return this.p.clips.climb.reach*this.k}
 put(c,x,y,{flip=false,t=0,turn=0,sx=1,sy=1}={}){const q=this.p.clips[c],[w,h]=this.p.cell,k=this.k;let n=0;if(!STILL){let a=t%q.ms.reduce((s,m)=>s+m,0);while(a>=q.ms[n]){a-=q.ms[n];n++}}
  n+=q.first;const at=c==='hang'?q.top:q.ground,s=this.el.style;this.i.style.backgroundPosition=`${-(n%COLS)*w*k}px ${-Math.floor(n/COLS)*h*k}px`;
  s.transformOrigin=`${w*k/2}px ${at*k}px`;s.transform=`translate(${x-w*k/2}px,${y-at*k}px) rotate(${turn}deg) scale(${flip?-sx:sx},${sy})`}
 show(on){this.el.style.visibility=on?'visible':'hidden'}
}

/* Printed boxes */
function fitName(name,wide=74,big=14.6){pen.font=`100px ${LABEL}`;const w=s=>pen.measureText(s.toUpperCase()).width/100,ws=name.split(' ');let best=[name],size=Math.min(big,wide/w(name));
 for(let i=1;i<ws.length;i++){const c=[ws.slice(0,i).join(' '),ws.slice(i).join(' ')],s=Math.min(big,wide/Math.max(...c.map(w)));if(s>size+.3){size=s;best=c}}return[best.join('\n'),size]}
function face(p){const[n,s]=fitName(p.name),i=p.n-1;return`<span class="sl"><span class="ln"></span><span class="no"><span>No. ${p.n}</span><span>1 pet</span></span><span class="sh ${p.shape}"></span><span class="art" style="background-position:${i%6*20}% ${Math.floor(i/6)*25}%"></span><b style="font-size:${s}cqw">${n}</b></span>`}
const inks=p=>`--b:${p.ink[0]};--f:${p.ink[1]};--s:${p.ink[2]}`;
$('#front').innerHTML=`<div class="bx large" style="${inks(PET.tabby)}">${face(PET.tabby)}</div>`;$('#front .art').style.backgroundPosition='';
$('#grid').innerHTML=PETS.map(p=>`<button class="bx" data-id="${p.id}" aria-pressed="false" aria-label="${p.name}" style="${inks(p)}"><span class="tray"></span>${face(p)}</button>`).join('');

/* Letters as something to stand on: the top of the capitals, and the line they stand on */
function letters(el){const r=el.getBoundingClientRect(),s=getComputedStyle(el);pen.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;const m=pen.measureText(el.textContent.trim().toUpperCase()),f=m.fontBoundingBoxAscent+m.fontBoundingBoxDescent,base=r.top+(r.height-f)/2+m.fontBoundingBoxAscent;return{left:r.left,right:r.right,top:base-m.actualBoundingBoxAscent,base}}
/* Another computer may have another heavy font. Whatever it is, the words fit. */
function fit(el,room){el.style.fontSize='';const f=parseFloat(getComputedStyle(el).fontSize),w=el.getBoundingClientRect().width;if(w>room)el.style.fontSize=f*room/w+'px'}

/* The story: one cat, and the scroll moves it */
const hero=$('#hero'),box=$('#solid'),tray=$('#tray'),cat=$('#cat'),bar=$('#bar'),matchBox=$('#match'),flame=$('#match svg'),wood=$('.wood'),ash=$('.ash'),clock=$('#clock'),cup=$('#cup');
const acts=Object.fromEntries(['walk','climb','hang','hush'].map(n=>{const s=$('.'+n),pane=$('.pane',s);return[n,{s,pane,word:$('.word',s),cat:new Sprite(CAT,'assets/cat.webp',pane)}]})),jump=new Sprite(CAT,'assets/cat.webp',$('.pane',hero));jump.show(0);
let W,H,k,gut,from=null;
function size(){W=root.clientWidth;H=$('.pane',hero).clientHeight;gut=parseFloat(getComputedStyle($('h1')).left);k=(small()?.5:cl(H/900*.82,.45,1.05))/CAT.sharper;
 const h1=$('h1');h1.style.fontSize='';const wide=Math.max(...$$('span',h1).map(s=>s.getBoundingClientRect().width)),room=small()?W-2*gut:W*.575-gut;if(wide>room)h1.style.fontSize=parseFloat(getComputedStyle(h1).fontSize)*room/wide+'px';
 $$('.all h2,.also h2,.get h2').forEach(h=>{h.style.fontSize='';const m=Math.max(...$$('span',h).map(s=>{s.style.maxWidth='none';return s.getBoundingClientRect().width}));if(m>W-2*gut)h.style.fontSize=parseFloat(getComputedStyle(h).fontSize)*(W-2*gut)/m+'px'});
 for(const n in acts){const a=acts[n],o=a.pane.getBoundingClientRect(),see=()=>{const l=letters(a.word);return{left:l.left-o.left,right:l.right-o.left,top:l.top-o.top,base:l.base-o.top}};a.cat.size(k);fit(a.word,W-2*gut-(n==='climb'?a.cat.reach()*1.6:0));if(n==='hang'){a.word.style.top='';a.word.style.top=-see().top-1+'px'}a.l=see()}}
const prog=s=>{if(STILL)return .42;const r=s.getBoundingClientRect();return -r.top/(r.height-H)},near=s=>{const r=s.getBoundingClientRect();return r.bottom>-20&&r.top<H+20};
function story(t){
 if(near(hero)){const q=STILL?0:prog(hero),o=ease(part(q,0,.5));tray.style.transform=`translateY(${-box.offsetHeight*(.13+.6*o)}px)`;box.style.top=mix(small()?42:25,small()?56:63,o)/100*H+'px';if(small())$('.say1 p').style.opacity=1-cl(o*2.5);cat.classList.toggle('yay',q>.36);
  const g=part(q,.62,1.15);if(g>0){if(!from){const r=cat.getBoundingClientRect(),a=$('.pane',hero).getBoundingClientRect();from=[r.left+r.width/2-a.left,r.bottom-a.top,r.height]}
   const[x0,y0,h0]=from;jump.size(mix(h0/CAT.clips.happy.ground,k,cl(g*1.6)));jump.put('fall',mix(x0,W*.42,g),mix(y0,H*1.35,g)-4*H*.42*g*(1-g),{t,turn:-14*g});jump.show(1);cat.style.visibility='hidden'}else if(from||cat.style.visibility){jump.show(0);from=null;cat.style.visibility=''}}
 let a=acts.walk;if(near(a.s)){const q=prog(a.s),c=a.cat,l=a.l,x0=l.left+W*.12,x1=l.right-c.tall()*.2,d=STILL?1:part(q,-.32,.04),w=part(q,.06,.8),f=part(q,.82,1.25);
  if(d<1)c.put('fall',x0,mix(-H*.05,l.top+2,d*d),{t});else if(f>0)c.put('fall',mix(x1,x1+W*.12,f),mix(l.top,H*1.4,f)-H*.4*f*(1-f),{t});else c.put(w>0&&w<1?'walk':'idle',mix(x0,x1,w),l.top+3,{t:w>0&&w<1?w*(x1-x0)/(k*CAT.sharper*190)*896:t})}
 a=acts.climb;if(near(a.s)){const q=prog(a.s),c=a.cat,x=W-c.reach()+3,d=STILL?1:part(q,-.25,.02),u=part(q,.05,.85);if(d<1)c.put('fall',mix(W*.7,x,d),mix(-20,H*.86,d*d),{t});else c.put('climb',x,mix(H*.86,c.tall('climb')*.86,u),{t:u*H/(k*CAT.sharper*70)*300})}
 a=acts.hang;if(near(a.s)){const q=prog(a.s),c=a.cat,l=a.l,x=mix(l.left,l.right,.62),f=part(q,.8,1.25);f>0?c.put('fall',x,l.base+c.tall('hang')+f*f*H*1.1,{t}):c.put('hang',x,l.base-6*k,{t,turn:STILL?0:Math.sin(t/700)*3})}
 a=acts.hush;if(near(a.s)){const q=prog(a.s),c=a.cat,b=part(q,.02,.86),w=W-2*gut-20,left=(1-b)*w,x=W-gut-(small()?64:104),y=H*.95,d=STILL?1:part(q,-.3,0),s=Math.round(1500*(1-b));wood.style.width=left+'px';wood.style.visibility=b>=1?'hidden':'';ash.style.width=w-left+'px';flame.style.left=left-31+'px';flame.style.transform=b>=1?'scale(0)':STILL?'':`scale(${1+.05*Math.sin(t/90)},${1+.07*Math.sin(t/130)})`;
  clock.textContent=`${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`;d<1?c.put('fall',x,y*d*d,{t}):c.put(b>=1?'happy':'sit',x,y,{t});cup.style.visibility=b>=1?'visible':'hidden';cup.style.transform=`translate(${x-c.tall()*.46-66}px,${y-56}px)`}}

/* Live pets. They stand on headlines and boxes, climb the sides, hang from the top, and can be thrown. */
const OUT=new Map(),zone=$('#boxes'),ledges=$$('.all h2 span:first-child,.also h2 span'),live=document.createElement('div');document.body.append(live);
let world={w:0,ceil:0,floor:0,tops:[],on:false};
function look(){const top=Math.max(0,zone.getBoundingClientRect().top),floor=Math.min(innerHeight,$('#get').getBoundingClientRect().top+4),tops=[];world={w:root.clientWidth,ceil:top,floor,tops,on:top<floor-150};if(!world.on)return;
 ledges.forEach((e,i)=>{const r=e.getBoundingClientRect();if(r.bottom>0&&r.top<floor){const l=letters(e);tops.push({id:'h'+i,x0:l.left,x1:l.right,y:l.top+2})}});
 const g=$('#grid').getBoundingClientRect();if(g.bottom>0&&g.top<floor){let last=null;for(const b of $$('.bx',$('#grid'))){const y=b.offsetTop;if(y!==last){last=y;tops.push({id:'r'+y,x0:g.left,x1:g.right,y:b.getBoundingClientRect().top+2})}}}}
class Live{
 constructor(p,x,y){this.s=new Sprite(p,`assets/pets/${p.id}.webp`,live);this.s.size(small()?.42:.56);Object.assign(this,{x,y,vx:0,vy:0,state:'air',act:'idle',left:1,dir:Math.random()<.5?-1:1,squash:0,on:null});const e=this.s.el;e.classList.add('live');
  e.onpointerdown=v=>{e.setPointerCapture(v.pointerId);this.state='held';this.trail=[[v.clientX,v.clientY,v.timeStamp]];this.off=[this.x-v.clientX,this.y-v.clientY];this.moved=0;v.preventDefault()};
  e.onpointermove=v=>{if(this.state!=='held')return;const l=this.trail.at(-1);this.moved+=Math.abs(v.clientX-l[0])+Math.abs(v.clientY-l[1]);this.x=v.clientX+this.off[0];this.y=v.clientY+this.off[1];this.trail.push([v.clientX,v.clientY,v.timeStamp]);if(this.trail.length>6)this.trail.shift();STILL&&this.draw(0)};
  e.onpointerup=v=>{if(this.state!=='held')return;const a=this.trail[0],b=this.trail.at(-1),late=v.timeStamp-b[2]>90,d=Math.max(16,b[2]-a[2])/1000;this.vx=late?0:cl((b[0]-a[0])/d,-1800,1800);this.vy=late?0:cl((b[1]-a[1])/d,-1800,1500);this.state='air';this.thrown=this.moved>=6;if(!this.thrown){this.vx=0;this.vy=-420;this.cheer=1}if(STILL)this.settle()};
  e.onpointercancel=()=>{if(this.state==='held'){this.state='air';this.vx=this.vy=0}}}
 settle(){look();const below=[...world.tops,{id:'floor',x0:-1e4,x1:1e4,y:world.floor}].filter(p=>p.y>=this.y-4&&this.x>p.x0&&this.x<p.x1).sort((a,b)=>a.y-b.y)[0];this.y=below?below.y:world.floor;this.on=below?below.id:'floor';this.state='ground';this.act='sit';this.draw(0)}
 pick(){const r=Math.random();this.act=r<.55?'walk':r<.75?'idle':r<.9?'sit':'happy';this.left=this.act==='walk'?2+Math.random()*5:1.5+Math.random()*2.5;if(Math.random()<.5)this.dir*=-1}
 climb(side){const w=world;this.state='wall';this.on=null;this.dir=side;this.goal=w.ceil+this.s.tall()*(Math.random()<.7?1.05:1.6+Math.random()*1.5)}
 tick(dt,t){const w=world,s=this.s,half=s.p.cell[0]*s.k*.3,hold=s.reach();this.left-=dt;this.squash=Math.max(0,this.squash-dt);
  if(this.state==='air'){const py=this.y;this.vy=Math.min(this.vy+2300*dt,1700);this.x+=this.vx*dt;this.y+=this.vy*dt;
   if(this.x<hold||this.x>w.w-hold){const side=this.x<hold?-1:1;this.x=side<0?hold:w.w-hold;if(this.thrown&&this.y<w.floor-40&&this.y>w.ceil){this.climb(side);this.thrown=0}this.vx*=-.3}
   if(this.vy>0&&this.state==='air')for(const p of[...w.tops,{id:'floor',x0:-99,x1:w.w+99,y:w.floor}])if(py<=p.y+2&&this.y>=p.y&&p.y-s.tall()*.5>w.ceil&&this.x>p.x0-half&&this.x<p.x1+half){this.y=p.y;this.on=p.id;this.state='ground';this.squash=this.vy>500?.2:0;this.vx=this.vy=0;this.thrown=0;this.act=this.cheer?'happy':'idle';this.left=this.cheer?1.6:.8;this.cheer=0;break}
   if(this.state==='air'&&this.y>w.floor){this.y=w.floor-1}}
  else if(this.state==='ground'){const p=this.on==='floor'?{x0:hold,x1:w.w-hold,y:w.floor}:w.tops.find(q=>q.id===this.on);
   if(!p||p.y>w.floor+4||p.y-s.tall()*.5<w.ceil){this.state='air';this.y=Math.max(p?p.y+6:this.y,w.ceil);if(this.y>w.floor){this.y=w.floor;this.on='floor';this.state='ground'}}
   else{this.y=p.y;if(this.x<p.x0-half||this.x>p.x1+half){this.on==='floor'?this.x=cl(this.x,hold,w.w-hold):this.state='air'}if(this.left<=0)this.pick();
    if(this.act==='walk'){this.x+=this.dir*s.k*150*dt;const e=this.dir<0?p.x0:p.x1;if(this.dir*(this.x-e)>0){if(this.on==='floor'){if(Math.random()<.7)this.climb(this.dir);else this.dir*=-1}else if(Math.random()<.45){this.x+=this.dir*half;this.vx=this.dir*130;this.vy=-260;this.state='air'}else{this.x=e;this.dir*=-1}}}}}
  else if(this.state==='wall'){this.x=this.dir<0?hold:w.w-hold;this.y=Math.max(Math.min(this.y,w.floor)-s.k*95*dt,w.ceil+s.tall());if(this.y<=Math.max(this.goal,w.ceil+s.tall()*1.05)){if(this.goal<w.ceil+s.tall()*1.2){this.state='hang';this.left=3+Math.random()*3;this.x-=this.dir*hold*.6}else{this.state='air';this.vx=-this.dir*260;this.vy=-320}}}
  else if(this.state==='hang'&&this.left<=0){this.state='air';this.y=w.ceil+s.tall('hang')}
  this.draw(t)}
 draw(t){const s=this.state,z=this.squash?Math.sin(Math.PI*this.squash/.2)*.16:0,c={air:'fall',held:'held',wall:'climb',hang:'hang'}[s]||this.act;
  this.s.put(c,this.x,s==='hang'?world.ceil:this.y,{t,flip:this.dir<0&&(c==='walk'||c==='climb'),turn:STILL?0:s==='hang'?Math.sin(t/600)*3:s==='held'?cl((this.trail.at(-1)[0]-this.trail[0][0])*.4,-24,24):0,sx:1+z*.7,sy:1-z})}
}
const most=()=>small()?6:12,boxOf=id=>$(`.bx[data-id="${id}"]`,$('#grid'));
function told(){$('#home').hidden=OUT.size<2}
function comeOut(id,x,y,hop=true){if(OUT.size>=most())goHome(OUT.keys().next().value);const p=new Live(PET[id],x,y);if(hop){p.vy=-700;p.vx=(Math.random()-.5)*300;p.cheer=1}OUT.set(id,p);const b=boxOf(id);b.classList.add('open');b.setAttribute('aria-pressed','true');$('#said').textContent=PET[id].name+' is out.';told();if(STILL)p.settle();return p}
function goHome(id){OUT.get(id)?.s.el.remove();OUT.delete(id);const b=boxOf(id);b.classList.remove('open');b.setAttribute('aria-pressed','false');$('#said').textContent=PET[id].name+' is back in its box.';told()}
$('#grid').onclick=e=>{const b=e.target.closest('.bx');if(!b)return;const id=b.dataset.id;if(OUT.has(id))return goHome(id);const r=b.getBoundingClientRect();look();comeOut(id,r.left+r.width/2,r.top+30)};
$('#home').onclick=()=>[...OUT.keys()].forEach(goHome);

/* The bar takes the colour of what is under it */
const DARK=['climb','hush','also'],parts=$$('main>section');
function paintBar(){const s=parts.find(e=>{const r=e.getBoundingClientRect();return r.top<=34&&r.bottom>34});if(!s)return;const has=c=>s.classList.contains(c);bar.classList.toggle('dark',DARK.some(has));bar.classList.toggle('shy',has('hang'));bar.classList.toggle('tight',has('hang'));bar.classList.toggle('off',has('get')||(!has('act')&&s.getBoundingClientRect().top<-60))}

let last=0,met=false;
function run(t){const dt=Math.min((t-last)/1000,.05);last=t;paintBar();if(zone.getBoundingClientRect().top>-20)story(t);look();live.style.visibility=world.on?'':'hidden';$$('.pet',live).length&&(live.style.display=world.on?'':'none');
 if(world.on){if(!met&&world.ceil<innerHeight*.45){met=true;if(!OUT.has('tabby')){const l=letters(ledges[0]);comeOut('tabby',mix(l.left,l.right,.6),world.ceil+10,false)}}if(!STILL)for(const p of OUT.values())p.tick(dt,t)}
 if(!STILL)requestAnimationFrame(run)}
if(STILL)addEventListener('scroll',()=>requestAnimationFrame(t=>{run(t);if(world.on)for(const p of OUT.values())if(p.state==='ground'){const q=p.on==='floor'?{y:world.floor}:world.tops.find(o=>o.id===p.on);p.y=q?q.y:-999;p.draw(0)}}),{passive:true});
const again=()=>{size();from=null;STILL&&run(0)};addEventListener('resize',again);document.fonts.ready.then(()=>{again();requestAnimationFrame(run)});
box.onclick=()=>scrollTo({top:hero.offsetTop+(hero.offsetHeight-H)*.5,behavior:STILL?'auto':'smooth'});

/* Downloads. A computer gets the file and lands on its steps. A phone sends the page to a computer. */
$$('.dl[data-os]').forEach(a=>a.addEventListener('click',()=>{if(!PHONE)setTimeout(()=>$('#on-'+a.dataset.os).scrollIntoView({block:'center',behavior:STILL?'auto':'smooth'}),500)}));
if(PHONE)[$('.dls'),$('.two')].forEach(w=>{const b=document.createElement('button');b.className='dl send';b.textContent='Send this to your computer';b.onclick=async()=>{const url=location.href.split(/[?#]/)[0];try{if(navigator.share)await navigator.share({title:'AnyPets for Mac and Windows',url});else{await navigator.clipboard.writeText(url);b.textContent='Link copied'}}catch{}};w.prepend(b)});
