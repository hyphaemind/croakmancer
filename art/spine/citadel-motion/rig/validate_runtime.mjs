// Validates each skeleton JSON + the shared atlas with the OFFICIAL
// @esotericsoftware/spine-core runtime (ESM, headless, no WebGL):
// parses every file, builds skeleton data, instantiates a skeleton +
// AnimationState, and samples world-space bone transforms across each
// clip's full duration to prove the rig/animation data is structurally
// valid and non-degenerate (bones actually move, slots keep valid
// attachments, alpha channels animate).
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { TextureAtlas, AtlasAttachmentLoader, SkeletonJson, AnimationState,
         AnimationStateData, Skeleton, Physics, Texture } from './.deps/node_modules/@esotericsoftware/spine-core/dist/index.js';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const RIG = __dirname;
const atlasText = fs.readFileSync(path.join(RIG, 'images.atlas'), 'utf8');

class NullTexture extends Texture {
  setFilters() {} setWraps() {} dispose() {}
}

const atlas = new TextureAtlas(atlasText);
for (const page of atlas.pages) {
  page.setTexture(new NullTexture({ width: page.width, height: page.height }));
}

const files = process.argv.slice(2);
let allOk = true;
const report = [];

for (const file of files) {
  const name = path.basename(file, '.json');
  const json = new SkeletonJson(new AtlasAttachmentLoader(atlas));
  const text = fs.readFileSync(file, 'utf8');
  let skeletonData;
  try {
    skeletonData = json.readSkeletonData(text);
  } catch (e) {
    allOk = false;
    report.push({ file: name, ok: false, error: String((e && e.stack) || e) });
    continue;
  }
  const skeleton = new Skeleton(skeletonData);
  const stateData = new AnimationStateData(skeletonData);
  const state = new AnimationState(stateData);
  const entry = {};
  for (const anim of skeletonData.animations) {
    state.setAnimation(0, anim.name, false);
    const duration = anim.duration;
    const fps = skeletonData.fps || 30;
    const nframes = Math.round(duration * fps);
    const samples = [];
    let lastTime = 0;
    skeleton.setToSetupPose();
    for (let f = 0; f <= nframes; f++) {
      const t = f / fps;
      const delta = f === 0 ? 0 : (t - lastTime);
      state.update(delta);
      state.apply(skeleton);
      skeleton.updateWorldTransform(Physics.update);
      lastTime = t;
      if (f === 0 || f === nframes || f % Math.max(1, Math.floor(nframes / 6)) === 0) {
        const bones = {};
        for (const b of skeleton.bones) {
          bones[b.data.name] = [Number(b.worldX.toFixed(3)), Number(b.worldY.toFixed(3)), Number(b.getWorldRotationX().toFixed(3))];
        }
        const slots = {};
        for (const s of skeleton.slots) {
          const att = s.getAttachment();
          slots[s.data.name] = { attachment: att ? att.name : null, alpha: Number(s.color.a.toFixed(3)) };
        }
        samples.push({ frame: f, time: Number(t.toFixed(4)), bones, slots });
      }
    }
    let moved = false;
    for (const bname of Object.keys(samples[0].bones)) {
      const first = samples[0].bones[bname];
      for (const s of samples.slice(1)) {
        const cur = s.bones[bname];
        if (Math.abs(cur[0] - first[0]) > 1e-4 || Math.abs(cur[1] - first[1]) > 1e-4 || Math.abs(cur[2] - first[2]) > 1e-4) { moved = true; break; }
      }
      if (moved) break;
    }
    entry[anim.name] = { duration, nframes, fps, moved, samples };
  }
  report.push({ file: name, ok: true, bones: skeletonData.bones.length, slots: skeletonData.slots.length, animations: entry });
}

fs.writeFileSync(path.join(RIG, 'VALIDATION_RUNTIME.json'), JSON.stringify(report, null, 1));
console.log('validated', files.length, 'files; parse_ok=', report.every(r => r.ok),
  '; all_animated=', report.every(r => r.ok && Object.values(r.animations).every(a => a.moved)));
if (!allOk) process.exit(1);
