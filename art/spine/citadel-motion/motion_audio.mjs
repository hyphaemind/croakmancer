// Original, sample-clocked procedural score. No recordings, dependencies, or Math.random().
// Preview: import {playMotionAudio} from './motion_audio.mjs'; inside a user gesture,
// await ctx.resume(); const source = playMotionAudio(ctx, sceneId); source.stop() to cancel.
export const FPS = 60;
export const SCENE_FRAMES = Object.freeze({reelSpin:96,premiumWin:204,scatter:138,hexWheel:144,fireball:78,stageUp:156,tierUpgrade:240});
const TWO_PI = Math.PI * 2;
const sine = x => Math.sin(TWO_PI*x);
const note = n => 440 * 2 ** ((n-69)/12);
const clamp = (x,min,max) => Math.min(max,Math.max(min,x));

// Cues are anchored to 60fps motion frames. The same score feeds preview and export.
export function synthesizeMotionAudio(id,{sampleRate=48000}={}) {
  if (!Object.hasOwn(SCENE_FRAMES,id)) throw new Error(`Unknown audio scene: ${id}`);
  if (!Number.isInteger(sampleRate) || sampleRate < 8000) throw new Error('Sample rate must be an integer >= 8000');
  const length = Math.round(SCENE_FRAMES[id]*sampleRate/FPS);
  const channels = [new Float32Array(length),new Float32Array(length)];
  let seed = 2166136261;
  for(const char of id) seed = Math.imul(seed ^ char.charCodeAt(0),16777619) >>> 0;
  const rand = () => { seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5; return (seed >>> 0)/2147483648-1; };
  const add = (frame,duration,amplitude,pan,voice) => {
    const start = Math.round(frame*sampleRate/FPS), count = Math.round(duration*sampleRate);
    const left = Math.cos((pan+1)*Math.PI/4)*amplitude, right = Math.sin((pan+1)*Math.PI/4)*amplitude;
    for(let i=0;i<count&&start+i<length;i++) {
      const v = voice(i/sampleRate,i/count);
      channels[0][start+i] += v*left; channels[1][start+i] += v*right;
    }
  };
  const tick = (f,hz,amp=.15,pan=0) => add(f,.105,amp,pan,(t,u) =>
    Math.min(t/.002,1)*(1-u)*(.60*sine(t*hz)*Math.exp(-t*47)+.27*sine(t*hz*2.71)*Math.exp(-t*85)+.23*rand()*Math.exp(-t*139)));
  const chime = (f,midi,amp=.18,pan=0,d=.47) => {
    const hz=note(midi);
    add(f,d,amp,pan,(t,u) => Math.min(t/.006,1)*(1-u)**2*(.73*sine(t*hz)+.22*sine(t*hz*2.01)*Math.exp(-t*9)+.09*sine(t*hz*3.76)*Math.exp(-t*20)));
  };
  const thump = (f,amp=.35,hz=62) => add(f,.29,amp,0,(t,u) =>
    Math.min(t/.005,1)*Math.exp(-t*20)*(1-u)*(.82*sine(hz*t+1.02*(1-Math.exp(-t*27)))+.18*sine(t*hz*1.72)));
  const heart = (f,amp=.24) => { thump(f,amp,58); thump(f+7,amp*.66,49); };
  const wind = (f,d,amp,pan=0,fall=false) => {
    // Three cascaded one-pole stages (6th order per layer) genuinely roll off
    // highs, so the result reads as shaped rising air, not flat-band hiss.
    let b1=0,b2=0,b3=0,m1=0,m2=0,m3=0;
    add(f,d,amp,pan,(t,u) => {
      const n=rand(), rate=fall?1-u:u, kb=.05+.05*rate**2, km=.16+.10*rate**2;
      b1+=(n-b1)*kb; b2+=(b1-b2)*kb; b3+=(b2-b3)*kb;
      m1+=(n-m1)*km; m2+=(m1-m2)*km; m3+=(m2-m3)*km;
      return Math.sin(Math.PI*u)**1.6*(.70*b3+.30*(m3-b3))*2.6*(.87+.13*sine(t*27));
    });
  };
  const horn = (f,midi,d,amp,pan) => {
    const hz=note(midi);
    add(f,d,amp,pan,(t,u) => {
      const phase=hz*t + .15*sine(t*5.2)*(1-Math.exp(-t*8)) - .17*(1-Math.exp(-t*22));
      const bright=Math.min(1,t/.13);
      const env=(1-Math.exp(-t*32))*(1-u)**.65;
      return env*(.60*sine(phase)+.28*sine(2*phase)+.24*bright*sine(3*phase)+.12*bright*sine(4*phase)+.07*bright*sine(5*phase));
    });
  };
  const counter = (first,last,n) => {
    for(let j=0;j<n;j++) {
      const p=j/(n-1);
      // Each successive hit climbs, and the inter-hit gap closes as the count builds.
      const f=first+(last-first)*(1-(1-p)**1.34);
      tick(f,380*2**(2.16*p),.10+.062*p,(j%2?1:-1)*.19);
    }
  };
  switch(id) {
    case 'reelSpin':
      tick(1,595,.17); wind(4,.95,.49); wind(26,.62,.34,.38);
      [42,48,54,60,66,72].forEach((f,i)=>{tick(f,225+i*25,.21,(i-2.5)/4);thump(f,.105,86+i*4);});
      chime(75,67,.15,.2,.24); break;
    case 'premiumWin':
      heart(13,.28); heart(40,.26); wind(31,.85,.44);
      counter(54,144,27); chime(58,69,.16,-.24); chime(66,76,.13,.31);
      thump(148,.40); horn(148,55,.83,.20,-.32); horn(155,62,.73,.19,.3); horn(165,67,.57,.16,.08);
      chime(178,81,.16,.34,.4); break;
    case 'scatter':
      wind(3,.66,.35,-.55); wind(24,.61,.40,.23); wind(46,.53,.47,.58);
      [28,47,72].forEach((f,i)=>{thump(f,.23+.04*i,75);tick(f+1,560+140*i,.18,(i-1)*.42);chime(f+2,62+5*i,.17,(i-1)*.40);});
      wind(69,.62,.32,0,true); [76,82,90,101].forEach((f,i)=>chime(f,[69,72,76,81][i],.16,(i-1.5)/4)); break;
    case 'hexWheel':
      wind(5,1.35,.39); heart(74,.24); heart(97,.30);
      [10,20,28,34,39,44,49,54,59,64,69,75,82,90,100,111].forEach((f,i)=>tick(f,i%4===0?408:610+i*17,.16+(i%4===0?.04:0),Math.sin(i)*.62));
      thump(113,.32,71); chime(115,72,.21,-.25); chime(121,79,.16,.33,.33); break;
    case 'fireball':
      wind(2,.36,.57,-.5); wind(13,.59,.85,.43,true); thump(34,.54,55); thump(38,.21,81);
      tick(34,451,.30); wind(33,.49,.47,0,true); chime(42,63,.13,.15,.31); break;
    case 'stageUp':
      heart(5,.31); heart(31,.27); wind(32,.85,.42);
      thump(65,.43); horn(65,50,.96,.27,-.35); horn(77,57,.82,.24,.36); horn(87,62,.91,.21,0);
      [102,112,127].forEach((f,i)=>chime(f,[74,78,81][i],.13,(i-1)*.38,.43)); break;
    case 'tierUpgrade':
      heart(10,.27); heart(42,.31); heart(69,.37); wind(32,1.22,.49); counter(49,131,23);
      thump(133,.46); horn(133,48,1.43,.25,-.46); horn(146,55,1.19,.25,.42); horn(156,60,1.22,.22,0); horn(172,64,1.02,.19,-.26);
      [157,172,187,199,212].forEach((f,i)=>chime(f,[72,76,79,84,88][i],.13,(i%2?1:-1)*.34,.46)); break;
  }
  for(const track of channels) for(let i=0;i<length;i++) {
    const ramp=clamp(Math.min(i/(sampleRate*.004),(length-1-i)/(sampleRate*.038)),0,1);
    track[i]=Math.tanh(track[i]*1.22)*ramp;
  }
  return {sampleRate,channels};
}

