# free-voice

A Claude Code skill that makes voiceovers and narration (WAV) for free with Google Gemini TTS.
`voice.py` uses only the Python standard library.

- Rotates across 4 Gemini TTS models to stretch the free tier (up to 40 requests a day) and tracks daily usage
- 30 studio voices, 200+ catalog voices, and your own voices designed from a text description
- Inline audio tags such as `<sigh>`, `<laugh>`, `<whispers>` and `<short pause>`
- A "pick a voice" page to compare samples side by side

## Used by

| Skill | Repo |
|---|---|
| **manhwa-recap**: manhwa recap Shorts for Panel One Studios | [kmlrnce-rgb/manhwa-recap](https://github.com/kmlrnce-rgb/manhwa-recap) |
| **mc-explainer**: Minecraft explainer Shorts | not on GitHub yet |

## Install

```powershell
cd "$env:USERPROFILE\.claude\skills"
git clone https://github.com/kmlrnce-rgb/free-voice.git
```

Create `free-voice\key.txt` containing your Gemini API key from Google AI Studio. It is listed in `.gitignore`,
so it is never committed. Keep it that way.

## Use

```powershell
python voice.py say "Hello there" -o out.wav
python voice.py say -f script.txt -o out.wav -s "excited" -v Puck
python voice.py usage
```

In Claude Code, just ask for a voiceover or say "pick a voice". See `SKILL.md` for every command.

Note: Google's free tier may use submitted text to improve its products, so don't send private content.
