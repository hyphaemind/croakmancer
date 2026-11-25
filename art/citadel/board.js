const $ = s => document.querySelector(s);
const q = new URLSearchParams(location.search);
const layout = ['a','b','bonus'].includes(q.get('layout')) ? q.get('layout') : 'a';
const stage = $('#stage');
stage.classList.add(layout);
function scale(){stage.style.setProperty('--scale', Math.min(innerWidth/1920,innerHeight/1080));}
addEventListener('resize',scale); scale();
const cols=6, rows=layout==='bonus'?7:5;
$('.size').textContent=`${cols} × ${rows}`;
$('.round-name').textContent=rows===7?'BONUS · STAGE III':'BASE GAME';
if(rows===7) $('.reel-top span').textContent='128 × 128 PX CELLS';
$('#room').textContent=layout==='b'?'The Emerald Chapel':layout==='bonus'?'The Citadel · Bonus':'The Gilded Court';
// SF-C low objects and Scatter; Wise is the approved premium cutout. No H2.
const art={R:['board-l1.webp','Crimson potion'],B:['board-l2.webp','Sapphire flask'],T:['board-diamond-stone.svg','Faceted diamond magic stone'],S:['board-s.webp','Royal spellbook'],H:['H1_wise.png','Croaksworth']};
const boards={a:'RBTRBS BHTRBT TBRSTH RBTBTR TRBHRB',b:'TSBTRB RBTHTR BRTBRS THTRBT BRBHTR',bonus:'RBTRBS BHTRBT TBRSTH RBTBTR TRBHRB BTSRTB RHTBTR'};
const initial=boards[layout].replace(/ /g,'');
function render(seq){
  $('#grid').replaceChildren(...Array.from(seq,key=>{
    const cell=document.createElement('div');cell.className='cell';
    const image=new Image(); const [path,alt]=art[key];
    image.src=path;image.alt=alt;image.draggable=false;image.className=key==='H'?'h1':key.toLowerCase();
    cell.append(image);return cell;
  }));
}
render(initial);
buildGate(layout,rows);
buildMeter(rows===7?9:0);
const svg=(view,body)=>`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}" aria-hidden="true">${body}</svg>`;
const g=(id,stops)=>`<linearGradient id="${id}" x2=".81" y2="1" gradientUnits="objectBoundingBox">${stops.map(([p,c])=>`<stop offset="${p}" stop-color="${c}"/>`).join('')}</linearGradient>`;
const brass=[['0','#805933'],['.19','#f9d798'],['.39','#aa783a'],['.56','#593a23'],['.77','#d7a85c'],['1','#5b3d22']];
const dialTicks=Array.from({length:72},(_,i)=>`<path d="M160 26v${i%6===0?12:4}" transform="rotate(${i*5} 160 144)" stroke="${i%6===0?'#f5ce84':'#a8804a'}" stroke-width="${i%6===0?2:1}"/>`).join('');
const dialPetals=Array.from({length:12},(_,i)=>`<g transform="rotate(${i*30} 160 144)"><path d="M160 64Q142 86 160 104Q178 86 160 64Z" fill="${i%3===0?'#26584e':'#1f3027'}" stroke="#b58956"/><circle cx="160" cy="72" r="2.5" fill="#f7d99a"/></g>`).join('');
$('#astrolabe').innerHTML=svg('0 0 320 333',`<defs>${g('metal',brass)}${g('dial',[['0','#525644'],['.5','#242c23'],['1','#101b19']])}</defs>
 <path d="M152 250h16l9 34 43 21v8H100v-8l43-21Z" fill="url(#metal)" stroke="#392d20" stroke-width="3"/><ellipse cx="160" cy="315" rx="72" ry="10" fill="#3c2e20" stroke="#bd985c" stroke-width="3"/>
 <circle cx="160" cy="144" r="132" fill="#221d16" stroke="url(#metal)" stroke-width="11"/><circle cx="160" cy="144" r="124" fill="url(#dial)" stroke="#d2ad72" stroke-width="2"/>
 <circle cx="160" cy="144" r="109" fill="#24261b" stroke="url(#metal)" stroke-width="8"/>${dialTicks}<circle cx="160" cy="144" r="94" fill="url(#dial)" stroke="#ba9256" stroke-width="2"/>${dialPetals}
 <ellipse cx="160" cy="144" rx="98" ry="43" transform="rotate(-29 160 144)" fill="none" stroke="url(#metal)" stroke-width="5"/><ellipse cx="160" cy="144" rx="86" ry="39" transform="rotate(56 160 144)" fill="none" stroke="#a88653" stroke-width="2"/>
 <path d="M160 48l8 74 59 22-59 9-8 87-9-87-58-9 58-22Z" fill="url(#metal)" stroke="#e2be7f" stroke-width="1.2"/><circle cx="160" cy="144" r="15" fill="#23372b" stroke="#e0b775" stroke-width="3"/><circle cx="160" cy="144" r="8" fill="#92c39b" stroke="#19261e" stroke-width="3"/>`);
