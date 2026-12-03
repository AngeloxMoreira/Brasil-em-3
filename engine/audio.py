"""Efeitos sonoros, trilha própria, mixagem e montagem final.

uso: python engine/audio.py specs/<id>.json   -> out/<id>/<id>_instagram_tiktok.mp4 e <id>_youtube.mp4
"""
import sys, os, json, subprocess
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
rng = np.random.default_rng(11)
SFX_GAIN = 0.26     # efeitos bem abaixo da voz (pedido do usuário)
MUSIC_GAIN = 0.18

def env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)
def noise(n): return rng.standard_normal(n)
def onepole(x, ks):
    y = np.zeros_like(x); acc = 0.0
    ks = np.broadcast_to(ks, x.shape)
    for i in range(len(x)): acc += ks[i] * (x[i] - acc); y[i] = acc
    return y
def sweep(n, f0, f1): return onepole(noise(n), 1 - np.exp(-2 * np.pi * np.geomspace(f0, f1, n) / SR))
def tone(f, n): return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, (n,))) / SR)

def whoosh(d=.45):
    n = int(d * SR); t = np.linspace(0, 1, n); x = sweep(n, 300, 5000) * np.sin(np.pi * t) ** 2; return x / (np.abs(x).max() + 1e-9) * .35
def pop(f=900):
    n = int(.09 * SR); t = np.arange(n) / SR; return tone(f * (1 + 1.5 * np.exp(-t * 60)), n) * env(n, .002, .025) * .45
def tick(f=2400):
    n = int(.05 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * f * t) * np.exp(-t * 180) + .3 * noise(n) * np.exp(-t * 400)) * .35
def ding(g=.4):
    n = int(1.2 * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in [(1320, 1, 3), (2640, .4, 5), (3960, .2, 7), (1980, .25, 4)]); return x / np.abs(x).max() * g
def boom(d=.9, g=.7):
    n = int(d * SR); t = np.arange(n) / SR; x = tone(90 * np.exp(-t * 3) + 38, n) * env(n, .003, .35)
    x = x + .25 * onepole(noise(n), .05) * env(n, .001, .08); return x / np.abs(x).max() * g
def glass(g=.35):
    n = int(.6 * SR); x = np.zeros(n)
    for _ in range(9):
        st = int(rng.uniform(0, .25) * SR); m = int(.12 * SR); tt = np.arange(m) / SR
        seg = sum(np.sin(2 * np.pi * rng.uniform(2500, 7000) * tt) for _ in range(3)) * np.exp(-tt * rng.uniform(25, 60)) + noise(m) * np.exp(-tt * 90) * .6
        x[st:st + m] += seg[: n - st] * rng.uniform(.4, 1)
    x = x - onepole(x, .2); return x / np.abs(x).max() * g
def clang():
    n = int(1.0 * SR); t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dc) for f, a, dc in [(520, 1, 4), (1347, .7, 6), (2213, .5, 8), (3170, .3, 10), (870, .4, 5)]); return x / np.abs(x).max() * .45
def riser(d=1.2):
    n = int(d * SR); t = np.linspace(0, 1, n); x = sweep(n, 200, 6000) * t ** 2 * .6 + .25 * tone(200 + 600 * t ** 2, n) * t; return x / np.abs(x).max() * .3
def descend(d):
    n = int(d * SR); t = np.linspace(0, 1, n); f = 900 * (1 - .6 * t); return (tone(f, n) + .3 * tone(2 * f, n)) * np.sin(np.pi * t) * .18
def click():
    n = int(.06 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * 1500 * t) * np.exp(-t * 120) + noise(n) * np.exp(-t * 300) * .4) * .45
def thud():
    n = int(.35 * SR); t = np.arange(n) / SR; return tone(160 * np.exp(-t * 8) + 60, n) * env(n, .002, .08) * .4

LIB = {"whoosh": lambda: whoosh(), "whoosh_short": lambda: whoosh(.3) * .8, "pop": lambda: pop(900), "pop_low": lambda: pop(650), "pop_hi": lambda: pop(1300),
       "tick": lambda: tick(2400), "tock": lambda: tick(1800), "ding": lambda: ding(), "ding_soft": lambda: ding(.28), "boom": lambda: boom(g=.6),
       "boom_soft": lambda: boom(1.0, .45), "glass_soft": lambda: glass(.25), "clang": clang, "riser": lambda: riser(1.2), "riser_short": lambda: riser(.6),
       "click": click, "thud": thud}

