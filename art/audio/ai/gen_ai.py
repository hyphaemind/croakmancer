"""Generate the missing ElevenLabs takes listed in specs.py (never re-buys an existing take).

  python gen_ai.py            # generate every missing take
  python gen_ai.py --list     # show what would be generated
Takes land in raw/<file>.mp3; each request is logged in jobs.json (prompt, settings, sha256).
Key: ELEVENLABS_API_KEY from the environment (Hermes .env); never written anywhere.
"""
import hashlib, json, subprocess, sys, time
from pathlib import Path
from specs import jobs

HERE = Path(__file__).resolve().parent
SCRIPT = Path('C:/Users/Garza/AppData/Local/hermes/skills/threejs-audio-generator/scripts/threejs_audio_asset.py')
LOG = HERE / 'jobs.json'


def main():
    log = json.loads(LOG.read_text()) if LOG.exists() else []
    todo = [(f, p, s) for f, p, s in jobs() if not (HERE / 'raw' / f'{f}.mp3').exists()]
    print(len(todo), 'takes to generate')
    if '--list' in sys.argv:
        for f, p, s in todo:
            print(f, s['dur'], s['infl'], p[:70])
        return
    for f, p, s in todo:
        out = HERE / 'raw' / f'{f}.mp3'
        cmd = [sys.executable, str(SCRIPT), 'sfx', '--prompt', p, '--duration', str(s['dur']),
               '--prompt-influence', str(s['infl']), '--out', str(out)]
        if s.get('loop'):
            cmd.append('--loop')
        for attempt in range(3):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode == 0 and out.exists():
                break
            print(f, 'attempt', attempt + 1, 'failed:', (r.stderr or r.stdout)[-300:])
            if '429' in (r.stderr + r.stdout):
                time.sleep(20)
            else:
                break
        ok = out.exists()
        log.append(dict(file=f, prompt=p, durationS=s['dur'], promptInfluence=s['infl'], loop=bool(s.get('loop')),
                        outputFormat='mp3_44100_128', ok=ok, at=time.strftime('%Y-%m-%dT%H:%M:%S'),
                        sha256=hashlib.sha256(out.read_bytes()).hexdigest() if ok else None))
        LOG.write_text(json.dumps(log, indent=1))
        print(f, 'ok' if ok else 'FAILED', flush=True)
        if not ok and r.returncode != 0 and ('401' in r.stderr or '402' in r.stderr or 'quota' in r.stderr.lower()):
            print('stopping: plan or credit blocker'); return


if __name__ == '__main__':
    main()
