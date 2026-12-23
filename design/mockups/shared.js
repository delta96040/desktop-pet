// Placeholder pets and a pretend desktop, shared by the three mockups.
const K='#23202B';
const two=(d,c,w=7)=>`<path d="${d}" fill="none" stroke="${K}" stroke-width="${w+6}" stroke-linecap="round"/><path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round"/>`;
const eye=(x,y,r=2.8)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${K}" stroke="none"/>`;
const PETS={
shiba:{name:'Shiba',c:'#E8944A',art:`${two('M22 62C7 60 8 41 20 42c8 1 8 10 1 11','#E8944A')}
<path fill="#E8944A" d="M20 64c0-9 14-10 30-9l20 4c6 12 4 21 2 36H62l-1-12H36l-1 12H24c-2-12-6-22-4-31z"/><path fill="#FFF3DF" stroke="none" d="M71 62c3 9 3 17 0 22-6-3-8-12-7-21z"/>
<path fill="#E8944A" d="M48 30 47 9l16 12zM72 21 85 9l1 22z"/><path fill="#E8944A" d="M44 41c0-15 8-20 20-20 16 0 24 9 24 21 0 14-10 20-24 20s-20-8-20-21z"/>
<path fill="#FFF3DF" stroke="none" d="M60 49c0-6 8-8 16-7 7 0 10 3 9 7-2 8-9 11-16 11-6-1-9-5-9-11z"/><g fill="#FFF3DF" stroke="none"><ellipse cx="62" cy="31" rx="3" ry="2"/><ellipse cx="77" cy="31" rx="3" ry="2"/></g>${eye(63,39)}${eye(79,39)}<ellipse cx="80" cy="46" rx="3.4" ry="2.4" fill="${K}" stroke="none"/><path fill="none" d="M79 49c-1 5-5 5-8 3"/>`},
cat:{name:'Pebble',c:'#8391A8',art:`${two('M31 90c-12 2-14 16-5 23','#8391A8')}
<path fill="#8391A8" d="M30 95c-6-24 6-41 22-41 14 2 19 20 18 41z"/><path fill="#F4F1EA" stroke="none" d="M55 60c8 4 10 14 9 24-8 0-13-12-9-24z"/><path fill="none" d="M56 95V83"/>
<path fill="#8391A8" d="M38 30 36 8l17 13zM61 21 76 8l1 23z"/><path fill="#8391A8" d="M34 39c0-14 9-19 22-19 14 0 22 8 22 20s-9 18-22 18-22-7-22-19z"/>
<g stroke-width="2"><circle cx="49" cy="38" r="5.5" fill="#F6D860"/><circle cx="67" cy="38" r="5.5" fill="#F6D860"/></g>${eye(50.5,38,2.6)}${eye(68.5,38,2.6)}<path fill="#E79A9A" stroke="none" d="M56 45h6l-3 3.6z"/><path fill="none" stroke-width="2" d="M59 49c-1 3-4 3-5 2M59 49c1 3 4 3 5 2M50 24v6M56 23v6M62 24v6"/>`},
slime:{name:'Slime',c:'#79C267',art:`<path fill="#79C267" d="M12 91c-3-24 14-46 38-46s41 22 38 46c-1 6-75 6-76 0z"/><path fill="none" stroke="#D6F2C6" stroke-width="5" d="M26 68c3-7 8-11 14-13"/>${eye(42,72,3.6)}${eye(64,72,3.6)}<path fill="#B4483F" d="M48 79h10c0 8-10 8-10 0z"/><g fill="#A9E09A" stroke="none"><circle cx="73" cy="84" r="4"/><circle cx="66" cy="59" r="2.6"/></g>`},
ninja:{name:'Ninja apprentice',c:'#41598A',art:`<path fill="#D4483B" d="M27 32C16 27 11 37 3 32l4 12c9 3 14-1 21-3z"/><path fill="#41598A" d="M34 60h32l5 24H61l-1 11h-9l-1-10-1 10h-9l-1-11H29z"/><path fill="#D4483B" d="M32 72h36l1 7H31z"/>
<circle cx="50" cy="37" r="26" fill="#41598A"/><path fill="#F0C39C" d="M27 35c8-6 38-6 46 0 1 11-8 15-23 15s-24-4-23-15z"/>${eye(43,41,3)}${eye(60,41,3)}<path fill="none" d="m37 35 8 2M66 35l-8 2"/><path fill="#D4483B" d="M25 28c14-7 36-7 50 0v7c-14-6-36-6-50 0z"/>`},
dragon:{name:'Little dragon',c:'#3E9C8C',art:`${two('M28 87C12 88 5 75 13 66','#3E9C8C',8)}<path fill="#F0A24F" d="M38 68C22 61 13 47 16 36c12 2 23 11 28 26z"/><path fill="#3E9C8C" d="M28 95c-8-21 2-38 18-38s23 17 19 38z"/><path fill="#F7E3A8" stroke="none" d="M47 93c-2-14 2-26 10-26 7 5 8 16 5 26z"/>
<path fill="#F7E3A8" d="M46 23 40 7l15 11zM58 20V5l10 15z"/><path fill="#3E9C8C" d="M37 42c-1-16 10-24 23-22 10 1 14 10 24 14 9 4 6 16-4 18-15 6-41 8-43-10z"/><circle cx="62" cy="34" r="5" fill="#fff" stroke-width="2"/>${eye(63.5,34,2.6)}${eye(82,40,1.6)}<path fill="none" d="M86 46c-7 4-14 3-19 0"/>`},
astro:{name:'Star crew',c:'#EDEFF3',art:`<rect x="20" y="57" width="17" height="26" rx="5" fill="#9AA4B5"/><path fill="#EDEFF3" d="M32 59h36l4 24H62l-1 12h-9l-2-9-2 9h-9l-1-12H28z"/><path fill="#E4683A" d="m54 66 10-2 2 9-10 2z"/><path fill="none" stroke-width="2" d="M38 72h8M42 68v8"/>
<circle cx="50" cy="35" r="28" fill="#CDE5F0"/><circle cx="51" cy="38" r="18.5" fill="#B97A56" stroke-width="2.4"/><path fill="${K}" stroke="none" d="M33 36c0-12 9-18 19-17 10 0 18 7 17 18-8-1-13-5-15-10-4 6-12 9-21 9z"/>${eye(45,41,2.5)}${eye(60,41,2.5)}<path fill="none" stroke-width="2.4" d="M49 48c2 3 6 3 8 0"/><path fill="none" stroke="#fff" stroke-width="4" d="M29 26c3-6 7-9 12-11"/>`},
ink:{name:'Ink blob',c:'#4A4763',art:`<path fill="#4A4763" d="M21 95c-12 0-12-13 1-14 1-22 12-32 28-32 5 0 7-9 12-9s4 8 3 12c9 5 13 15 14 29 13 1 13 14 1 14z"/><g fill="#fff" stroke="none"><circle cx="43" cy="71" r="6.5"/><circle cx="63" cy="71" r="6.5"/></g>${eye(45,72,3)}${eye(65,72,3)}`},
gertie:{name:'Gertie',c:'#CFCDC6',art:`<path fill="#CFCDC6" d="M6 91c14-3 15-25 34-30 14-4 18-13 20-31 2-15 13-21 23-17 11 4 11 16 1 18-8 1-10 4-10 15 1 17 0 27-2 49H62l-1-13H43l-1 13H31l-2-14c-7 9-15 13-23 10z"/>${eye(78,20,2.4)}<path fill="none" stroke-width="2.4" d="M90 25c-4 2-8 2-11 0M40 68c4-2 8-2 11 1"/>`},
mug:{name:'Monday mug',c:'#D95B4A',art:`${two('M36 82v11','#D95B4A',4)}${two('M58 82v11','#D95B4A',4)}<path fill="none" stroke-width="12" d="M70 48c16-3 17 20 0 20"/><path fill="none" stroke="#D95B4A" stroke-width="6" d="M70 48c16-3 17 20 0 20"/><path fill="#D95B4A" d="M22 36h50l-3 44c-1 6-43 6-44 0z"/><ellipse cx="47" cy="36" rx="25" ry="7" fill="#5A3A2E"/>${eye(39,59,3)}${eye(56,59,3)}<path fill="none" d="M43 67c3 3 6 3 9 0"/>`},
};
const pet=(id,s=90,cls='',st='')=>`<svg class="pet ${cls}" style="${st}" width="${s}" height="${s}" viewBox="0 0 100 100" overflow="visible" role="img" aria-label="${PETS[id].name}"><g class="pose" stroke="${K}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round">${PETS[id].art}</g></svg>`;
const code=[['def ','export_frames','(clip, out_dir):'],['    ','for ','i, frame ','in ','enumerate(clip.frames):'],['        path = out_dir / ','f"{clip.name}_{i:02}.png"'],['        frame.save(path)'],[''],['    ','return ','len(clip.frames)']];
const editor=`<pre class="code"><i>def</i> export_frames(clip, out_dir):
    <i>for</i> i, frame <i>in</i> enumerate(clip.frames):
        path = out_dir / <b>f"{clip.name}_{i:02}.png"</b>
        frame.save(path)
    <i>return</i> len(clip.frames)


<i>def</i> longest_clip(pet):
    <i>return</i> max(pet.clips, key=<i>lambda</i> c: c.duration)</pre>`;
