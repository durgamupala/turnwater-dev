"""The speech recogniser for voices.py and trim.py. It normally pads every clip to 30 seconds; our lines are 2 to 8, so a window that just fits is
   five times faster and hears the same words. When a line comes out doubtful the caller listens again with the full window (full=True)."""
import os
import faster_whisper.transcribe as T
from faster_whisper import WhisperModel
_pad, _len = T.pad_or_trim, [3000]
T.pad_or_trim = lambda a, length=3000, **k: _pad(a, _len[0], **k)
w = WhisperModel(os.environ.get('EAR', 'small'), device=os.environ.get('EAR_DEV', 'cpu'), compute_type='float16' if os.environ.get('EAR_DEV') == 'cuda' else 'int8', cpu_threads=int(os.environ.get('N', 2)))
def hear(x, lang, full=False, **k):
    _len[0] = 3000 if full else min(3000, max(1000, int(len(x) / 160) + 150))
    return list(w.transcribe(x, language=lang, beam_size=3, temperature=0., max_new_tokens=min(440, int(40 + len(x) / 16000 * 45)), condition_on_previous_text=False, **k)[0])
