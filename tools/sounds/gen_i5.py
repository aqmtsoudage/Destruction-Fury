#!/usr/bin/env python3
"""Famille sonore « i5 » (cinq cylindres en ligne turbo), tirée de l'enregistrement six cylindres du jeu.

Rôle : à fréquence d'allumage égale, un cinq cylindres tourne 1,2 fois plus vite qu'un six. Chaque cycle
(deux tours) d'un morceau d'eng_i6.wav compte six allumages : cinq sont gardés, le raccord est fondu. Les
écarts entre cylindres se répètent alors tous les cinq allumages : l'ordre 2,5 domine, bordé des demi-ordres
qui donnent le battement propre à ces moteurs. Un léger sifflement de turbine s'ajoute en pleine charge.
C'est une approximation, pas un enregistrement de cinq cylindres.

Usage : python3 tools/sounds/gen_i5.py
Sorties : docs/snd/eng_i5.wav, assets/sounds/eng_i5.wav (identiques) et, à l'écran, la table ENGT
à reporter dans docs/index.html et scripts/core/sound.gd, puis le contrôle des ordres moteur.
Dépendance : numpy.
"""
import shutil
import wave

import numpy as np

from gen_v12 import I6, ROOT, SR, order, read, stretch

# Régimes visés, dans l'ordre des morceaux d'eng_i6.wav (800, 1 800, 3 000, 4 300, 5 700 tr/min).
RPM = {800.0: 900.0, 1800.0: 2100.0, 3000.0: 3600.0, 4300.04: 5200.0, 5700.02: 7000.0}
CYL = (1.0, 0.80, 1.10, 0.74, 0.94)      # niveau des cinq allumages d'un cycle : tubulures de longueurs inégales
FADE = 0.45                              # fondu entre deux cycles (fraction d'un allumage)
TURBO = 64                               # ordre du sifflement de turbine (tours de vilebrequin)


def five(src, revs):
    """garde cinq allumages sur six à chaque cycle ; renvoie le signal et le nombre de cycles"""
    cyc = revs // 2
    n = 5 * int(round(len(src) / (revs * 3)))
    fire = n / 5
    f = int(fire * FADE)
    out = np.zeros(cyc * n)
    ramp = np.sin(np.linspace(0, np.pi / 2, f)) ** 2
    for c in range(cyc):
        a = int(round(c * len(src) / (revs / 2)))
        s = src[np.arange(a, a + n + f) % len(src)].copy()
        s[:f] *= ramp
        s[n:] *= 1 - ramp
        out[np.arange(c * n, c * n + n + f) % len(out)] += s
    k = np.arange(len(out)) / fire
    i = np.floor(k).astype(int)
    u = 0.5 - 0.5 * np.cos(np.pi * (k - i))
    g = np.array(CYL)
    return out * (g[i % 5] * (1 - u) + g[(i + 1) % 5] * u), cyc


def main():
    x = read(ROOT / "docs/snd/eng_i6.wav")
    out, table, pos = [], [], 0
    for rpm, on, a, n in I6:
        src = x[a:a + n]
        s, cyc = five(src, int(round(n / SR * rpm / 60)))
        revs = 2 * cyc
        m = int(round(revs * 60 / RPM[rpm] * SR))
        s = stretch(s, m)
        s /= s.std()
        drive = (0.60 if on else 0.32) * (0.7 + 0.5 * RPM[rpm] / 7000)
        s = np.tanh(s * drive + 0.15) - np.tanh(0.15)
        s -= s.mean()
        s *= src.std() / s.std()
        if on and RPM[rpm] > 3000:
            s += 0.035 * src.std() * np.sin(2 * np.pi * TURBO * revs * np.arange(m) / m)
        s *= min(1.0, 0.95 / np.abs(s).max())
        real = revs * 60 * SR / m
        out.append(s)
        table.append([round(real, 2), on, pos, m])
        pos += m
        o = {q: order(s, revs, q) for q in (0.5, 1, 1.5, 2, 2.5, 3, 5, 7.5, 10)}
        print(f"{real:8.2f} tr/min {'charge' if on else 'lever '} rms {s.std():.3f} crête {np.abs(s).max():.2f} "
              + " ".join(f"o{k}={v:.0f}" for k, v in o.items()))
        assert o[2.5] > max(o[2], o[3], o[1.5]), "l'ordre 2,5 doit dominer ses voisins"
    pcm = (np.concatenate(out) * 32767).round().astype("<i2")
    web = ROOT / "docs/snd/eng_i5.wav"
    with wave.open(str(web), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    shutil.copyfile(web, ROOT / "assets/sounds/eng_i5.wav")
    print("ENGT i5 =", str(table).replace(" ", ""))


if __name__ == "__main__":
    main()