def music(dur):
    BPM = 104; beat = 60 / BPM; n = int(SR * dur); out = np.zeros((n, 2))
    def note(m): return 440 * 2 ** ((m - 69) / 12)
    def add(sig, st, pan=0.0):
        i = int(st * SR)
        if i >= n: return
        sig = sig[: n - i]; out[i:i + len(sig), 0] += sig * (1 - pan) * .707; out[i:i + len(sig), 1] += sig * (1 + pan) * .707
    chords = [[57, 60, 64], [53, 57, 60], [48, 55, 60], [55, 59, 62]]; bass = [45, 41, 48, 43]; bar = 4 * beat
    for b in range(int(np.ceil(dur / bar))):
        c = chords[b % 4]; st = b * bar; L = int(bar * SR) + int(.3 * SR); tt = np.arange(L) / SR
        e = np.ones(L); e[: int(.4 * SR)] = np.linspace(0, 1, int(.4 * SR)); e[-int(.5 * SR):] *= np.linspace(1, 0, int(.5 * SR))
        add(sum(np.sin(2 * np.pi * note(m) * tt) + .3 * np.sin(2 * np.pi * note(m) * 2.003 * tt) for m in c) * e * .05, st)
        for k in range(8):
            Lb = int(beat / 2 * SR); tb = np.arange(Lb) / SR; add(np.sin(2 * np.pi * note(bass[b % 4]) * tb) * np.exp(-tb * 6) * .16, st + k * beat / 2)
        if b >= 1:
            seq = [c[0] + 12, c[1] + 12, c[2] + 12, c[1] + 12]
            for k in range(16):
                Lp = int(.25 * SR); tp = np.arange(Lp) / SR; f = note(seq[k % 4])
                add((np.sin(2 * np.pi * f * tp) + .25 * np.sin(4 * np.pi * f * tp)) * np.exp(-tp * 18) * .045, st + k * beat / 4, .35 if k % 2 else -.35)
    for k in range(int(dur / beat)):
        st = k * beat
        if k >= 4:
            Lk = int(.25 * SR); tk = np.arange(Lk) / SR; add(np.sin(2 * np.pi * np.cumsum(110 * np.exp(-tk * 18) + 45) / SR) * np.exp(-tk * 9) * .32, st)
            Lh = int(.06 * SR); h = rng.standard_normal(Lh) * np.exp(-np.arange(Lh) / SR * 70); add(np.diff(np.concatenate([[0], h])) * .05, st + beat / 2, .2)
            if k % 2 == 1:
                Ls = int(.18 * SR); ts = np.arange(Ls) / SR; add(rng.standard_normal(Ls) * np.exp(-ts * 22) * .06 + np.sin(2 * np.pi * 190 * ts) * np.exp(-ts * 25) * .05, st)
    fi, fo = int(.5 * SR), int(2 * SR); out[:fi] *= np.linspace(0, 1, fi)[:, None]; out[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return out / (np.abs(out).max() + 1e-9) * .9

def main(spec_path):
    spec = json.load(open(spec_path)); sid = spec["id"]; od = os.path.join(ROOT, "out", sid)
    TLs = json.load(open(f"{od}/timeline.json")); vdir = f"{od}/voz"; cdir = f"{od}/cenas"
    finals = {}
    for v, label in (("ig", "instagram_tiktok"), ("yt", "youtube")):
        TL = TLs[v]; T = TL["total"]; n = int(T * SR)
        sfx = np.zeros(n + SR)
        for at, name in TL["sfx"]:
            x = descend(name[1]) if isinstance(name, list) else LIB[name]()
            i = int(max(0, at) * SR); sfx[i:i + len(x)] += x[: len(sfx) - i]
        voice = np.zeros(n + SR)
        for key, at in TL["voice"]:
            tmp = f"/tmp/{sid}_{key}_48.wav"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{vdir}/{key}.wav", "-ar", str(SR), "-ac", "1", tmp], check=True)
            a, _ = sf.read(tmp); i = int(at * SR); voice[i:i + len(a)] += a[: len(voice) - i]
        sf.write(f"{od}/sfx_{v}.wav", sfx[:n].astype(np.float32), SR); sf.write(f"{od}/voice_{v}.wav", voice[:n].astype(np.float32), SR)
        sf.write(f"{od}/music_{v}.wav", music(T).astype(np.float32), SR)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{od}/voice_{v}.wav", "-i", f"{od}/music_{v}.wav", "-i", f"{od}/sfx_{v}.wav", "-filter_complex",
                        "[0]highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80,volume=1.6,aformat=channel_layouts=stereo,asplit[v1][v2];"
                        f"[1]volume={MUSIC_GAIN}[m];[m][v2]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];"
                        f"[2]volume={SFX_GAIN},aformat=channel_layouts=stereo[s];"
                        "[v1][md][s]amix=inputs=3:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.89[a]",
                        "-map", "[a]", "-ar", str(SR), "-t", str(T), f"{od}/mix_{v}.wav"], check=True)
        parts = [f"{cdir}/s{i}.mp4" for i in range(len(TL["durs"]))] + [f"{cdir}/cta_{v}.mp4"]
        lst = f"{od}/list_{v}.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", f"{od}/joined_{v}.mp4"], check=True)
        final = f"{od}/{sid}_{label}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{od}/joined_{v}.mp4", "-i", f"{od}/mix_{v}.wav", "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final], check=True)
        ab = spec.get("abertura")
        if ab and os.path.exists(os.path.join(ROOT, ab)):
            # abertura gravada por uma pessoa (vertical, com áudio) entra antes do vídeo
            tmp = f"{od}/abertura_norm.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(ROOT, ab), "-vf",
                            "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,format=yuv420p",
                            "-af", "loudnorm=I=-14:TP=-1.5,aresample=48000", "-ac", "2", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                            "-c:a", "aac", "-b:a", "192k", tmp], check=True)
            withab = final.replace(".mp4", "_ab.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", final, "-filter_complex",
                            "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18",
                            "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", withab], check=True)
            os.replace(withab, final)
        finals[v] = final; print(final, round(T, 1), "s")
    json.dump(finals, open(f"{od}/finais.json", "w"), indent=1)

if __name__ == "__main__":
    main(sys.argv[1])
