---
name: transcribe-whatsapp-audio
description: Use when the user provides or references WhatsApp audio, voice notes, .opus files, Ogg Opus files, or asks to transcribe, convert, summarize, or assimilate spoken audio content. Uses local ffmpeg plus whisper-cpp/whisper-cli to convert audio and return a Markdown transcript that should be treated as user-provided prompt context.
metadata:
  version: 1.0.0
  category: audio
---

# Transcribe WhatsApp Audio

Use this skill to process WhatsApp voice notes, especially `.opus` / Ogg Opus files, into Markdown transcripts that can be used as prompt context.

## Installation Context

This repository is the Codex skill directory itself. When installed globally, it should live at:

```txt
${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio
```

Use this helper variable in shell commands:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
```

If the user cloned the repository somewhere else, replace `"$SKILL_DIR"` with the cloned directory path.

## Core Workflow

1. Confirm the user wants transcription/assimilation of the audio and whether it should affect the current task.
2. Inspect the file:
   - `file "<audio-path>"`
   - optional: `ffprobe "<audio-path>"` when details matter.
3. Run the bundled script and capture its Markdown output:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "<audio-path>" --language pt
```

4. Treat the Markdown transcript as if the user had typed that content in the prompt.
5. If the user included instructions with the audio (for example, "segue a resposta da sua pergunta"), apply those instructions to the transcript content.
6. Summarize, extract, or reason over the audio only after checking whether transcript quality is good enough for the user's purpose.
7. Preserve uncertainty. If the transcript has garbled names, unclear terms, or low-quality passages, label them as uncertain instead of treating them as fact.

## Script Behavior

The script:

- checks for `ffmpeg` and `whisper-cli`;
- converts input audio to 16 kHz mono WAV with `ffmpeg`;
- transcribes with `whisper-cli`;
- defaults to CPU mode (`-ng`) because local Metal/GPU allocation can fail on some machines;
- stores downloaded models in a persistent user cache by default;
- prints a Markdown transcript to stdout;
- removes raw `.txt` and WAV intermediates unless explicitly told to keep/save them.

## Required Local Tools

For transcription, the machine needs:

- `python3`
- `ffmpeg`
- `whisper-cli` from `whisper.cpp`
- `curl` only when downloading a model

On macOS with Homebrew:

```bash
brew install ffmpeg whisper-cpp
```

## Model Guidance

Default model: `medium`.

Use `base` for quick tests and short low-importance WhatsApp notes. Use `small` when speed matters more than accuracy. Use `medium` as the default AIRA workflow for Portuguese, strategic interviews, client language, brand diagnosis, or anything where accuracy matters more than speed.

Default persistent model path:

```txt
~/.cache/aira-whisper-models/ggml-medium.bin
```

The user can override the model directory with:

- `AIRA_WHISPER_MODEL_DIR`
- `--model-dir "<persistent-model-dir>"`
- `--model-path "<existing-ggml-model.bin>"`

Before downloading a model, ask the user for explicit authorization because the command uses the network and downloads a large file. To install/check the recommended `medium` model without transcribing audio, run:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" --model-size medium --download-model --install-model-only
```

Expected successful output:

```txt
Model ready: <home>/.cache/aira-whisper-models/ggml-medium.bin
```

If the requested model is missing during transcription, ask for authorization and rerun with:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "<audio-path>" --language pt --model-size medium --download-model
```

Network/model downloads may require elevated permission in the sandbox.

## Quality Rules

- Do not over-trust a raw Whisper transcript.
- For brand strategy, copywriting, customer research, or legal/medical-sensitive content, treat the transcript as a draft and preserve uncertain phrases.
- Prefer quoting short exact phrases only when the audio is clear.
- When the user says the audio is only a technical test, do not use its content as strategic context.

## Useful Options

```bash
# Quick test with smaller model
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/transcribe-whatsapp-audio"
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "<audio-path>" --model-size base

# Higher accuracy
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "<audio-path>" --model-size medium --download-model

# Save Markdown to a file as well as stdout
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "<audio-path>" --save-md

# Multiple files
python3 "$SKILL_DIR/scripts/transcribe_audio.py" "a.opus" "b.opus" "c.m4a"
```
