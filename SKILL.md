---
name: free-voice
description: Makes voiceovers, narration and spoken audio (WAV) for free with Google Gemini TTS via voice.py in this folder. Use whenever the user asks for a voice, voiceover, narration, text-to-speech, to "read this out", or says "pick a voice". Handles the free-tier daily limits across 4 models, own designed voices and 200+ catalog voices.
---

# free-voice

Everything lives in this folder (`~/.claude/skills/free-voice/`). `voice.py` uses only the Python standard library.
The API key is in `key.txt`. Never print, show, log or copy it anywhere.

## Make audio
```
python voice.py say "TEXT" -o out.wav            # default voice from config.json
python voice.py say -f script.txt -o out.wav -s "excited" -v Puck
```
- Send the WHOLE script as ONE call (never one per sentence). voice.py splits only past ~1,500 words (~10 min) and joins the parts.
- `-v` takes a studio name (Kore, Puck...), an own voice name from voices.json, or a voice id. `-s` = style in a few words ("tired", "whispery and tense").
- Audio tags go inline in ANGLE brackets: `<sigh> <laugh> <chuckle> <breath> <whispers> <short pause> <long pause>`.
- Write numbers as words ("twenty-five", not "25").
- After each run, tell the user in one line which model was used (voice.py prints it).
- Output: WAV, 24 kHz mono. Open it with `Start-Process out.wav` when the user should hear it.

## Free-tier limits
10 requests/day and 3/min per MODEL, per Google project (not per key). voice.py rotates in this order:
gemini-3.8-flash-tts, gemini-3.8-flash-lite-tts, gemini-3.1-flash-tts-preview, gemini-2.5-flash-preview-tts (so up to 40 a day).
It counts in usage.json (resets at midnight Pacific). On HTTP 429 it waits if the delay is under a minute, and otherwise moves to the next model.
`python voice.py usage` shows today's counts. `-m MODEL` forces one model. Use `-m gemini-2.5-flash-preview-tts` for throwaway samples.

## Voices
- Default: config.json (`python voice.py default NAME [--style "..."]`). The current pick is **Energetic Young Gamer** (an own voice).
- 30 studio voices, e.g. Kore firm, Puck upbeat, Charon informative, Leda youthful, Sulafat warm, Algenib gravelly, Achird friendly, Gacrux mature, Fenrir excitable, Zephyr bright, Enceladus breathy, Achernar soft.
- Catalog of 200+: `python voice.py voices [--search warm] [--gender female] [--type prebuilt]` (use the id).
- Own voice from a description (free, not counted in the daily limit):
  `python voice.py design --name NAME --gender male --lang en-US --desc "1-2 sentences: age, timbre, accent, delivery" --preview p.wav` (the preview is trimmed to 12 s). Saved in voices.json.
- `python voice.py mine` lists own voices. `python voice.py delete NAME` deletes one.

## "pick a voice"
1. Ask in one line what they want.
2. Design 3 own voices from 3 different fitting descriptions (previews into `picker/`).
3. Make 2 fitting studio samples with `-m gemini-2.5-flash-preview-tts` (short text).
4. Write `picker/list.json` (`[{name, kind, desc, wav}]`, wav as a file name next to the list), run `python voice.py page picker/list.json`, open voices.html and wait.
5. `python voice.py default "PICK"`, and delete the own voices that were not picked.

## API notes (if something breaks, read https://ai.google.dev/gemini-api/docs/speech-generation)
- TTS: POST https://generativelanguage.googleapis.com/v1beta/interactions. The audio is in `steps[].content[]` with `type:"audio"`, and its base64 `data` is a WAV.
- Voices: GET/POST https://generativelanguage.googleapis.com/v1beta/voices, DELETE .../v1beta/voices/ID.
- Google's free tier may use the submitted text to improve its products, so don't send private content.
