#!/usr/bin/env bash
# Prepara uma sessão nova (nuvem ou computador). Leva ~3-5 min (a voz clonada usa torch + chatterbox).
set -e
PIP="pip install --break-system-packages -q"
python3 -c "import num2words" 2>/dev/null || $PIP --no-deps num2words
python3 -c "import soundfile, numpy, PIL" 2>/dev/null || $PIP soundfile numpy pillow
python3 -c "import torch" 2>/dev/null || $PIP torch torchaudio --index-url https://download.pytorch.org/whl/cpu
python3 -c "import torchaudio" 2>/dev/null || $PIP torchaudio --index-url https://download.pytorch.org/whl/cpu
python3 -c "import chatterbox" 2>/dev/null || $PIP --no-deps chatterbox-tts
$PIP librosa s3tokenizer diffusers resemble-perth conformer omegaconf pyloudnorm transformers safetensors faster-whisper 2>&1 | grep -v -i warn || true
which ffmpeg >/dev/null || (apt-get update -qq && apt-get install -y -qq ffmpeg)
node -e "require('playwright')" 2>/dev/null || echo "aviso: playwright não encontrado para o node (npm i -g playwright)"
python3 - <<'PY'
import os
try:
    from faster_whisper import WhisperModel
    WhisperModel(os.environ.get("B3_WHISPER", "small"), device="cpu", compute_type="int8")
    print("transcrição: OK (legenda palavra por palavra)")
except Exception as e:
    print(f"transcrição: indisponível ({type(e).__name__}) -> legenda sincronizada pelas pausas. Libere huggingface.co na rede do ambiente.")
PY
python3 -c "from chatterbox.mtl_tts import ChatterboxMultilingualTTS; print('voz clonada: biblioteca OK')" || echo "ERRO: chatterbox não instalou; sem ele não há narração"
echo "setup ok"
