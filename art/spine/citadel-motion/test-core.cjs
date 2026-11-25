const assert=require('node:assert/strict'),m=require('./motion-core.js');
let checks=0;
for(const [id,N] of Object.entries(m.N)){
 const n=m.timeline(id),t=m.timeline(id,{turbo:true}),r=m.timeline(id,{reduce:true}),rt=m.timeline(id,{reduce:true,turbo:true});assert.equal(t.duration,n.duration/2);assert.equal(rt.duration,r.duration/2);assert(r.duration<n.duration);assert.equal(n.frame(0),0);assert.equal(n.frame(n.duration+10),N-1);assert.equal(n.skippable,N>120);checks+=6;
}
for(const id of ['premiumWin','win','tierUpgrade'])for(const pair of [[0,1],[1,1],[-1,1],[2,0],[NaN,1],[2,NaN]]){assert.equal(m.timeline(id,{win:pair[0],bet:pair[1]}).allowed,false);checks++}
let touched=0;const ctx=new Proxy({globalAlpha:1},{get(a,k){return k in a?a[k]:()=>{touched++}}});const fx=m.effects(ctx);for(const low of [false,true]){fx.reset(low);for(let i=0;i<400;i++)fx.particle(0,0,.5,64,'gold',100);assert.equal(fx.used(),low?12:64);checks++}fx.reset(true);let before=touched;fx.hit(0,0,.02,'white',999);assert.equal(touched,before);console.log(`${checks+1} core assertions passed; Turbo, reduced motion, bank gate, skip threshold, and shared particle ceiling.`);
