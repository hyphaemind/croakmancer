/* Board-only SVG. Everything below the spring line stays outside the 768px reel opening. */
const gothicSVG = (view,body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${view}" aria-hidden="true">${body}</svg>`;
function buildGate(layout,rows){
 const h=rows*128, rise=rows===7?64:layout==='b'?208:183;
 const cool=layout==='b', str= cool?'#a9a096':'#a98a61', flash=cool?'#d2bda0':'#d9b77b';
 const lintel=(x,w,y,hh)=>`<rect x="${x}" y="${y}" width="${w}" height="${hh}" rx="1" fill="url(#ashlar)" stroke="#231e1b"/><path d="M${x+1} ${y+1}h${w-2}" stroke="${flash}" opacity=".53"/>`;
 const ring=(dx,dy)=>`M${64-dx} 0Q${105-dx} ${-rise*.49-dy/2} 448 ${-rise-dy}Q${791+dx} ${-rise*.49-dy/2} ${832+dx} 0`;
 const tracery=Array.from({length:16},(_,i)=>{
   const left=i<8, t=((i%8)+.48)/8, u=1-t;
   const x=u*u*45+2*u*t*92+t*t*448, y=2*u*t*(-rise*.49-7)+t*t*(-rise-15), a=-Math.atan2(rise*(.49+.51*t), (92-45)*u+(448-92)*t)*180/Math.PI;
   return `<g transform="translate(${left?x:896-x} ${y}) rotate(${left?a:-a})"><path d="M-10 0Q0-9 10 0Q0 8-10 0Z" fill="#302722" stroke="${str}" stroke-width=".75"/><path d="M-3 0 0-3 3 0 0 3Z" fill="${flash}" opacity=".75"/></g>`;
 }).join('');
 const pier=()=>`${lintel(10,54,0,h)}<path d="M20 8v${h-16}M52 8v${h-16}" stroke="#261f1b" stroke-width="8"/><path d="M19 9v${h-18}M53 9v${h-18}" stroke="${flash}" opacity=".58"/><path d="M27 7h18v${h-14}H27Z" fill="url(#shaft)" stroke="#292420"/>${Array.from({length:Math.ceil(h/64)},(_,i)=>`<path d="M12 ${46+i*64}h14m20 0h16" stroke="#161717" stroke-width="2" opacity=".64"/><path d="M13 ${49+i*64}h12m23 0h13" stroke="${str}" opacity=".58"/>`).join('')}
 ${[0,h-58].map(y=>`<g transform="translate(0 ${y})">${lintel(4,60,0,9)}${lintel(8,56,9,7)}<path d="M12 16h52v26H12Z" fill="#3c352d"/><path d="M17 38q4-17 10-14 5 12 10-3 5 15 10 3 6-3 10 14M22 38h30" fill="none" stroke="${flash}" stroke-width="1.4" opacity=".8"/>${lintel(8,56,42,6)}${lintel(4,60,48,10)}</g>`).join('')}`;
 const body=`<defs><linearGradient id="ashlar"><stop stop-color="#232423"/><stop offset=".28" stop-color="${str}"/><stop offset=".63" stop-color="#5c5044"/><stop offset="1" stop-color="#2b2926"/></linearGradient><linearGradient id="shaft"><stop stop-color="#38312b"/><stop offset=".44" stop-color="${str}"/><stop offset="1" stop-color="#4c3c31"/></linearGradient><linearGradient id="voussoir" x2="0" y2="1"><stop stop-color="${flash}"/><stop offset="1" stop-color="#554337"/></linearGradient><filter id="stone-fleck" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".44" numOctaves="3" seed="31"/><feColorMatrix type="matrix" values="0 0 0 0 .22 0 0 0 0 .16 0 0 0 0 .1 2 0 0 0 -.72"/><feComposite in2="SourceGraphic" operator="in"/><feBlend in2="SourceGraphic" mode="multiply"/></filter></defs>
 <g filter="url(#stone-fleck)"><path id="arch-outline" d="${ring(19,15)}" fill="none" stroke="#1d1815" stroke-width="36"/><path d="${ring(19,15)}" fill="none" stroke="url(#voussoir)" stroke-width="30"/><path d="${ring(29,26)}" fill="none" stroke="${flash}" stroke-width="2"/><path d="${ring(12,8)}" fill="none" stroke="#463527" stroke-width="3"/><path d="${ring(2,1)}" fill="none" stroke="${flash}" stroke-width="1.5"/>
 <path d="${ring(19,15)}" fill="none" stroke="#4c3e32" stroke-width=".8"/>${tracery}<g id="left-pier">${pier()}</g><g id="right-pier" transform="translate(896 0) scale(-1 1)">${pier()}</g>${lintel(53,790,h,12)}</g>`;
 const el=document.querySelector('#gate-frame');
 el.style.setProperty('--gate-rise',`${rise+38}px`);el.style.setProperty('--gate-height',`${rise+38+h+14}px`);
 el.innerHTML=gothicSVG(`0 ${-rise-38} 896 ${rise+38+h+14}`,body);
}
function buildMeter(charge){
 const edge='#a3a397', black='#171b19';
 const arms=[22,59,96].map((y,i)=>`<path d="M107 ${y+29}Q${54-i*2} ${y+54} ${43-i*8} ${y+20}M107 ${y+29}Q${160+i*2} ${y+54} ${171+i*8} ${y+20}"/>`).join('');
 const tiers=Array.from({length:3},(_,i)=>`<g class="candle-tier">${[43-i*8,107,171+i*8].map((x,j)=>{
  const active=i*3+j<charge,y=21+i*37-(j===1?8:0);
  return `<g class="candle${active?' lit':''}" transform="translate(${x} ${y})">${active?'<circle cy="-5" r="22" fill="url(#candle-glow)"/><path class="flame" d="M0-13Q-8-4-3 0Q0 2 4-1Q7-6 0-13Z" fill="#ffc357"/><path d="M0-7Q-4-2 0 0Q4-2 0-7Z" fill="#fff4b3"/>':'<path d="M0 1v-5" stroke="#34312a" stroke-width="2"/>'}<path d="M-5 1q5 3 10 0v17H-5Z" fill="url(#wax)" stroke="#382f24" stroke-width=".6"/><path d="M-2 5v8" stroke="#fff0b9" opacity=".55"/><path d="M-11 17q3 8 11 8t11-8Z" fill="url(#iron)" stroke="${edge}" stroke-width=".7"/></g>`;
 }).join('')}</g>`).join('');
 document.querySelector('#candelabrum').innerHTML=gothicSVG('0 0 214 157',`<defs><linearGradient id="iron"><stop stop-color="#30342d"/><stop offset=".26" stop-color="#a8a493"/><stop offset=".47" stop-color="#3d453e"/><stop offset="1" stop-color="#171c19"/></linearGradient><linearGradient id="wax"><stop stop-color="#988166"/><stop offset=".4" stop-color="${charge?'#ffdfa6':'#d9c6a0'}"/><stop offset="1" stop-color="#a08e71"/></linearGradient><radialGradient id="candle-glow"><stop stop-color="#ffd279" stop-opacity=".58"/><stop offset="1" stop-color="#ffb75c" stop-opacity="0"/></radialGradient></defs>
 <path d="M102 27h10v108q5 9 25 13v5H77v-5q20-4 25-13Z" fill="url(#iron)" stroke="${edge}" stroke-width="1"/><g fill="none" stroke="${black}" stroke-width="7" stroke-linecap="round">${arms}</g><g fill="none" stroke="url(#iron)" stroke-width="4" stroke-linecap="round">${arms}</g><g fill="none" stroke="${edge}" stroke-width=".6" stroke-linecap="round">${arms}</g>${tiers}`);
 document.querySelector('#charge').textContent=`${charge} / 9`;
 document.querySelector('.meter').setAttribute('aria-label',`${charge} of 9 Backfire charges`);
}
