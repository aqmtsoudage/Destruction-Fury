#!/usr/bin/env python3
"""Famille sonore « f8 » (V8 à vilebrequin plat, haut régime), tirée de l'enregistrement quatre cylindres du jeu.

Rôle : un V8 à vilebrequin plat est fait de deux quatre cylindres qui s'allument à un quart de tour d'écart
(un V8 croisé, famille v8, allume irrégulièrement d'une rangée à l'autre : demi-ordres et battement grave).
Chaque morceau d'eng_i4.wav est donc ajouté à lui-même, retardé d'un quart de tour : l'ordre 4 domine et les
ordres impairs tombent ; un écart de niveau et d'angle entre rangées laisse un peu d'ordre 2, le timbre métallique
de ces moteurs. C'est une approximation, pas un enregistrement.

Usage : python3 tools/sounds/gen_f8.py
Sorties : docs/snd/eng_f8.wav, assets/sounds/eng_f8.wav (identiques) et, à l'écran, la table ENGT
à reporter dans docs/index.html et scripts/core/sound.gd, puis le contrôle des ordres moteur.
Dépendance : numpy.
"""
import shutil
import wave

import numpy as np

from gen_v12 import ROOT, SR, delay, order, read, stretch

# Morceaux d'eng_i4.wav (ENGT) : régime, pleine charge (1) ou lever de pied (0), début, longueur.
I4 = [(900.0, 1, 0, 20580), (2100.0, 1, 20580, 20160), (3600.0, 1, 40740, 19845), (5299.95, 1, 60585, 19970),
      (7299.86, 1, 80555, 19936), (900.0, 0, 100491, 20580), (2100.0, 0, 121071, 20160), (3600.0, 0, 141231, 19845),
      (5299.95, 0, 161076, 19970), (7299.86, 0, 181046, 19936)]
# Régimes visés : la plage utile monte à 8 600 tr/min.
RPM = {900.0: 1000.0, 2100.0: 2500.0, 3600.0: 4200.0, 5299.95: 6200.0, 7299.86: 8200.0}
BANK = 0.80        # niveau de la seconde rangée
SKEW = 0.010       # écart d'angle entre rangées (tour)


def main():
    x = read(ROOT / "docs/snd/eng_i4.wav")
    out, table, pos = [], [], 0
    for rpm, on, a, n in I4:
        src = x[a:a + n]
        revs = int(round(n / SR * rpm / 60))
        m = int(round(revs * 60 / RPM[rpm] * SR))
        s = stretch(src, m)
        s = s + BANK * delay(s, m / revs * (0.25 + SKEW))
        s /= s.std()
        drive = (0.75 if on else 0.36) * (0.7 + 0.5 * RPM[rpm] / 8200)
        s = np.tanh(s * drive + 0.12) - np.tanh(0.12)
        s -= s.mean()
        s *= src.std() / s.std()
        s *= min(1.0, 0.95 / np.abs(s).max())
        real = revs * 60 * SR / m
        out.append(s)
        table.append([round(real, 2), on, pos, m])
        pos += m
        o = {q: order(s, revs, q) for q in (1, 2, 3, 4, 5, 6, 8)}
        print(f"{real:8.2f} tr/min {'charge' if on else 'lever '} rms {s.std():.3f} crête {np.abs(s).max():.2f} "
              + " ".join(f"o{k}={v:.0f}" for k, v in o.items()))
        assert o[4] > max(o[1], o[2], o[3], o[5]), "l'ordre 4 doit dominer ses voisins"
    pcm = (np.concatenate(out) * 32767).round().astype("<i2")
    web = ROOT / "docs/snd/eng_f8.wav"
    with wave.open(str(web), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    shutil.copyfile(web, ROOT / "assets/sounds/eng_f8.wav")
    print("ENGT f8 =", str(table).replace(" ", ""))


if __name__ == "__main__":
    main()
