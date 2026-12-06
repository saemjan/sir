#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CONDA_BIN="${CONDA_EXE:-conda}"
ENV_PREFIX="${QCOS_VIDEO_ENV:-$HOME/.conda/envs/qcos-video}"

if ! command -v "$CONDA_BIN" >/dev/null 2>&1; then
    printf '[video-setup] conda is required to create an isolated Python 3.11 environment\n' >&2
    exit 2
fi

if [ ! -x "$ENV_PREFIX/bin/python" ]; then
    "$CONDA_BIN" create --yes --prefix "$ENV_PREFIX" --channel conda-forge \
        python=3.11 ffmpeg cairo pango pycairo texlive-core
else
    "$CONDA_BIN" install --yes --prefix "$ENV_PREFIX" --channel conda-forge \
        python=3.11 ffmpeg cairo pango pycairo texlive-core
fi

"$CONDA_BIN" run --prefix "$ENV_PREFIX" python -m pip install --upgrade pip
"$CONDA_BIN" run --prefix "$ENV_PREFIX" python -m pip install \
    -r "$ROOT/requirements.txt"

"$CONDA_BIN" run --prefix "$ENV_PREFIX" python -c \
    'import manim, TTS, torch; print("Manim, XTTS, and PyTorch are ready")'
"$CONDA_BIN" run --prefix "$ENV_PREFIX" ffmpeg -version
"$CONDA_BIN" run --prefix "$ENV_PREFIX" ffprobe -version
"$CONDA_BIN" run --prefix "$ENV_PREFIX" latex --version
if ! command -v dvisvgm >/dev/null 2>&1; then
    printf '[video-setup] dvisvgm is required; install the system package and rerun setup\n' >&2
    exit 2
fi
dvisvgm --version

printf '[video-setup] ready; run: make -f Makefile.mk video\n'
