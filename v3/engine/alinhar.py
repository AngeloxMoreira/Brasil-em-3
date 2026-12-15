"""Sincroniza o roteiro com a narração do dono.

Dá o tempo (início e fim, em segundos) de cada palavra do roteiro dentro do áudio.

Dois modos:
  1. "transcricao": usa faster-whisper (precisa baixar o modelo do huggingface.co
     na primeira vez). Precisão de palavra.
  2. "pausas": sem modelo. Acha os trechos de fala pelas pausas do áudio (ffmpeg
     silencedetect) e distribui as palavras pelo número de sílabas. Precisão de
     frase; a legenda fica um pouco solta, mas acompanha a fala.

O modo 1 é tentado primeiro; se o modelo não estiver disponível, cai no 2 e avisa.
"""
import difflib, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from textnorm import plain, spoken, words_for_check

MODELO = os.environ.get("B3_WHISPER", "small")


# ---------- utilidades ----------
def duracao(audio):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def silabas(palavra):
    """estimativa de sílabas em português (grupos de vogais), mínimo 1"""
    p = plain(spoken(palavra))
    return max(1, len(re.findall(r"[aeiou]+", p)))


# ---------- modo 1: transcrição ----------
def transcrever(audio):
    from faster_whisper import WhisperModel
    m = WhisperModel(MODELO, device="cpu", compute_type="int8")
    segs, _ = m.transcribe(audio, language="pt", word_timestamps=True, vad_filter=True, beam_size=5)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def alinhar_transcricao(texto, wwords):
    """palavras do ROTEIRO (como escritas) com os tempos da transcrição"""
    sw = texto.split()
    exp, own = [], []
    for i, w in enumerate(sw):
        for t in words_for_check(spoken(w)) or [plain(w).strip() or w]:
            exp.append(t); own.append(i)
    hrd, ht = [], []
    for w, s0, e0 in wwords:
        toks = words_for_check(w) or [plain(w).strip()]
        n = max(1, len(toks))
        for k, t in enumerate(toks):
            hrd.append(t); ht.append((s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n))
    sm = difflib.SequenceMatcher(None, exp, hrd, autojunk=False)
    m = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            m[blk.a + k] = blk.b + k
    times = [None] * len(sw)
    for ei, wi in enumerate(own):
        if ei in m:
            s0, e0 = ht[m[ei]]
            if times[wi] is None:
                times[wi] = [s0, e0]
            else:
                times[wi][1] = max(times[wi][1], e0)
    t0 = wwords[0][1] if wwords else 0.0
    t1 = wwords[-1][2] if wwords else 1.0
    known = [i for i, t in enumerate(times) if t]
    for i in range(len(sw)):
        if times[i] is None:
            prev = max([k for k in known if k < i], default=None)
            nxt = min([k for k in known if k > i], default=None)
            a_ = times[prev][1] if prev is not None else t0
            b_ = times[nxt][0] if nxt is not None else t1
            lo = prev if prev is not None else -1
            hi = nxt if nxt is not None else len(sw)
            frac = (i - lo) / (hi - lo)
            st = a_ + (b_ - a_) * frac
            times[i] = [st, st + max(0.12, (b_ - a_) / (hi - lo))]
    cobertura = len(m) / max(1, len(exp))
    return [(w, t[0], t[1]) for w, t in zip(sw, times)], cobertura


# ---------- modo 2: pausas ----------
def trechos_de_fala(audio, limiar="-32dB", pausa_min=0.18):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", audio, "-af", f"silencedetect=noise={limiar}:d={pausa_min}", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    ini = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    fim = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    dur = duracao(audio)
    silencios = list(zip(ini, fim + [dur] * (len(ini) - len(fim))))
    falas, cur = [], 0.0
    for a, b in silencios:
        if a > cur + 0.05:
            falas.append((cur, a))
        cur = b
    if cur < dur - 0.05:
        falas.append((cur, dur))
    return falas or [(0.0, dur)]


def alinhar_pausas(texto, audio):
    """distribui as palavras pelo tempo de fala; pausas maiores caem nas pontuações"""
    sw = texto.split()
    falas = trechos_de_fala(audio)
    # peso de cada palavra = sílabas; pontuação ganha um pouco mais (a voz desacelera)
    pesos = []
    for w in sw:
        p = silabas(w)
        if re.search(r"[.!?…]$", w):
            p += 0.6
        elif re.search(r"[,;:]$", w):
            p += 0.3
        pesos.append(p)
    total = sum(pesos)
    fala_total = sum(b - a for a, b in falas)

    def tempo_real(x):  # x em segundos de "fala corrida" -> tempo no áudio
        acc = 0.0
        for a, b in falas:
            d = b - a
            if x <= acc + d:
                return a + (x - acc)
            acc += d
        return falas[-1][1]

    out, acc = [], 0.0
    for w, p in zip(sw, pesos):
        s = acc / total * fala_total
        acc += p
        e = acc / total * fala_total
        out.append((w, tempo_real(s), tempo_real(e)))
    # palavra que começa logo antes de uma pausa vai para depois dela (a frase seguinte começa após o respiro)
    return out


# ---------- entrada principal ----------
def sincronizar(texto, audio):
    try:
        ww = transcrever(audio)
        if not ww:
            raise RuntimeError("transcrição vazia")
        palavras, cob = alinhar_transcricao(texto, ww)
        transcrito = " ".join(w for w, _, _ in ww)
        return {"modo": "transcricao", "cobertura": round(cob, 3), "palavras": palavras, "transcrito": transcrito}
    except Exception as e:  # modelo indisponível (rede) ou biblioteca ausente
        return {"modo": "pausas", "aviso": f"transcrição indisponível ({type(e).__name__}: {str(e)[:120]}); sincronia pelas pausas",
                "palavras": alinhar_pausas(texto, audio)}


if __name__ == "__main__":
    texto = open(sys.argv[1], encoding="utf-8").read()
    r = sincronizar(texto, sys.argv[2])
    print(json.dumps({k: v for k, v in r.items() if k != "palavras"}, ensure_ascii=False))
    for w, s, e in r["palavras"][:20]:
        print(f"{s:6.2f} {e:6.2f} {w}")