$('#font').innerHTML=svg('0 0 238 110',`<defs>${g('font-metal',brass)}${g('font-water',[['0','#8ec49b'],['.33','#39694e'],['1','#102c28']])}</defs>
 <path d="M71 73l16 16-7 7H158l-7-7 16-16Z" fill="url(#font-metal)" stroke="#684e2c"/><ellipse cx="119" cy="96" rx="68" ry="8" fill="#473729" stroke="#b68c53" stroke-width="2"/>
 <path d="M16 52Q29 89 119 89Q209 89 222 52Z" fill="url(#font-metal)" stroke="#5a452b" stroke-width="2"/><ellipse cx="119" cy="53" rx="103" ry="22" fill="url(#font-water)" stroke="#d2b579" stroke-width="4"/><ellipse cx="119" cy="49" rx="59" ry="11" fill="none" stroke="#a9d7a288"/>
 <path d="M119 53c-20-21-15-32 0-43 15 11 20 22 0 43ZM119 53c-22-3-30-8-35-25 16 2 28 9 35 25Zm0 0c22-3 30-8 35-25-16 2-28 9-35 25Z" fill="#adc17a" stroke="#324c32" stroke-width="2"/><circle cx="119" cy="36" r="5" fill="#ffe6a1"/>`);
$('#cast-icon').innerHTML=svg('0 0 32 32','<path fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" d="M8 25 22 11M21 3v5m0 6v5m-8-8h5m6 0h5M8 8v5m-2-2h5m14 11v5m-2-2h5"/>');
$('#settings').innerHTML=svg('0 0 32 32','<path fill="none" stroke="currentColor" stroke-width="1.8" d="m13 3 6 0 1 4 3 1 4-1 3 5-3 3v3l3 3-3 5-4-1-3 1-1 4h-6l-1-4-3-1-4 1-3-5 3-3v-3l-3-3 3-5 4 1 3-1Z"/><circle cx="16" cy="16" r="5" fill="none" stroke="currentColor" stroke-width="2"/>');
let bet=1,balance=1250,round=0,autoTimer,toaster;
const money=n=>n.toLocaleString('en-US',{style:'currency',currency:'USD'});
const toast=text=>{const el=$('#toast');el.textContent=text;el.classList.add('toast-on');clearTimeout(toaster);toaster=setTimeout(()=>el.classList.remove('toast-on'),1400);};
$('#minus').onclick=()=>{$('#bet').value=money(bet=Math.max(.5,bet-.5));};
$('#plus').onclick=()=>{$('#bet').value=money(bet=Math.min(10,bet+.5));};
$('#cast').onclick=()=>{if(balance<bet)return toast('Not enough demo balance.');$('#balance').value=money(balance-=bet); round++;const key='RBTRBSHT';render(Array.from(initial,(_,i)=>key[(i*19+(i%5)*(i+round)+round)%key.length]).join(''));toast('Cast recorded');};
$('#auto').onclick=()=>{if(autoTimer){clearInterval(autoTimer);autoTimer=null;}else{autoTimer=setInterval(()=>$('#cast').click(),2200);}$('#auto').setAttribute('aria-pressed',!!autoTimer);};
addEventListener('keydown',e=>{if(e.code==='Space'&&document.activeElement===document.body&&!document.querySelector('dialog[open]')){e.preventDefault();$('#cast').click();}});
function proclaim(){
 const trumpet=(id)=>svg('0 0 270 145',`<defs>${g(id,brass)}</defs><path d="M32 55h133q35 0 64-32v79q-29-32-64-32H32Z" fill="url(#${id})" stroke="#c49c5d" stroke-width="3"/><ellipse cx="232" cy="63" rx="11" ry="42" fill="url(#${id})" stroke="#ebc688" stroke-width="3"/><path d="M59 75v27q0 16 17 16h49q17 0 17-16V74" fill="none" stroke="#bb9152" stroke-width="9"/><path d="M74 67v30m22-30v30m22-30v30" stroke="#d4a461" stroke-width="6"/><path d="M19 53h19v18H19Z" fill="#dfb675"/><path d="m206 15 13-13m30 109 15 12m-66-12-19 19" stroke="#ecd092" stroke-width="3"/>`);
 $('#trumpets').innerHTML=trumpet('trumpet-l')+trumpet('trumpet-r');
 $('#confetti').innerHTML=Array.from({length:90},(_,i)=>{let x=(i*61.79)%116-8;let y=(i*43.55)%107-5;if(x>27&&x<73&&y>7&&y<87)x=x<50?x-27:x+27;return `<i style="left:${x}%;top:${y}%;height:${4+i%9}px;width:${3+i%6}px;--angle:${i*47}deg;--piece:${['#f1c56b','#929f65','#a85138','#f3ddaa'][i%4]}"></i>`;}).join('');
 stage.classList.add('royal');$('#proclamation').showModal();
 $('#proclamation').addEventListener('close',()=>stage.classList.remove('royal'),{once:true});
}
if(q.get('proclamation')==='1') proclaim();
