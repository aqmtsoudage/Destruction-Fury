#!/usr/bin/env python3
"""Famille sonore « v12 » (moteurs à douze cylindres), tirée de l'enregistrement six cylindres du jeu.

Rôle : un V12 ouvert à 60 degrés est fait de deux six-en-ligne dont les allumages sont décalés de
60 degrés de vilebrequin. Chaque morceau d'eng_i6.wav boucle sur un nombre entier de tours : il est
additionné à lui-même, retardé d'un sixième de tour. L'ordre 3 (six cylindres) s'efface, l'ordre 6
(douze cylindres, six allumages par tour) ressort. Une saturation douce rend les harmoniques 12, 18
et 24 que l'enregistrement perd à haut régime. C'est une approximation, pas un enregistrement de V12.

Usage : python3 tools/sounds/gen_v12.py
Sorties : docs/snd/eng_v12.wav, assets/sounds/eng_v12.wav (identiques) et, à l'écran, la table ENGT
à reporter dans docs/index.html et scripts/core/sound.gd, puis le contrôle des ordres moteur.
Dépendance : numpy.
"""
import shutil
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SR = 22050
# Morceaux d'eng_i6.wav (ENGT) : régime, pleine charge (1) ou lever de pied (0), début, longueur.
I6 = [(800.0, 1, 0, 19845), (1800.0, 1, 19845, 20580), (3000.0, 1, 40425, 19404), (4300.04, 1, 59829, 19691),
      (5700.02, 1, 79520, 19961), (800.0, 0, 99481, 19845), (1800.0, 0, 119326, 20580), (3000.0, 0, 139906, 19404),
      (4300.04, 0, 159310, 19691), (5700.02, 0, 179001, 19961)]
# Régimes visés : la plage utile du V12 monte plus haut que celle du six cylindres.
RPM = {800.0: 850.0, 1800.0: 2000.0, 3000.0: 3500.0, 4300.04: 5200.0, 5700.02: 7000.0}
BANK = 0.86        # niveau de la seconde rangée : deux échappements jamais tout à fait égaux
SKEW = 0.012       # écart d'angle entre rangées (tour) : laisse un peu d'ordre 3, sans quoi le son est lisse


def read(path):
    with wave.open(str(path)) as w:
        assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def stretch(s, n):
    """Rééchantillonnage circulaire de s sur n points (la boucle reste exacte)."""
    f = np.fft.rfft(s)
    g = np.zeros(n // 2 + 1, complex)
    k = min(len(f), len(g))
    g[:k] = f[:k]
    return np.fft.irfft(g, n) * n / len(s)


def delay(s, d):
    """Retard circulaire de d échantillons, non entier permis."""
    k = np.arange(len(s) // 2 + 1)
    return np.fft.irfft(np.fft.rfft(s) * np.exp(-2j * np.pi * k * d / len(s)), len(s))


def order(s, revs, o):
    f = np.abs(np.fft.rfft(s)) / len(s) * 2
    return 20 * np.log10(f[int(round(o * revs))] + 1e-9)


def main():
    x = read(ROOT / "docs/snd/eng_i6.wav")
    out, table, pos = [], [], 0
    for rpm, on, a, n in I6:
        src = x[a:a + n]
        revs = int(round(n / SR * rpm / 60))
        m = int(round(revs * 60 / RPM[rpm] * SR))
        s = stretch(src, m)
        rev = m / revs
        s = s + BANK * delay(s, rev * (1 / 6 + SKEW))
        s /= s.std()
        drive = (0.55 if on else 0.3) * (0.7 + 0.5 * RPM[rpm] / 7000)
        s = np.tanh(s * drive + 0.12) - np.tanh(0.12)
        s -= s.mean()
        s *= src.std() / s.std()
        s *= min(1.0, 0.95 / np.abs(s).max())
        real = revs * 60 * SR / m
        out.append(s)
        table.append([round(real, 2), on, pos, m])
        pos += m
        print(f"{real:8.2f} tr/min {'charge' if on else 'lever '} rms {s.std():.3f} crête {np.abs(s).max():.2f} "
              + " ".join(f"o{o}={order(s, revs, o):.0f}" for o in (3, 6, 9, 12, 18, 24)))
        assert order(s, revs, 6) > order(s, revs, 3) + 3, "l'ordre 6 doit dominer l'ordre 3"
    pcm = (np.concatenate(out) * 32767).round().astype("<i2")
    web = ROOT / "docs/snd/eng_v12.wav"
    with wave.open(str(web), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    shutil.copyfile(web, ROOT / "assets/sounds/eng_v12.wav")
    print("ENGT v12 =", str(table).replace(" ", ""))


if __name__ == "__main__":
    main()
