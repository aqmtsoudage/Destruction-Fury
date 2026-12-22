"""Planche : pour chaque voiture, une ligne par choc, Godot | web.
python3 tools/damage_test/sheet.py <dossier_godot> <dossier_web> <sortie_prefixe> [ids] """
import sys, glob, os
from PIL import Image, ImageDraw
g, w, out = sys.argv[1:4]
ids = (sys.argv[4] if len(sys.argv) > 4 else 'ht,cy,jp').split(',')
SH = ['avant', 'arriere', 'cote', 'coin', 'tonneau', 'gros']
for i in ids:
    sheet = Image.new('RGB', (2 * 480, 300 * len(SH)), 'white')
    d = ImageDraw.Draw(sheet)
    for n, s in enumerate(SH):
        for c, (dr, pre) in enumerate([(g, ''), (w, 'web_')]):
            f = glob.glob(f'{dr}/{pre}{i}_q0_{n}_{s}.png')
            if not f: continue
            im = Image.open(f[0]).convert('RGB').resize((480, 300))
            sheet.paste(im, (c * 480, n * 300))
            d.text((6 + c * 480, 4 + n * 300), f"{'Godot' if c == 0 else 'web'} {i} {s}", fill=(255, 255, 0))
    sheet.save(f'{out}_{i}.jpg', quality=85)
