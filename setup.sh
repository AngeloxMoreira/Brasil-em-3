#!/usr/bin/env bash
# Instala tudo que o Brasil em 3 precisa numa sessão nova (CPU). Leva ~3-5 min.
set -e
PIP="pip install --break-system-packages -q"
python3 -c "import torch" 2>/dev/null || $PIP torch torchaudio --index-url https://download.pytorch.org/whl/cpu
python3 -c "import torchaudio" 2>/dev/null || $PIP torchaudio --index-url https://download.pytorch.org/whl/cpu
python3 -c "import chatterbox" 2>/dev/null || $PIP --no-deps chatterbox-tts
$PIP librosa s3tokenizer diffusers resemble-perth conformer omegaconf pyloudnorm transformers safetensors faster-whisper num2words soundfile pillow numpy 2>&1 | grep -v -i warn || true
which ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
python3 -c "from chatterbox.mtl_tts import ChatterboxMultilingualTTS; from faster_whisper import WhisperModel; import num2words; print('setup ok')"
