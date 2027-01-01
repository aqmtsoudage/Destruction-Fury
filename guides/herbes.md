# Banque d'herbes et semoir

Herbes et plantes à semer n'importe où, dans n'importe quelle arène, identiques sur le web et dans Godot. Une arène sans zone ne charge rien. **Aucune arène n'en utilise encore.**

| N° | Vignette | Nom (`clé`) | Hauteur | Densité conseillée | Arènes qui lui vont | Triangles Low / Standard / High / xHigh / loin | Source et licence |
|---|---|---|---|---|---|---|---|
| 1 | ![](herbes/01.webp) | Oyats (`oyats`) | 0,8 à 1,1 m | 1,4 pied/m² | Pacific Fury, Dôme | 6 / 16 / 40 / 76 / 4 | Modelés et calculés, `blend_herbes.py` ; aucun scan |
| 8 | ![](herbes/08.webp) | Coquelicots (`coquelicots`) | 0,5 à 0,65 m | 5 pieds/m² | Clairière, Champ de maïs, Bois, abords du Stade | 6 / 16 / 40 / 80 / 4 | Modelés et calculés, `blend_herbes.py` ; aucun scan |

Chaque plante a quatre variantes. Au-delà de 40 cm, une plante suit le budget des plantes hautes et se couche au passage des voitures, jusqu'au match suivant. Aucune collision, aucun effet sur la conduite.

Pas encore modelées, et refusées par le semoir : herbe haute verte (2), herbe haute sèche (3), pelouse courte (4), maïs vert (5), maïs sec (6), blé mûr (7), fleurs des champs (9), roseaux (10), fougères (11), mauvaises herbes (12). Leurs clés, densités et tailles sont déjà dans `PLANTES`.

## Semer

1. Ajoute une ligne dans `ZONES`, dans `tools/herbes_plan.py`. La clé est le numéro de l'arène : 0 Stade, 1 Clairière, 2 Skatepark, 3 Dôme, 5 Casse auto, 6 Parking, 7 City, 8 Champ de maïs, 9 Alaska, 10 Pacific Fury, 11 Bois, 12 Volcan.
2. Lance `python3 tools/herbes_plan.py`.
3. Ajoute au commit `docs/index.html` et les `plan_<arène>.bin` de `docs/herbes/` et `assets/herbes/`.

Trois exemples :

```python
ZONES = {
    # un champ de coquelicots
    1: [zone('coquelicots', ('cercle', 20, -35, 12), densite=.6, graine=7)],
    # une bande mélangée, deux tiers d'oyats, large de 5 m
    10: [zone({'oyats': .66, 'coquelicots': .34}, ('bande', -30, 20, 10, 26, 5), graine=3)],
    # un massif au contour libre, et des rangs espacés de 1,5 m
    8: [zone('coquelicots', ('polygone', [(-20, 5), (-8, 2), (-5, 14), (-18, 16)]), graine=12),
        zone('oyats', ('rangs', 30, 10, 20, 6, 1.5, 0), graine=5)],
}
```

| Forme | Valeurs (mètres, radians) |
|---|---|
| `cercle` | x, z, rayon |
| `bande` | x0, z0, x1, z1, largeur |
| `polygone` | liste de points (x, z) |
| `rangs` | x, z du centre, longueur, largeur, écart entre rangs, cap |

| Réglage | Effet |
|---|---|
| `densite` | part de la densité conseillée ; 1 par défaut |
| `taille` | multiplie la taille de tous les pieds |
| `graine` | même graine, mêmes plants au même endroit, dans les deux jeux |
| `cache=True` | les plants de 90 cm et plus peuvent cacher une voiture ; sinon ils sont éclaircis et rabaissés dans l'enceinte |
| `goudron=True` | la zone accepte le bitume et le béton (fissures, bords de mur). Indispensable au Skatepark, au Parking et à City, où tout le sol compte comme du goudron |

Le semoir refuse seul : goudron, eau, glace, roche, forte pente, objets, murs, îlots bâtis. Les plants sous une place de départ ou un objet renversable disparaissent pour le match.

## Comment ça marche

- **Semis** : calculé une fois par `herbes_plan.py` (`plan_<arène>.bin`, 10 octets par pied). Les deux jeux écartent les pieds interdits avec les mêmes règles : `interdit` dans `HERBES` (`docs/index.html`) et `Herbes.interdit` (`scripts/arena/herbes.gd`). Changer les deux ensemble.
- **Matière** : `HERBES` (web) et `shaders/herbes.gdshader`. Pied à la couleur du sol peint, sol assombri dessous, vent par rafales, contre-jour, bords lissés par le MSAA.
- **Distance** : carrés sautés hors du champ, 4 triangles au loin, densité réduite de 35 à 100 m (loi de `tuftOrd`).
- **Atlas commun** : 2K sur ordinateur en High et xHigh, 1K sur téléphone et en Standard, 512 en Low. Téléphone : maillage Standard au plus. Albédo sombre (`ALBEDO` de `post_herbes.py`) : le soleil du jeu éclaircit beaucoup.

## Ajouter une plante

    OUT=<dossier> SPP=32 python3 tools/blender/blend_herbes.py      # bpy : tuiles de couleur, sans lumière
    python3 tools/blender/post_herbes.py <dossier>                  # atlas, .glb, herbes.json ; arrêt si un budget est dépassé

Une entrée dans `TUILES`, `TRANS`, `ALBEDO` et `FABRIQUES` de `post_herbes.py`, `prete=True` dans `PLANTES`, puis une ligne dans le tableau ci-dessus. `herbes.json` met la plante dans l'[éditeur de plan](editeur.md) : elle y marque un endroit ; c'est une zone de `ZONES` qui la sème.

## Contrôles

    THREE_JS=/chemin/three.min.js node tools/regression/herbes_web.js places|vues|passe|temps|vide <arène> <qualité> <préfixe>
    godot … --script tools/regression/herbes.gd -- places|vues|passe <arène> <qualité> <préfixe> <dossier des semis>
    python3 tools/regression/herbes_compare.py <préfixe>            # mêmes plants dans les deux jeux
