"""Gera a narração do Reel com a voz clonada do dono (Chatterbox, referência em brand/voz/ ou ../assets/).

O dono decidiu em 14/12/2026 não gravar os vídeos: a narração é feita com o modelo da voz dele.

uso: python3 engine/narrar.py producao/AAAA-MM-DD/<slot>

Para cada cena gera a fala, confere ouvindo de volta (faster-whisper) e tenta outras sementes
se a voz errar palavras. Junta tudo em:
  narracao.wav          a narração inteira
  narracao_tempos.json  início de cada cena e o tempo de cada palavra (o montar.py usa isto
                        para a legenda e os cortes, sem precisar adivinhar pelas pausas)
Imprime "VOZ OK" quando todas as falas passaram na conferência.
"""
import difflib, hashlib, json, os, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from textnorm import spoken, words_for_check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, "brand", "voz", "voz_referencia.wav")
if not os.path.exists(REF):  # dentro do repositório Brasil-em-3 (pasta v3/): usa a mesma referência do sistema antigo
    REF = os.path.join(os.path.dirname(ROOT), "assets", "voz_referencia.wav")
# Mesmos ajustes do sistema antigo, aprovados pelo dono (tom e entonação próximos da voz dele).
VOZ_CFG = dict(exaggeration=0.5, cfg_weight=0.5, temperature=0.75)
PAUSA = 0.22    # respiro entre uma cena e outra (s)
SEMENTES = [3, 7, 13, 21, 42]


def carregar():
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel
    tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    asr = WhisperModel(os.environ.get("B3_WHISPER", "small"), device="cpu", compute_type="int8")
    return torch, tts, asr


def gerar_fala(texto, torch, tts, asr):
    """devolve (áudio, palavras ouvidas [(w, ini, fim)], nota da conferência)"""
    import librosa
    say = spoken(texto)
    esperado = words_for_check(say)
    melhor = None
    for seed in SEMENTES:
        torch.manual_seed(seed)
        a = tts.generate(say, language_id="pt", audio_prompt_path=REF, **VOZ_CFG).squeeze().cpu().numpy()
        thr = 0.02 * np.abs(a).max(); idx = np.where(np.abs(a) > thr)[0]
        a = a[max(0, idx[0] - 480): idx[-1] + 2400]
        segs, _ = asr.transcribe(librosa.resample(a.astype(np.float32), orig_sr=tts.sr, target_sr=16000),
                                 language="pt", word_timestamps=True)
        ww = [(w.word.strip(), round(w.start, 3), round(w.end, 3)) for s in segs for w in s.words]
        ouvido = words_for_check(" ".join(w[0] for w in ww))
        nota = difflib.SequenceMatcher(None, esperado, ouvido).ratio()
        if ww and ww[-1][2] + 0.3 < len(a) / tts.sr:   # corta respiração depois da última palavra
            a = a[: int((ww[-1][2] + 0.3) * tts.sr)]
        dur = len(a) / tts.sr
        n = max(1, len(say.split()))
        plausivel = 0.18 <= dur / n <= (1.1 if n <= 2 else 0.55)
        score = nota - (0 if plausivel else 0.3)
        print(f"  semente {seed}: conferência {nota:.2f}, {dur:.1f} s", flush=True)
        if melhor is None or score > melhor[0]:
            melhor = (score, a, ww, nota)
        if nota >= 0.84 and plausivel:
            break
    return melhor[1], melhor[2], melhor[3]


def main(pasta):
    pasta = os.path.abspath(pasta)
    spec = json.load(open(os.path.join(pasta, "roteiro.json"), encoding="utf-8"))
    torch, tts, asr = carregar()
    sr = tts.sr
    cache = os.path.join(pasta, "voz_cache")
    os.makedirs(cache, exist_ok=True)
    partes, cenas, t = [], [], 0.0
    for i, c in enumerate(spec["cenas"]):
        fala = (c.get("fala") or "").strip()
        if not fala:
            cenas.append({"ini": round(t, 3), "palavras": [], "nota": 1.0, "fala": ""})
            continue
        print(f"cena {i + 1}: {fala[:60]}…", flush=True)
        # cache por cena: se a sessão cair no meio (ex.: falta de memória), a nova rodada reaproveita as cenas prontas
        chave = hashlib.sha1((spoken(fala) + repr(VOZ_CFG) + REF).encode()).hexdigest()[:12]
        cw, cj = os.path.join(cache, f"{chave}.wav"), os.path.join(cache, f"{chave}.json")
        if os.path.exists(cw) and os.path.exists(cj):
            a = sf.read(cw, dtype="float32")[0]
            info = json.load(open(cj, encoding="utf-8"))
            ww, nota = [tuple(w) for w in info["palavras"]], info["nota"]
            print(f"  (reaproveitada do cache: conferência {nota:.2f}, {len(a) / sr:.1f} s)", flush=True)
        else:
            a, ww, nota = gerar_fala(fala, torch, tts, asr)
            sf.write(cw, a, sr)
            json.dump({"palavras": ww, "nota": nota}, open(cj, "w", encoding="utf-8"))
        cenas.append({"ini": round(t, 3), "fala": fala, "nota": round(nota, 3),
                      "palavras": [(w, round(s + t, 3), round(e + t, 3)) for w, s, e in ww]})
        partes += [a, np.zeros(int(PAUSA * sr), dtype=a.dtype)]
        t += len(a) / sr + PAUSA
    audio = np.concatenate(partes[:-1]) if partes else np.zeros(sr)
    sf.write(os.path.join(pasta, "narracao.wav"), audio, sr)
    json.dump({"voz": "clonada", "duracao": round(len(audio) / sr, 3), "cenas": cenas},
              open(os.path.join(pasta, "narracao_tempos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ruins = {i + 1: c["nota"] for i, c in enumerate(cenas) if c["nota"] < 0.8}
    print(f"narração: {len(audio) / sr:.1f} s")
    print("VOZ OK" if not ruins else f"ATENÇÃO, cenas com conferência baixa: {ruins} (reescreva a fala dessas cenas e rode de novo)")


if __name__ == "__main__":
    main(sys.argv[1])