const lights='<span class="lights"><i></i><i></i><i></i></span>', winbtn='<span class="winbtn"><i>&#8211;</i><i>&#9633;</i><i>&#10005;</i></span>';
const win=(os,title,x,y,w,h,body)=>`<div class="win ${os}" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px"><div class="bar">${os=='mac'?lights:''}<span class="t">${title}</span>${os=='win'?winbtn:''}</div><div class="body">${body}</div></div>`;
function desktop(sel,{os='mac',over=''}){
 document.querySelector(sel).innerHTML=`${os=='mac'?'<div class="menubar"><b>Code</b><span>File</span><span>Edit</span><span>View</span><span class="r">Wed 23 Dec&ensp;14:20</span></div>':'<div class="taskbar"><i></i><i></i><i></i><i></i><span class="r">14:20<br>23/12/2026</span></div>'}
 ${win(os,'export.py',90,190,620,360,editor)}
 ${win(os,'Lab report, draft 3',640,330,470,300,'<div class="doc"><h4>Results</h4><p>The second sample warmed 1.8 °C faster than the first, which matches the thinner wall measured on Monday.</p><p>We repeated the run after replacing the seal. The gap shrank to 0.4 °C, so most of the difference came from the leak and not from the material.</p></div>')}${over}`;
}
// The same settings content in every direction, so only the design differs.
const settings=`<label class="row main"><span>Stay quiet while I work</span><input type="checkbox" class="sw" id="quiet" checked></label>
<div class="sub"><label class="row"><span>Hide in full-screen apps</span><input type="checkbox" class="sw" checked></label><label class="row"><span>Settle down when I'm typing</span><input type="checkbox" class="sw" checked></label><label class="row"><span>Rest during focus sessions</span><input type="checkbox" class="sw" checked></label></div>
<label class="row"><span>Pets out at once</span><select><option>3</option><option>5</option><option>10</option></select></label><label class="row"><span>Hide all pets</span><kbd></kbd></label><label class="row"><span>Sounds</span><input type="checkbox" class="sw"></label>`;
function mountSettings(sel,os='mac'){const e=document.querySelector(sel);e.innerHTML=settings;e.querySelector('kbd').textContent=os=='mac'?'⌥ ⌘ P':'Ctrl Alt P';const q=e.querySelector('#quiet'),s=e.querySelector('.sub'),live=document.querySelector('.live');
 const f=()=>{s.classList.toggle('off',!q.checked);s.querySelectorAll('input').forEach(i=>i.disabled=!q.checked);live&&live.classList.toggle('lively',!q.checked);};q.onchange=f;f();}
