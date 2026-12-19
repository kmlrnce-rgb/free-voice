# free-voice

A Claude Code skill that makes voiceovers and narration (WAV) for free with Google Gemini TTS.
`voice.py` uses only the Python standard library.

- Rotates across 4 Gemini TTS models to stretch the free tier (up to 40 requests a day) and tracks daily usage
- 30 studio voices, 200+ catalog voices, and your own voices designed from a text description
- Inline audio tags such as `<sigh>`, `<laugh>`, `<whispers>` and `<short pause>`
- A "pick a voice" page to compare samples side by side

**[▶ Listen to voice samples](https://kmlrnce-rgb.github.io/free-voice/samples.html)**

## Used by

**manhwa-recap**: manhwa recap Shorts for Panel One Studios (private for now).

## Install

```powershell
cd "$env:USERPROFILE\.claude\skills"
git clone https://github.com/kmlrnce-rgb/free-voice.git
```

Create `free-voice\key.txt` containing your Gemini API key from Google AI Studio. It is listed in `.gitignore`,
so it is never committed. Keep it that way.

## Your settings

Out of the box the default voice is the studio voice **Kore**. Your own settings stay on your PC and are not
committed:

- `config.json`: your default voice and style. Set it with `python voice.py default Puck --style "excited"`.
  `config.example.json` shows the format.
- `voices.json`: the own voices you design with `python voice.py design ...`.

The clips in `picker/` are samples from the author's voice picker, so you can hear what the voices sound like.

## Use

```powershell
python voice.py say "Hello there" -o out.wav
python voice.py say -f script.txt -o out.wav -s "excited" -v Puck
python voice.py usage
```

In Claude Code, just ask for a voiceover or say "pick a voice". See `SKILL.md` for every command.

Note: Google's free tier may use submitted text to improve its products, so don't send private content.

## License

[MIT](LICENSE)
