"""Gera a narração de cada cena com Chatterbox (voz feminina pt-BR), confere pela transcrição
(faster-whisper) e salva o tempo de cada palavra.

uso: python engine/voice.py specs/<id>.json
"""
import sys, os, json, difflib
import numpy as np, soundfile as sf, librosa, torch
sys.path.insert(0, os.path.dirname(__file__))
from textnorm import spoken, words_for_check, plain

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "assets", "voz_referencia.wav")
# 06/12: voz do dono do canal (gravação dele, autorizada; assets/voz_dono_original.opus, trecho 30–44 s).
# Teste: texto 100% correto, tom 142 Hz (dele: 138 Hz), maior variação de entonação. Não mudar sem pedido dele.
VOZ_CFG = dict(exaggeration=0.5, cfg_weight=0.5, temperature=0.75)

def lines_of(spec):
    out = []
    for i, sc in enumerate(spec["scenes"]):
        if sc.get("voice"): out.append((f"s{i}", sc["voice"]))
        if sc.get("voice2"): out.append((f"s{i}b", sc["voice2"]))
    out.append(("cta_ig", spec.get("cta_ig", "Esse foi o Brasil em três. Amanhã tem mais.")))
    out.append(("cta_yt", spec.get("cta_yt", "Esse foi o Brasil em três. Amanhã tem mais.")))
    return out

def gen_lines(lines, out_dir):
    """lines: lista de (chave, texto). Gera <chave>.wav conferidos e devolve o relatório."""
    os.makedirs(out_dir, exist_ok=True)
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    asr = WhisperModel("small", device="cpu", compute_type="int8")
    report = {}
    for key, text in lines:
        say = spoken(text)
        cache = os.path.join(out_dir, f"{key}.json")
        if os.path.exists(cache) and os.path.exists(os.path.join(out_dir, f"{key}.wav")):
            c = json.load(open(cache))
            if c.get("spoken") == say:  # fala igual já gerada: reaproveita (permite retomar/refazer só uma fala)
                report[key] = c; print(f"{key} reaproveitada ratio={c['ratio']}", flush=True); continue
        expected = words_for_check(say)
        best = None
        for attempt, seed in enumerate([3, 7, 13, 21, 42]):
            torch.manual_seed(seed)
            wav = tts.generate(say, language_id="pt", audio_prompt_path=REF, **VOZ_CFG)
            a = wav.squeeze().cpu().numpy()
            thr = 0.02 * np.abs(a).max(); idx = np.where(np.abs(a) > thr)[0]
            a = a[max(0, idx[0] - 480): idx[-1] + 2400]
            segs, _ = asr.transcribe(librosa.resample(a.astype(np.float32), orig_sr=tts.sr, target_sr=16000), language="pt", word_timestamps=True)
            words = [(w.word.strip(), round(w.start, 3), round(w.end, 3)) for s in segs for w in s.words]
            heard = words_for_check(" ".join(w[0] for w in words))
            ratio = difflib.SequenceMatcher(None, expected, heard).ratio()
            if words and words[-1][2] + 0.3 < len(a) / tts.sr:  # corta respiração/silêncio depois da última palavra
                a = a[: int((words[-1][2] + 0.3) * tts.sr)]
            dur = len(a) / tts.sr
            nw = max(1, len(say.split()))
            plausible = 0.18 <= dur / nw <= (1.1 if nw <= 2 else 0.55)
            score = ratio - (0 if plausible else 0.3)
            print(f"{key} seed={seed} ratio={ratio:.2f} dur={dur:.2f}s | {' '.join(w[0] for w in words)}", flush=True)
            if best is None or score > best[0]:
                best = (score, a, words, ratio)
            if ratio >= 0.84 and plausible:
                break
        score, a, words, ratio = best
        sf.write(os.path.join(out_dir, f"{key}.wav"), a, tts.sr)
        report[key] = {"text": text, "spoken": say, "dur": len(a) / tts.sr, "ratio": round(ratio, 3), "words": words}
        json.dump(report[key], open(cache, "w"), ensure_ascii=False)
    return report

def main(spec_path):
    spec = json.load(open(spec_path))
    out_dir = os.path.join(ROOT, "out", spec["id"], "voz")
    report = gen_lines(lines_of(spec), out_dir)
    json.dump(report, open(os.path.join(out_dir, "voz.json"), "w"), ensure_ascii=False, indent=1)
    bad = {k: v["ratio"] for k, v in report.items() if v["ratio"] < 0.8}
    print("VOZ OK" if not bad else f"ATENCAO, falas com conferencia baixa: {bad}")

if __name__ == "__main__":
    main(sys.argv[1])
