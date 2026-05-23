#!/usr/bin/env python3
"""Transcribe WhatsApp/Ogg Opus audio using ffmpeg and whisper-cpp.

This script intentionally uses only the Python standard library. It shells out to
ffmpeg for decoding and whisper-cli for transcription.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


MODEL_URLS = {
    "tiny": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.bin",
    "base": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin",
    "small": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin",
    "medium": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-medium.bin",
    "large-v3": "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-large-v3.bin",
}

DEFAULT_MODEL_DIR = os.environ.get(
    "AIRA_WHISPER_MODEL_DIR",
    str(Path.home() / ".cache" / "aira-whisper-models"),
)
DEFAULT_WORK_DIR = str(Path(tempfile.gettempdir()) / "whatsapp-audio-transcripts")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert WhatsApp audio to WAV and transcribe with whisper-cpp."
    )
    parser.add_argument("audio", nargs="*", help="Audio file path(s), e.g. .opus")
    parser.add_argument("--language", "-l", default="pt", help="Whisper language code")
    parser.add_argument("--model-size", default="medium", choices=sorted(MODEL_URLS))
    parser.add_argument("--model-path", help="Explicit GGML model path")
    parser.add_argument(
        "--model-dir",
        default=DEFAULT_MODEL_DIR,
        help="Directory for GGML model files",
    )
    parser.add_argument(
        "--work-dir",
        default=DEFAULT_WORK_DIR,
        help="Directory where temporary files and optional Markdown transcripts are written",
    )
    parser.add_argument("--threads", "-t", default="4", help="whisper-cli thread count")
    parser.add_argument("--download-model", action="store_true", help="Download missing model")
    parser.add_argument(
        "--install-model-only",
        action="store_true",
        help="Download/check the selected model and exit without transcribing audio",
    )
    parser.add_argument("--keep-wav", action="store_true", help="Keep converted WAV file")
    parser.add_argument("--keep-raw", action="store_true", help="Keep raw whisper-cli .txt file")
    parser.add_argument("--save-md", action="store_true", help="Save Markdown transcript to a .md file")
    parser.add_argument("--use-gpu", action="store_true", help="Allow whisper-cli GPU mode")
    parser.add_argument("--prompt", help="Optional initial Whisper prompt")
    args = parser.parse_args()

    if args.install_model_only:
        args.download_model = True
    elif not args.audio:
        parser.error("audio path is required unless --install-model-only is used")

    return args


def expand_path(value: str) -> Path:
    return Path(os.path.expandvars(value)).expanduser()


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise SystemExit(
            f"Missing required tool: {name}. Install it first, then rerun this script."
        )
    return path


def safe_stem(path: Path) -> str:
    stem = path.stem.strip() or "audio"
    stem = re.sub(r"[^A-Za-z0-9_-]+", "-", stem)
    stem = stem.strip(".-_")
    return stem or "audio"


def unique_base(output_dir: Path, stem: str) -> Path:
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    base = output_dir / f"{stem}-{stamp}"
    counter = 1
    while Path(str(base) + ".txt").exists():
        base = output_dir / f"{stem}-{stamp}-{counter}"
        counter += 1
    return base


def resolve_model(args: argparse.Namespace) -> Path:
    if args.model_path:
        model = expand_path(args.model_path)
    else:
        model = expand_path(args.model_dir) / f"ggml-{args.model_size}.bin"

    if model.exists() and model.stat().st_size > 1024 * 1024:
        return model

    if not args.download_model:
        raise SystemExit(
            "Whisper model not found or invalid: "
            f"{model}\n"
            "Rerun with --download-model, or pass --model-path to an existing .bin file."
        )

    require_tool("curl")
    model.parent.mkdir(parents=True, exist_ok=True)
    url = MODEL_URLS[args.model_size]
    tmp_model = model.with_name(f"{model.name}.download")
    print(f"Downloading {args.model_size} model to {model} ...", file=sys.stderr)
    try:
        subprocess.run(["curl", "-L", "--fail", url, "-o", str(tmp_model)], check=True)
        tmp_model.replace(model)
    finally:
        if tmp_model.exists():
            try:
                tmp_model.unlink()
            except OSError:
                pass

    if not model.exists() or model.stat().st_size <= 1024 * 1024:
        raise SystemExit(f"Downloaded model appears invalid: {model}")

    return model


def convert_to_wav(ffmpeg: str, audio: Path, wav_path: Path) -> None:
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(audio),
        "-ar",
        "16000",
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(wav_path),
    ]
    result = subprocess.run(cmd, text=True, capture_output=True)
    if result.returncode != 0:
        raise SystemExit(
            "ffmpeg failed while converting audio.\n"
            f"Command: {' '.join(cmd)}\n"
            f"stderr:\n{result.stderr.strip()}"
        )


def transcribe(
    whisper_cli: str,
    model: Path,
    wav_path: Path,
    output_base: Path,
    args: argparse.Namespace,
) -> tuple[Path, str]:
    cmd = [
        whisper_cli,
        "-m",
        str(model),
        "-f",
        str(wav_path),
        "-l",
        args.language,
        "-t",
        str(args.threads),
        "-otxt",
        "-of",
        str(output_base),
    ]
    if not args.use_gpu:
        cmd.insert(1, "-ng")
    if args.prompt:
        cmd.extend(["--prompt", args.prompt])

    result = subprocess.run(cmd, text=True, capture_output=True)
    if result.returncode != 0:
        raise SystemExit(
            "whisper-cli failed while transcribing audio.\n"
            f"Command: {' '.join(cmd)}\n"
            f"stdout:\n{result.stdout.strip()}\n"
            f"stderr:\n{result.stderr.strip()}"
        )

    transcript = Path(str(output_base) + ".txt")
    if not transcript.exists():
        raise SystemExit(f"whisper-cli finished but transcript was not created: {transcript}")
    return transcript, result.stdout


def read_transcript(raw_txt: Path) -> str:
    text = raw_txt.read_text(encoding="utf-8", errors="replace").strip()
    return text


def markdown_transcript(
    audio: Path,
    model: Path,
    language: str,
    raw_text: str,
) -> str:
    return "\n".join(
        [
            "## Transcricao de audio",
            "",
            f"**Arquivo:** `{audio}`",
            f"**Idioma:** `{language}`",
            f"**Modelo:** `{model.name}`",
            "",
            "### Conteudo transcrito",
            "",
            raw_text or "_Sem fala detectada._",
            "",
        ]
    )


def main() -> int:
    args = parse_args()
    if args.install_model_only:
        model = resolve_model(args)
        print(f"Model ready: {model}")
        return 0

    ffmpeg = require_tool("ffmpeg")
    whisper_cli = require_tool("whisper-cli")
    model = resolve_model(args)

    work_dir = expand_path(args.work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    markdown_outputs: list[str] = []
    saved_paths: list[Path] = []
    for raw_audio in args.audio:
        audio = Path(raw_audio).expanduser()
        if not audio.exists():
            print(f"Skipping missing file: {audio}", file=sys.stderr)
            continue

        base = unique_base(work_dir, safe_stem(audio))
        wav_path = Path(str(base) + ".wav")

        print(f"Converting: {audio}", file=sys.stderr)
        convert_to_wav(ffmpeg, audio, wav_path)

        print(f"Transcribing: {wav_path}", file=sys.stderr)
        raw_txt, _whisper_output = transcribe(whisper_cli, model, wav_path, base, args)
        raw_text = read_transcript(raw_txt)
        md = markdown_transcript(audio, model, args.language, raw_text)
        markdown_outputs.append(md)

        if args.save_md:
            md_path = Path(str(base) + ".md")
            md_path.write_text(md, encoding="utf-8")
            saved_paths.append(md_path)

        if not args.keep_wav:
            try:
                wav_path.unlink()
            except OSError:
                pass

        if not args.keep_raw:
            try:
                raw_txt.unlink()
            except OSError:
                pass

    if not markdown_outputs:
        return 1

    print("\n---\n".join(markdown_outputs))
    if saved_paths:
        print("\n## Arquivos Markdown salvos", file=sys.stderr)
        for path in saved_paths:
            print(path, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
