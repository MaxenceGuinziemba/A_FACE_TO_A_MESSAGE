"""Generate Rhubarb lip sync timelines for all demo MP3s.

Converts MP3 → WAV (temp), runs Rhubarb, collects JSON timelines
into a single lipsync_data.json keyed by filename stem.
"""

import json
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf

RHUBARB = Path(__file__).resolve().parent.parent / 'tools' / 'rhubarb'
DEMO_DIR = Path('data/audio/demo')
OUT_PATH = DEMO_DIR / 'lipsync_data.json'

MESSAGES_PATH = DEMO_DIR / 'messages.json'
messages_text = {}
if MESSAGES_PATH.exists():
    with open(MESSAGES_PATH) as f:
        for m in json.load(f):
            messages_text[m['id']] = m['text']


def mp3_to_wav(mp3_path, wav_path):
    data, sr = sf.read(str(mp3_path))
    sf.write(str(wav_path), data, sr, subtype='PCM_16')


def run_rhubarb(wav_path, dialog_text=None):
    cmd = [str(RHUBARB), str(wav_path), '-f', 'json', '-r', 'phonetic', '--machineReadable']
    if dialog_text:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as tf:
            tf.write(dialog_text)
            tf.flush()
            cmd.extend(['-d', tf.name])
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        print(f'  Rhubarb error: {result.stderr.strip()}')
        return None
    return json.loads(result.stdout)


def main():
    mp3s = sorted(DEMO_DIR.glob('*.mp3'))
    print(f'Found {len(mp3s)} MP3 files')

    lipsync = {}

    for mp3 in mp3s:
        stem = mp3.stem
        print(f'  Processing {stem}...', end=' ')

        msg_id = '_'.join(stem.split('_')[1:]) if '_' in stem else stem
        dialog = messages_text.get(msg_id)

        with tempfile.NamedTemporaryFile(suffix='.wav', delete=True) as tmp:
            wav_path = tmp.name
            mp3_to_wav(mp3, wav_path)
            result = run_rhubarb(wav_path, dialog)

        if result and 'mouthCues' in result:
            cues = result['mouthCues']
            lipsync[stem] = cues
            print(f'{len(cues)} cues')
        else:
            print('FAILED')

    with open(OUT_PATH, 'w') as f:
        json.dump(lipsync, f, indent=2)

    print(f'\nSaved {len(lipsync)} timelines to {OUT_PATH}')


if __name__ == '__main__':
    main()
