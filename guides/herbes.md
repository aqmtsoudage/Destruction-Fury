# Banque d'herbes et semoir

Herbes et plantes à semer n'importe où, dans n'importe quelle arène, identiques sur le web et dans Godot. Une arène sans zone ne charge rien. Arène utilisatrice : Pacific Fury (oyats, herbe haute sèche, pelouse ; `tools/cote_herbes.py`).

| N° | Vignette | Nom (`clé`) | Hauteur | Densité conseillée | Arènes qui lui vont | Triangles Low / Standard / High / xHigh / loin | Source et licence |
|---|---|---|---|---|---|---|---|
| 1 | ![](herbes/01.webp) | Oyats (`oyats`) | 0,8 à 1,1 m | 1,4 pied/m² | Pacific Fury, Dôme | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 2 | ![](herbes/02.webp) | Herbe haute verte (`herbe_haute`) | 0,7 à 0,95 m | 4 pieds/m² | Clairière, Bois, Champ de maïs | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 3 | ![](herbes/03.webp) | Herbe haute sèche (`herbe_seche`) | 0,65 à 0,95 m | 4 pieds/m² | Champ de maïs, Casse auto, Dôme, Pacific Fury | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 4 | ![](herbes/04.webp) | Pelouse courte, trèfle (`pelouse`) | 0,15 à 0,2 m | 14 pieds/m², sans trouées | Stade, Clairière, Parking, City | 2 / 6 / 10 / 16 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 5 | ![](herbes/05.webp) | Maïs vert (`mais`) | 1,7 à 2,45 m | 2,5 pieds/m² | Champ de maïs, Clairière | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 6 | ![](herbes/06.webp) | Maïs sec, une variante sur quatre en chaume coupé (`mais_sec`) | 1,95 à 2,45 m ; chaume 0,35 m | 2,5 pieds/m² | Champ de maïs, Casse auto | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 7 | ![](herbes/07.webp) | Blé mûr (`ble`) | 0,85 à 1 m | 10 pieds/m² | Champ de maïs, Clairière | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 8 | ![](herbes/08.webp) | Coquelicots (`coquelicots`) | 0,5 à 0,65 m | 5 pieds/m² | Clairière, Champ de maïs, Bois, abords du Stade | 6 / 16 / 40 / 80 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 9 | ![](herbes/09.webp) | Marguerites, bleuets, boutons d’or (`fleurs_champs`) | 0,4 à 0,55 m | 5 pieds/m² | Clairière, Bois, Champ de maïs, Alaska | 6 / 16 / 40 / 80 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 10 | ![](herbes/10.webp) | Roseaux (`roseaux`) | 1,35 à 1,95 m | 3 pieds/m² | Mare du Champ de maïs, rivière des Bois | 6 / 16 / 40 / 76 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 11 | ![](herbes/11.webp) | Fougères (`fougeres`) | 0,5 à 0,7 m | 1,6 pied/m² | Bois, Volcan, Alaska | 6 / 16 / 40 / 78 / 4 | Calculés, `blend_herbes.py` ; aucun scan |
| 12 | ![](herbes/12.webp) | Chardon, ortie, pissenlit (`mauvaises_herbes`) | 0,3 à 0,4 m | 3 pieds/m² | Parking, City, Skatepark, Casse auto (`goudron=True`) | 2 / 6 / 10 / 16 / 4 | Calculés, `blend_herbes.py` ; aucun scan |

Chaque plante a quatre variantes. Au-delà de 40 cm, une plante suit le budget des plantes hautes et se couche au passage des voitures, jusqu'au match suivant. Aucune collision, aucun effet sur la conduite.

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
- **Drapeaux d'un plant** : 1 peut cacher une voiture, 2 accepte le goudron, 4 hauteur fournie par le semis en centimètres (décor hors de l'aire ou pente raide), 8 accepte la pente. Forme `lieux` : plants calculés par un script d'arène.
- **Usure de la pelouse** : elle s'écrase et jaunit en trois paliers sous les roues, comme les touffes du Stade et de la Clairière (`user` dans `HERBES`, `use_on` dans le shader Godot).
- **Matière** : `HERBES` (web) et `shaders/herbes.gdshader`. Pied à la couleur du sol peint, sol assombri dessous, vent par rafales, contre-jour, bords lissés par le MSAA.
- **Distance** : carrés sautés hors du champ, 4 triangles au loin, densité réduite de 35 à 100 m (loi de `tuftOrd`).
- **Atlas commun** : 2K sur ordinateur en High et xHigh, 1K sur téléphone et en Standard, 512 en Low. Téléphone : maillage Standard au plus. Albédo sombre (`ALBEDO` de `post_herbes.py`) : le soleil du jeu éclaircit beaucoup.

## Ajouter une plante

    OUT=<dossier> SPP=32 python3 tools/blender/blend_herbes.py      # une seule plante : « -- clé » ; bpy : tuiles de couleur, sans lumière
    python3 tools/blender/post_herbes.py <dossier>                  # atlas, .glb, herbes.json ; arrêt si un budget est dépassé

Une entrée dans `TUILES`, `TRANS`, `ALBEDO` et `FABRIQUES` de `post_herbes.py`, sa fiche dans `PLANTES`, puis une ligne dans le tableau ci-dessus. `herbes.json` met la plante dans l'[éditeur de plan](editeur.md) : elle y marque un endroit ; c'est une zone de `ZONES` qui la sème.

## Contrôles

    THREE_JS=/chemin/three.min.js node tools/regression/herbes_web.js places|vues|passe|temps|vide <arène> <qualité> <préfixe>
    godot … --script tools/regression/herbes.gd -- places|vues|passe <arène> <qualité> <préfixe> <dossier des semis>
    python3 tools/regression/herbes_compare.py <préfixe>            # mêmes plants dans les deux jeux
