# free-voice

A Claude Code skill that makes voiceovers and narration (WAV) for free with Google Gemini TTS.
`voice.py` uses only the Python standard library.

- Rotates across 4 Gemini TTS models to stretch the free tier (up to 40 requests a day) and tracks daily usage
- 30 studio voices, 200+ catalog voices, and your own voices designed from a text description
- Inline audio tags such as `<sigh>`, `<laugh>`, `<whispers>` and `<short pause>`
- A "pick a voice" page to compare samples side by side

## Voice samples

Press play (turn your sound on). Prefer a plain audio page? [Listen here](https://kmlrnce-rgb.github.io/free-voice/samples.html).

### Designed voices (made from a one-line description)

**Energetic Young Gamer**: around 20, bright and slightly raspy, fast and hyped like a gaming YouTuber.

https://github.com/user-attachments/assets/e85293b1-e353-4f94-85e4-db3c4aa810dc

**Deep Calm Narrator**: late 40s, deep smooth bass, slow and calm like a nature documentary.

https://github.com/user-attachments/assets/5751a369-b081-440e-8644-c9a09bcad5c2

**Hype Storyteller**: 30s, low rich voice; calm suspense, then punchy on the big reveal.

https://github.com/user-attachments/assets/49b21e0f-26e5-4785-a578-8bbf7723ddff

### Studio voices (built into Gemini, shaped with a style)

**Charon** with the style "calm documentary": informative, steady narrator.

https://github.com/user-attachments/assets/e74317af-d138-4239-9978-bd7f669fade2

**Puck** with the style "excited young gamer": upbeat and lively.

https://github.com/user-attachments/assets/6fd2dd42-0e1e-4154-b890-e29ab5735d3a

## How to use

### 1. Get a free Gemini API key

Go to [Google AI Studio](https://aistudio.google.com/apikey), sign in and click **Create API key**. It's free;
no card needed.

### 2. Install

You need Python 3 (nothing else to install).

```powershell
cd "$env:USERPROFILE\.claude\skills"
git clone https://github.com/kmlrnce-rgb/free-voice.git
cd free-voice
Set-Content key.txt "PASTE-YOUR-KEY-HERE"
```

`key.txt` is in `.gitignore`, so it is never committed. Keep it that way.

### 3. Make your first voiceover

```powershell
python voice.py say "Welcome back! Today we're trying something crazy." -o hello.wav
```

It saves a WAV (24 kHz mono) and prints which model it used. For a long script, put it in a text file and send
the **whole thing in one call**: `python voice.py say -f script.txt -o voice.wav`.

### 4. Pick a voice and a style

```powershell
python voice.py say "This is the moment everything changed." -v Charon -s "calm documentary" -o take.wav
python voice.py default Puck --style "excited"     # make it your default
python voice.py voices --search warm                # browse 200+ catalog voices
```

`-v` takes a studio voice (Kore, Puck, Charon, Leda, Fenrir, Zephyr...), one of your own voices, or a catalog id.
`-s` is the delivery in a few words: "tired", "whispery and tense", "hyped gamer".

### 5. Add emotion with tags

Put tags in angle brackets right in the text:

```text
I opened the chest <short pause> and it was empty. <sigh> Of course it was.
```

Tags: `<sigh> <laugh> <chuckle> <breath> <whispers> <short pause> <long pause>`. Write numbers as words
("twenty-five", not "25"); they're read more naturally.

### 6. Design your own voice (free, doesn't use your daily limit)

```powershell
python voice.py design --name "Old Wizard" --gender male --lang en-US --desc "Around 70, warm gravelly voice, slow and wise with a hint of mischief." --preview wizard.wav
python voice.py say "Gather round." -v "Old Wizard" -o wizard-line.wav
python voice.py mine            # list your voices
```

### 7. Stay inside the free tier

Each model allows 10 requests a day and 3 a minute. voice.py moves to the next model by itself, so you get up to
40 a day. Check what's left with `python voice.py usage` (it resets at midnight Pacific time).

### 8. Or just ask Claude

In Claude Code, say things like *"make a voiceover of this script"*, *"read this out in a calm voice"* or
*"pick a voice"*. Claude runs voice.py for you; "pick a voice" makes a page of samples to choose from.
See `SKILL.md` for every command.

Note: Google's free tier may use submitted text to improve its products, so don't send private content.

## Your settings

Out of the box the default voice is the studio voice **Kore**. Your own settings stay on your PC and are not
committed:

- `config.json`: your default voice and style (`config.example.json` shows the format).
- `voices.json`: the voices you design.

## Used by

**manhwa-recap**: manhwa recap Shorts for Panel One Studios (private for now).

## License

[MIT](LICENSE)