export function playMotionAudio(context,id,{when=context.currentTime, destination=context.destination}={}) {
  const {sampleRate,channels}=synthesizeMotionAudio(id,{sampleRate:context.sampleRate});
  const buffer=context.createBuffer(2,channels[0].length,sampleRate);
  channels.forEach((track,i)=>buffer.copyToChannel(track,i));
  const source=context.createBufferSource(); source.buffer=buffer; source.connect(destination); source.start(when); return source;
}

// Intentionally Uint8Array/DataView, not Node Buffer: usable by both browser and CLI.
export function motionWav(id,options) {
  const {sampleRate,channels}=synthesizeMotionAudio(id,options), size=channels[0].length*4;
  const data=new Uint8Array(44+size), v=new DataView(data.buffer);
  const tag=(offset,s)=>{for(let i=0;i<s.length;i++) data[offset+i]=s.charCodeAt(i);};
  tag(0,'RIFF'); v.setUint32(4,36+size,true); tag(8,'WAVE'); tag(12,'fmt ');
  v.setUint32(16,16,true); v.setUint16(20,1,true); v.setUint16(22,2,true);
  v.setUint32(24,sampleRate,true); v.setUint32(28,sampleRate*4,true); v.setUint16(32,4,true); v.setUint16(34,16,true);
  tag(36,'data'); v.setUint32(40,size,true);
  for(let i=0;i<channels[0].length;i++) for(let c=0;c<2;c++) v.setInt16(44+(i*2+c)*2,Math.round(channels[c][i]*32767),true);
  return data;
}
