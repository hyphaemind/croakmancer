/* Citadel payoff tableaux. All times are 60 Hz design frames; audio and the base plate belong to the host. */
(() => {
  'use strict';
  const W = 960, H = 540, X = 480, Y = 248, TAU = Math.PI * 2;
  const GOLD = '#f6ca77', IVORY = '#ffe9b7', MINT = '#92eabb', VIOLET = '#d0a1ff';
  const FONT = 'Georgia, serif', UI = 'system-ui, sans-serif';
  const TIERS = ['BIG HEX', 'MEGA HEX', 'EPIC HEX', 'CROAKMANCER'];
  const cuts = [0, 58, 116, 174, 226];
  const formatter = new Intl.NumberFormat('en-US', {minimumFractionDigits:2, maximumFractionDigits:2});
  const sCurve = t => t * t * (3 - 2 * t);
  const lerp = (a,b,t) => a + (b - a) * t;
  const seed = (i,j = 0) => ((i * 149 + 59 * j + 71 * i * j + 37) % 991) / 991;
  const quiet = e => e.reduce || e.turbo;
  const time = (e,a,b,f = e.f) => e.clamp((f - a) / (b - a));
  const smooth = (e,a,b,f) => sCurve(time(e,a,b,f));
  const decay = (e,a,b,f) => 1 - smooth(e,a,b,f);

  function scope(ctx, fn) { ctx.save(); try { fn(); } finally { ctx.restore(); } }
  function opacity(ctx, a, fn) {
    if (a <= 0) return;
    scope(ctx, () => { ctx.globalAlpha *= a; fn(); });
  }
  function rect(ctx,x,y,w,h,color) { ctx.fillStyle = color; ctx.fillRect(x,y,w,h); }
  function image(e,key,x,y,w,h = w) { if (e.art[key]) e.draw(e.art[key],x,y,w,h); }
  function path(ctx,points) {
    ctx.beginPath(); ctx.moveTo(points[0][0],points[0][1]);
    for (let i = 1; i < points.length; i++) ctx.lineTo(points[i][0],points[i][1]);
  }
  function line(ctx,points,color,width) { path(ctx,points); ctx.strokeStyle=color; ctx.lineWidth=width; ctx.stroke(); }
  function shape(ctx,points,color) { path(ctx,points); ctx.closePath(); ctx.fillStyle=color; ctx.fill(); }
  function ellipse(ctx,x,y,rx,ry,color,width = 1) {
    ctx.beginPath(); ctx.ellipse(x,y,Math.max(.01,rx),Math.max(.01,ry),0,0,TAU);
    ctx.strokeStyle=color; ctx.lineWidth=width; ctx.stroke();
  }
  function glow(ctx,x,y,rx,inner,mid) {
    const g=ctx.createRadialGradient(x,y,0,x,y,rx);
    g.addColorStop(0,inner); g.addColorStop(.45,mid); g.addColorStop(1,'transparent');
    rect(ctx,x-rx,y-rx,rx*2,rx*2,g);
  }
  function text(ctx,value,x,y,size,color = IVORY,family = FONT,max = W - 40) {
    ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.font=`bold ${size}px ${family}`;
    ctx.strokeStyle='#081411'; ctx.lineWidth=Math.max(2,size*.09); ctx.lineJoin='round';
    ctx.strokeText(value,x,y,max); ctx.fillStyle=color; ctx.fillText(value,x,y,max);
  }
  function plate(ctx,x,y,w,h,color) {
    const p=[[x+12,y],[x+w-12,y],[x+w,y+h/2],[x+w-12,y+h],[x+12,y+h],[x,y+h/2]];
    shape(ctx,p,'rgba(9,23,20,.94)'); ctx.strokeStyle=color; ctx.lineWidth=1.4; ctx.stroke();
    line(ctx,[[x+23,y+5],[x+w-23,y+5]],'rgba(235,192,113,.26)',1);
    line(ctx,[[x+23,y+h-5],[x+w-23,y+h-5]],'rgba(235,192,113,.26)',1);
  }
  function emit(e,x,y,a,b,n,c,r,f = e.f) {
    if (f >= a && f < b) e.particle(x,y,time(e,a,b,f),quiet(e) ? Math.min(3,n) : n,c,quiet(e) ? r*.45 : r);
  }
  function hit(e,x,y,a,b,c,r,f = e.f) {
    if (!quiet(e) && f >= a && f < b) e.hit(x,y,time(e,a,b,f),c,r);
  }
  function goldRays(ctx,x,y,r,turn,n) {
    const g=ctx.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,'rgba(255,242,179,.75)'); g.addColorStop(.42,'rgba(238,179,74,.60)');
    g.addColorStop(1,'rgba(201,119,35,.16)');
    for (let i=0;i<n;i++) {
      const a=turn+TAU*i/n, k=.022+.07*seed(i,6), rr=r*(i%3===0?1.27:1.06);
      shape(ctx,[[x,y],[x+Math.cos(a-k)*rr,y+Math.sin(a-k)*rr],[x+Math.cos(a+k)*rr,y+Math.sin(a+k)*rr]],g);
    }
  }
  function star(ctx,x,y,r,color) {
    shape(ctx,[[x,y-r],[x+r*.18,y-r*.19],[x+r*.72,y],[x+r*.18,y+r*.16],
      [x,y+r],[x-r*.18,y+r*.16],[x-r*.72,y],[x-r*.18,y-r*.19]],color);
  }

  // Wise's open, half and closed artwork shares one fixed 1:1 registration rect.
  // Windup, hitstop and six impact layers affect the scene around him, never his face.
  function premiumWin(e) {
    const {ctx,f}=e, still=quiet(e), blast=f>=95, t=Math.max(95,f<98?95:f), a=time(e,98,203,t);
    scope(ctx,()=>{
      rect(ctx,0,0,W,H,'rgba(3,17,15,.70)');
      glow(ctx,X,Y,374,'rgba(35,105,78,.52)','rgba(19,57,41,.22)');
      // 90-94: aperture contracts. 95-97: all impact FX share frame 95.
      if (f>=90 && f<95) opacity(ctx,smooth(e,89,95),()=>ellipse(ctx,X,Y,lerp(220,172,time(e,89,95)),179,GOLD,1.4));
      if (blast) {
        const lift=still?.39:lerp(.76,.29,a), reach=still?670:lerp(220,760,e.ease(a*2));
        // 1) ray field to the edges, 2) bloom behind H1, 3) shockwave, 4) contact glints,
        // 5) pooled debris, 6) a short edge-only impact recoil (disabled in quiet paths).
        opacity(ctx,lift,()=>goldRays(ctx,X,Y,reach,still?.17:.17+.24*a,still?13:21));
        opacity(ctx,still?.43:.85-.38*a,()=>glow(ctx,X,Y,still?570:lerp(278,675,a),'rgba(255,203,98,.75)','rgba(196,108,36,.32)'));
        opacity(ctx,still?.45:decay(e,109,154,t),()=>{
          const radius=still?194:lerp(165,650,e.ease(time(e,95,143,t)));
          ellipse(ctx,X,Y,radius,radius*.72,GOLD,still?1.3:3); hit(e,X,Y,98,122,GOLD,138,t);
        });
        const n=still?6:23;
        for (let i=0;i<n;i++) {
          const angle=TAU*(i/n+.13), d=still?215+seed(i)*165:lerp(175,465,a)+seed(i,2)*173;
          const px=X+Math.cos(angle)*d, py=Y+Math.sin(angle)*d*.7;
          opacity(ctx,(still?.62:.95-.59*a)*(.6+seed(i,1)*.4),()=>star(ctx,px,py,3+seed(i,4)*9,IVORY));
        }
        for (let i=0;i<4;i++) {
          const angle=TAU*i/4+.38;
          emit(e,X+192*Math.cos(angle),Y+149*Math.sin(angle),98+i*3,168+i*4,14,GOLD,370,t);
        }
        if (!still && t<119) {
          const recoil=3*Math.cos((t-95)*.75)*decay(e,98,119,t);
          opacity(ctx,.63*decay(e,98,125,t),()=>{
            line(ctx,[[23+recoil,119],[23+recoil,27],[183+recoil,27]],GOLD,2);
            line(ctx,[[937-recoil,421],[937-recoil,513],[777-recoil,513]],GOLD,2);
          });
        }
      }
      const size=354, px=X-size/2, py=Y-size/2-12;
      image(e,'H',px,py,size);
      const blink=f<56?smooth(e,24,56):decay(e,67,90);
      if (blink>0 && e.art.closed) {
        if (e.art.half && !still) {
          opacity(ctx,Math.min(1,blink*2),()=>image(e,'half',px,py,size));
          opacity(ctx,Math.max(0,blink*2-1),()=>image(e,'closed',px,py,size));
        } else opacity(ctx,still ? (blink >= .97 ? 1 : 0) : blink,()=>image(e,'closed',px,py,size));
      }
      opacity(ctx,smooth(e,105,130),()=>{
        plate(ctx,236,419,488,63,GOLD); text(ctx,'ROYAL PROCLAMATION',X,436,12,GOLD,UI);
        text(ctx,'All Hail the Croakmancer',X,459,26,IVORY);
      });
    });
  }

  function ratio(e,fallback) {
    return Number.isFinite(e.win) && Number.isFinite(e.bet) && e.bet>0 ? Math.max(0,e.win/e.bet) : fallback;
  }
  function amount(value) { return formatter.format(value)+'×'; }
  function win(e) {
    const {ctx,grid:g,f}=e, still=quiet(e), t=f<8?Math.min(5,f):f;
    const marks=[1,2,3,4].map((col,i)=>[g.x+(col+.5)*g.cell,g.y+([1,2,2,3][i]+.5)*g.cell]);
    scope(ctx,()=>{
      const pull=still?0:time(e,0,5), release=still?1:e.ease(time(e,8,28)), r=.5*g.cell;
      if (f>=5) {
        opacity(ctx,.33+.67*decay(e,38,84),()=>{
          line(ctx,marks,'rgba(40,205,135,.42)',9); line(ctx,marks,MINT,1.8);
        });
      }
      for(let i=0;i<marks.length;i++) {
        const [x,y]=marks[i], sy=still?1:f<5?lerp(1,1.13,pull):lerp(.70,1,release);
        const sx=still?1:f<5?lerp(1,.92,pull):lerp(1.20,1,release);
        glow(ctx,x,y,r*1.9,'rgba(108,240,157,.48)','rgba(52,138,93,.18)');
        rect(ctx,x-r+1,y-r+1,g.cell-2,g.cell-2,'rgba(9,37,27,.80)');
        ctx.strokeStyle=i%2?MINT:GOLD; ctx.lineWidth=1.25; ctx.strokeRect(x-r+2,y-r+2,g.cell-4,g.cell-4);
        const size=g.cell*.78; image(e,'R',x-size*sx/2,y+size/2-size*sy,size*sx,size*sy);
        emit(e,x,y,8+i*2,46+i*3,10,i%2?MINT:GOLD,112,t);
      }
      hit(e,marks[1][0],marks[1][1],8,30,MINT,90,t);
      // Count-up 8-74 (eased, pitch rises in the host), then an 18% punch-scale 74-86 as it lands.
      const fin=still?1:1+.18*Math.sin(Math.PI*time(e,74,86));
      opacity(ctx,smooth(e,8,24),()=>{
        ctx.save(); ctx.translate(X,481); ctx.scale(fin,fin); ctx.translate(-X,-481);
        plate(ctx,X-160,459,320,44,GOLD); text(ctx,'WIN  ·  '+amount(ratio(e,12.5)*e.ease(time(e,8,74))),X,481,23);
        ctx.restore();
      });
    });
  }

  // The board proof's candelabrum uses three offset tiers of three wax candles.
  function wick(index) { return [804 + (index%3-1)*(33+4*Math.floor(index/3)),362+17*Math.floor(index/3)]; }
  function flame(ctx,x,y,r) {
    glow(ctx,x,y,19*r,'rgba(255,203,104,.60)','rgba(225,116,37,.22)');
    ctx.beginPath(); ctx.moveTo(x,y-10*r); ctx.bezierCurveTo(x-3*r,y-5*r,x-6*r,y+1,x,y+1);
    ctx.bezierCurveTo(x+6*r,y+1,x+2*r,y-5*r,x,y-10*r);
    ctx.fillStyle=GOLD; ctx.fill();
    ctx.beginPath(); ctx.moveTo(x,y-5*r); ctx.quadraticCurveTo(x-4*r,y+1,x,y+1);
    ctx.quadraticCurveTo(x+3*r,y+1,x,y-5*r); ctx.fillStyle=IVORY; ctx.fill();
  }
  function candle(e) {
    const {ctx,f}=e, i=e.stage===3?8:e.stage===2?5:2, [x,y]=wick(i), t=f<8?Math.min(f,5):f;
    scope(ctx,()=>{
      if (!quiet(e) && f<5) {
        opacity(ctx,(f+1)/7,()=>ellipse(ctx,x,y-1,lerp(14,4,f/5),lerp(11,3,f/5),GOLD,1));
      }
      if (f>=5) {
        const r=quiet(e)?1:lerp(1.40,1.0,e.ease(time(e,8,24)));
        flame(ctx,x,y,r); emit(e,x,y,8,38,13,GOLD,72,t); hit(e,x,y,8,27,GOLD,34,t);
        opacity(ctx,smooth(e,8,20),()=>{
          plate(ctx,733,422,143,28,GOLD); text(ctx,'+1 CHARGE',804.5,436,13,GOLD,UI);
        });
      }
    });
  }

  function lightning(ctx,x,y,color,small) {
    const p=[[x-39,y],[x-30,y+37],[x-67,y+73],[x-21,y+68],[x-36,y+121],[x+1,y+107],[x-6,y+151]];
    line(ctx,p,small?'rgba(113,180,154,.30)':'rgba(116,241,177,.19)',small?6:16);
    line(ctx,p,color,small?1.2:2.7);
    line(ctx,[p[2],[x-95,y+91],[x-100,y+121]],color,1.25);
    line(ctx,[p[4],[x+9,y+131],[x+22,y+157]],color,1.1);
  }

  function stageBoard(e,stage,start,color) {
    const {ctx,grid:g,f}=e, C=g.cell, rows=5+(stage-1);
    const fitY=Math.min(g.y,Math.max(22,(stage===3?501:480)-rows*C));
    // An already-expanded host grid stays registered. In the 5-row host, the old rows make room.
    const p=quiet(e)?1:e.ease(time(e,start+3,start+34));
    const baseY=g.h>=rows*C?fitY:lerp(g.y,fitY,p), bottom=baseY+rows*C;
    const x=g.x, w=g.w;
    opacity(ctx,quiet(e)?1:smooth(e,start-5,start+8),()=>{
      // Replace the old baked board below its header with the existing bonus plate crop.
      rect(ctx,x-4,Math.min(g.y,baseY)-3,w+8,Math.max(g.y+g.h,bottom)-Math.min(g.y,baseY)+7,'#101d19');
      if (e.art.bonus && typeof e.art.bonus!=='string') {
        const bw=e.art.bonus.width||960, bh=e.art.bonus.height||540;
        ctx.drawImage(e.art.bonus,288*bw/W,53*bh/H,384*bw/W,(rows-1)*64*bh/H,x,baseY,w,(rows-1)*C);
        if (bottom>480) ctx.drawImage(e.art.bonus,0,505*bh/H,bw,35*bh/H,0,505,W,35);
      } else {
        for(let row=0;row<rows-1;row++) for(let col=0;col<6;col++) {
          rect(ctx,x+col*C+1,baseY+row*C+1,C-2,C-2,(col+row)%2?'#172a23':'#1d3329');
        }
      }
      ctx.strokeStyle='rgba(208,173,104,.58)'; ctx.lineWidth=1;
      ctx.strokeRect(x-.5,baseY-.5,w+1,rows*C+1);
    });
    const y=baseY+(rows-1)*C;
    scope(ctx,()=>{
      ctx.beginPath(); ctx.rect(x,y,w,C); ctx.clip();
      for (let col=0;col<6;col++) {
        const a=quiet(e)?1:e.ease(time(e,start+3+col*2,start+29+col*2));
        const yy=y+(1-a)*C;
        rect(ctx,x+col*C+1,yy+1,C-2,C-2,col%2?'#183028':'#20372e');
        ctx.strokeStyle=color; ctx.lineWidth=1; ctx.strokeRect(x+col*C+2,yy+2,C-4,C-4);
        image(e,['R','H','B','S','B','R'][col],x+col*C+7,yy+7,C-14);
      }
    });
    for(let col=0;col<6;col++) emit(e,x+(col+.5)*C,y+C*.74,start+3+col*2,start+51+col*2,7,color,95);
    hit(e,x+w*.5,y,start+3,start+29,color,135);
  }

  function stageUp(e) {
    const {ctx,f}=e, stage=e.stage===3?3:e.stage===2?2:1, still=quiet(e);
    const start=[24,41,54][stage-1], color=[MINT,GOLD,'#f6a580'][stage-1];
    const title=['BACKFIRE','TOADQUAKE','TOADPOCALYPSE'][stage-1];
    const note=['+3 SPINS  ·  ROYAL HOARD POWER UNLOCKED','+3 SPINS  ·  6 × 6  ·  ROYAL HOARD DOUBLED','+3 SPINS  ·  6 × 7  ·  TOAD STORM INTENSIFIES'][stage-1];
    scope(ctx,()=>{
      opacity(ctx,smooth(e,start-15,start+19),()=>{
        if (stage===1) {
          glow(ctx,794,271,285,'rgba(79,229,144,.50)','rgba(31,141,81,.27)');
          for(let i=0;i<3;i++) ellipse(ctx,806,275,50+i*18,9+i*3,'rgba(158,250,187,.63)');
        } else if (stage===3) {
          const sky=ctx.createLinearGradient(0,0,0,378);
          sky.addColorStop(0,'rgba(135,20,34,.71)'); sky.addColorStop(.46,'rgba(108,28,27,.46)');
          sky.addColorStop(1,'rgba(78,30,24,.02)'); rect(ctx,0,0,W,378,sky);
        }
      });
      if (f>=start) {
        if (stage===1) {
          opacity(ctx,still?.54:decay(e,34,67),()=>lightning(ctx,812,96,MINT,still));
          emit(e,806,276,27,92,34,MINT,170); hit(e,806,276,27,52,MINT,117);
        } else {
          const recoil=still?0:4*Math.sin((f-start)*1.33)*decay(e,start+2,start+20);
          scope(ctx,()=>{
            if (Math.abs(recoil)>.05) ctx.translate(recoil,0);
            stageBoard(e,stage,start,color);
          });
          if(stage===3) for(let i=0;i<(still?4:15);i++) {
            const age=f-start-i*3, x=(i%2?20:700)+seed(i,7)*235, size=17+seed(i,2)*26;
            if(age>=0) opacity(ctx,still?.58:.69,()=>image(e,e.art.toad?'toad':'T',x,still?90+seed(i,6)*330:-45+(age*(3+seed(i,4)*2)+i*17)%576,size,size*.69));
          }
        }
      } else if (stage===2 && !still) {
        const x=e.grid.x, y=e.grid.y+e.grid.h-2, a=smooth(e,30,start);
        opacity(ctx,a,()=>line(ctx,[[x,y],[x+85,y-5],[x+139,y+1],[x+200,y-8],[x+260,y+1],[x+e.grid.w,y-2]],GOLD,2));
      }
      for(let i=0;i<stage*3;i++) {
        const [x,y]=wick(i);
        opacity(ctx,smooth(e,i*4,i*4+9),()=>flame(ctx,x,y,.76));
      }
      opacity(ctx,smooth(e,start+24,start+45),()=>{
        plate(ctx,253,8,454,49,color); text(ctx,title,X,25,21,color); text(ctx,note,X,43,11,IVORY,UI);
      });
    });
  }

  const bookXY=[[5,0],[3,2],[0,3],[4,4]], bookExit=[[-1,-.28],[.92,-.22],[-.6,.60],[.62,.53]];
  function book(e,x,y,w,h,angle) {
    if (!e.art.S) return;
    if (angle===0) return image(e,'S',x-w/2,y-h/2,w,h);
    scope(e.ctx,()=>{e.ctx.translate(x,y); e.ctx.rotate(angle); image(e,'S',-w/2,-h/2,w,h);});
  }
  function swamp(e) {
    const {ctx}=e;
    if(e.art.swamp) image(e,'swamp',0,0,W,H);
    else {
      // An asset-light fallback if the host supplies only the original art keys.
      rect(ctx,0,0,W,H,'#061921'); glow(ctx,480,324,410,'rgba(62,127,100,.68)','rgba(24,70,73,.43)');
      const ridge=[[0,305],[83,295],[131,268],[203,294],[270,258],[351,300],[421,276],[499,295],[590,255],[670,300],[768,267],[867,295],[960,269],[960,540],[0,540]];
      shape(ctx,ridge,'#0a2529');
      glow(ctx,480,386,245,'rgba(92,142,118,.39)','rgba(30,88,77,.27)');
      for(let i=0;i<5;i++) ellipse(ctx,X,377+3*i,67+24*i,6+3*i,'rgba(159,216,177,.25)');
      if(e.art.crest) opacity(ctx,.20,()=>image(e,'crest',446,115,68,68));
    }
  }

  function hexHour(e) {
    const {ctx,grid:g,f}=e, still=quiet(e), t=f>=66&&f<=68?66:f;
    const opening=still?smooth(e,71,116):smooth(e,69,127);
    scope(ctx,()=>{
      rect(ctx,0,0,W,H,'rgba(7,14,26,.67)');
      // Camera swoop: the swamp arrives 35% too close and 60 px high, then settles (cubic out 69-127).
      const swoop=still?0:1-e.ease(time(e,69,127));
      if (opening>0) opacity(ctx,opening,()=>{ctx.save(); ctx.translate(X,Y-60*swoop); ctx.scale(1+.35*swoop,1+.35*swoop); ctx.translate(-X,-Y); swamp(e); ctx.restore();});
      if(t<106) opacity(ctx,decay(e,75,106,t),()=>{
        for (let i=0;i<4;i++) {
          const [col,row]=bookXY[i], x0=g.x+(col+.5)*g.cell, y0=g.y+(row+.5)*g.cell;
          const [dx,dy]=bookExit[i], wind=time(e,25,30,t), p=still?smooth(e,30,66,t):time(e,30,66,t)**2;
          const out=still?0:e.ease(time(e,69,106,t)), spread=still?3:11;
          const endX=X+dx*spread, endY=Y+dy*spread;
          const x=lerp(x0+dx*wind*(still?0:12),endX,p)+dx*out*142;
          const y=lerp(y0+dy*wind*(still?0:9),endY,p)-Math.sin(Math.PI*p)*(still?0:35)+dy*out*100;
          const size=lerp(63,104,p), squash=t<66?1:lerp(.70,1,e.ease(time(e,69,82,t)));
          if(!still && p>0 && t<66) {
            opacity(ctx,.43,()=>line(ctx,[[lerp(x0,x,.72),lerp(y0,y,.72)],[x,y]],VIOLET,2));
          }
          glow(ctx,x,y,52,'rgba(158,78,222,.50)','rgba(82,61,162,.24)');
          book(e,x,y,size,squash*size,still?0:(i%2?1:-1)*(.14+p*.35+out*.89));
        }
      });
      if(t>=66 && t<123) {
        const v=time(e,66,123,t);
        opacity(ctx,(1-v)*(still?.24:.87),()=>{
          glow(ctx,X,Y,96+v*106,'rgba(213,177,255,.68)','rgba(107,62,174,.35)');
          ellipse(ctx,X,Y,still?85:48+v*242,still?61:41+v*155,VIOLET,2);
        });
        emit(e,X,Y,69,127,40,VIOLET,270,t); hit(e,X,Y,69,93,VIOLET,136,t);
      }
      // One white flash on the collision (frames 69-77, single peak: within the 3 per second limit).
      if(!still && f>=69 && f<78) opacity(ctx,.8*(1-(f-69)/9),()=>rect(ctx,0,0,W,H,'#fffaf0'));
      if(t>=104) opacity(ctx,smooth(e,104,128,t),()=>{
        for(let i=0;i<(still?6:18);i++) {
          const x=63+seed(i,5)*842+(still?0:9*Math.sin(t*.022+i)), y=178+seed(i,3)*211;
          glow(ctx,x,y,8+seed(i)*6,'rgba(172,239,160,.78)','rgba(109,195,125,.18)');
        }
        plate(ctx,274,340,412,100,GOLD); text(ctx,'BEYOND THE CITADEL',X,359,12,GOLD,UI);
        text(ctx,'Midnight Swamp',X,387,36); text(ctx,'HEX HOUR',X,418,15,MINT,UI);
      });
    });
  }

  function trumpet(ctx,x,y,scale,mirror) {
    const g=ctx.createLinearGradient(x,y-16*scale,x,y+21*scale);
    g.addColorStop(0,'#a05e28'); g.addColorStop(.31,'#ffe6a3'); g.addColorStop(.54,'#9e5d29');
    g.addColorStop(.76,'#f1bf67'); g.addColorStop(1,'#805025');
    const p=(u,v)=>[x+mirror*u*scale,y+v*scale];
    ctx.beginPath(); ctx.moveTo(...p(-44,-6)); ctx.lineTo(...p(16,-6));
    ctx.quadraticCurveTo(...p(35,-7),...p(52,-22)); ctx.lineTo(...p(52,21));
    ctx.quadraticCurveTo(...p(35,8),...p(16,8)); ctx.lineTo(...p(-44,8)); ctx.closePath();
    ctx.fillStyle=g; ctx.fill(); ctx.strokeStyle='#c49c5d'; ctx.lineWidth=1.2; ctx.stroke();
    const [bx,by]=p(52,0); ellipse(ctx,bx,by,4*scale,21*scale,IVORY,1.6);
    line(ctx,[p(-32,8),p(-32,19),p(-27,25),p(-1,25),p(4,19),p(4,8)],GOLD,3*scale);
    for(const u of [-23,-12,-1]) line(ctx,[p(u,2),p(u,18)],GOLD,2*scale);
  }
  function tierUpgrade(e) {
    const {ctx,f}=e, still=quiet(e), tier=f>=174?3:f>=116?2:f>=58?1:0;
    const age=time(e,cuts[tier],cuts[tier+1]), arrive=still?1:e.ease(time(e,cuts[tier],cuts[tier]+12));
    const toad=e.art.toad?'toad':'T';
    const counts=[0,.046,.19,.48,1];
    const progress=lerp(counts[tier],counts[tier+1],age**1.27);
    const tone=['#d4bc92',GOLD,'#ffe0a0','#ffeab6'][tier];
    scope(ctx,()=>{
      rect(ctx,0,0,W,H,'rgba(5,17,15,.77)');
      opacity(ctx,still?.20:.21+tier*.12,()=>goldRays(ctx,X,Y,625,still?.18:.18+f*.0015,10+tier*4));
      glow(ctx,X,Y,373,'rgba(187,132,58,.35)','rgba(122,78,26,.20)');
      for(let j=0;j<=tier;j++) {
        const colors=[tone,'#79dba7','#d2a1e7'];
        for(let i=0;i<(still?4:12+j*3);i++) {
          const s=i+j*31, left=i%2===0, x0=left?24:727, wide=seed(s,4)*203;
          const t=still?seed(s,7):((f-cuts[j]+i*7)%(83+13*j))/(83+13*j);
          const x=x0+wide+(still?0:Math.sin(t*4+i)*14), y=30+t*464;
          const r=4+seed(s,3)*7;
          if(i%4===1) {
            const w=(still?.78:.4+.6*Math.abs(Math.cos(t*11+i)))*r;
            ctx.beginPath(); ctx.ellipse(x,y,w,r,0,0,TAU); ctx.fillStyle='#80502c'; ctx.fill();
            ctx.beginPath(); ctx.ellipse(x-1,y-1,w*.84,r*.94,0,0,TAU); ctx.fillStyle=GOLD; ctx.fill();
            ellipse(ctx,x-1,y-1,w*.60,r*.64,'#ad702f');
          } else if(i%5===0 && j>0) {
            image(e,toad,x-r*1.9,y-r,r*3.8,r*2.7);
          } else {
            const d=still?2:2+3*Math.sin(t*12+i);
            shape(ctx,[[x-d,y-r],[x+3,y-r+2],[x+d,y+r],[x-3,y+r-2]],colors[s%3]);
          }
        }
      }
      if(tier>=1) {
        const p=still?0:Math.sin(Math.PI*arrive)*14;
        trumpet(ctx,179-p,244,1+tier*.15,1); trumpet(ctx,781+p,244,1+tier*.15,-1);
        if(tier>=2) for(let i=0;i<3;i++) {
          const y=225+i*17, x=272+i*7;
          opacity(ctx,.45+arrive*.25,()=>{
            line(ctx,[[x-15,y+(i-1)*3],[x,y]],tone,1.8); line(ctx,[[W-x+15,y+(i-1)*3],[W-x,y]],tone,1.8);
          });
        }
      }
      emit(e,245,239,cuts[tier],cuts[tier]+36,10+tier*5,tone,160);
      emit(e,715,239,cuts[tier],cuts[tier]+36,10+tier*5,tone,160);
      if(tier>0) { hit(e,235,240,cuts[tier],cuts[tier]+24,tone,100); hit(e,725,240,cuts[tier],cuts[tier]+24,tone,100); }
      // The count uses the host's win and bet when supplied; fallback is only for isolated previews.
      const y=176+(1-arrive)*13;
      // Tier upgrade: the banner jolts (7 px, 16-frame decay) and punch-scales 14% as the new tier lands.
      const since=f-cuts[tier], jolt=still||tier===0?0:7*Math.sin(since*2.6)*Math.max(0,1-since/16);
      const punch=still?1:1+.14*Math.sin(Math.PI*arrive);
      ctx.save(); ctx.translate(X+jolt,y+81+jolt*.4); ctx.scale(punch,punch); ctx.translate(-X,-(y+81));
      plate(ctx,241,y,478,162,tone);
      image(e,'crest',453,y-54,54);
      text(ctx,'THE ROYAL WIN PROCLAMATION',X,y+24,11,tone,UI);
      text(ctx,TIERS[tier],X,y+61,25+tier*4,tone,FONT,424);
      text(ctx,amount(ratio(e,5000)*progress),X,y+118,39+tier*3,IVORY);
      for(let i=0;i<4;i++) star(ctx,453+i*18,y+148,4.5,i<=tier?tone:'#45554b');
      ctx.restore();
    });
  }

  window.CitadelScenes = Object.assign(window.CitadelScenes || {}, {premiumWin,win,candle,stageUp,hexHour,tierUpgrade});
})();
