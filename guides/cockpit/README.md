# Cockpit · prises de volant

[Planche des huit véhicules](prises.jpg) · [Vidéo Web](volant.mp4) · [Capture Godot xHigh](godot-xhigh.jpg)

Sur la Golf, l'avant-bras traversait le centre du pare-brise en butée. La prise haute s'arrête maintenant sur le côté du volant. Pendant les reprises, l'autre main peut laisser glisser la jante en fin de course. Les doigts se déplient ensemble via une cible Blender. Le mouvement est piloté par la trajectoire de la main, sans simulation de contact indépendante de chaque phalange.

La planche juxtapose les vues cockpit en partie au Stade avant et après, recadrées sur le bas du pare-brise. La caméra suit successivement la Golf GTI, la Jaguar Type E (conduite à droite), la BMW M3 E30, la Rocheuse, le Bricoleur, la Benne, le Rapace et la Puce. Les adversaires jouent réellement. Le braquage et le décor peuvent donc différer d'une colonne à l'autre. Le HUD indique la vitesse du joueur. La vidéo montre la Golf du joueur sur une séquence continue de 4,2 s avec des commandes clavier automatisées. Les 84 images à 20 i/s sont extraites à pas fixe, sans son. La cadence d'encodage ne mesure pas les performances.

## Contrôles fonctionnels

- Pilote Web et Godot sur ces huit modèles, Low, Standard, High et xHigh. Zéro écart de tenue ou de visibilité. Respectivement 0, 2, 2 et 8 pilotes extérieurs modélisés, les autres rendus sur le vitrage.
- Butées, changement de signe instantané, alternances rapides, freinage et retour au centre à 15, 30, 60 et 120 Hz. Les bancs vérifient la présence d'une main en prise, les deux ouvertures, les longueurs de 32 et 29 cm, les raccords et la continuité. En plus, à 120 Hz, le banc Web applique la déformation et la matrice du gant à ses sommets pour contrôler la section de la jante. La compression admise du cuir est de 2,5 mm. Les branches et les triangles entre sommets ne sont pas inclus dans ce test.
- Godot 4.7.2, Compatibility, Mesa llvmpipe. Rendus en partie sur g1 en Low et e3 en xHigh. Après un premier import à froid interrompu, les contrôles ont utilisé une copie avec les textures en compression sans perte à leurs dimensions d'origine. Le deuxième import et les tests finaux ne signalent aucune erreur de script.

Pour reproduire, utiliser le même Chromium, Three.js r128 local et le même ordinateur pour les deux révisions. Pour la référence, lancer le banc de la branche avec `DOCS` pointant sur le dossier Web de `b1a1e34`.

```sh
ids=g1,o1,e3,jp,u2,dp,x3,ht
godot --headless --path . --import
godot --headless --path . --script tools/regression/cockpit_hands.gd
for q in 0 1 2 3; do
  godot --headless --path . --script tools/regression/pilote.gd -- q=$q ids=$ids
  node tools/regression/pilote_web.js q=$q ids=$ids hands=1 three="$THREE_JS" browser="$BROWSER"
done
MOB=1 LARGEUR=960 ANGLE_GL=1 node tools/regression/realisme_web.js 0 0 /tmp/volant mains 72
```

## Mesure Web en match

Chromium 156 sous Linux, ANGLE OpenGL sur Mesa llvmpipe, deux CPU virtuels. Profil téléphone simulé, Low, fenêtre 960 × 540, tampon 576 × 324 dans les deux cas, résolution automatique désactivée. Stade, jour, Classique, graine 4242, Golf en vue intérieure avec sept adversaires. Accélération, braquage à droite puis inversion. Après 18 images de préparation, le banc relève 72 intervalles et attend une lecture d'un pixel à chaque image pour synchroniser le rendu. Le tas JavaScript est relevé après collecte, hors mémoire native et GPU. Les dessins sont ceux de la scène avant le post-traitement.

| Version | Médiane | p95 | Tas JS | Dessins médians | Dessins p95 | Programmes |
|---|---:|---:|---:|---:|---:|---:|
| b1a1e34 | 116,6 ms | 215,5 ms | 169 Mio | 191 | 204 | 62 |
| Prises alternées | 113,9 ms | 185,6 ms | 165 Mio | 188 | 203 | 63 |

[Les 72 paires de relevés](mesures.csv). Médiane des deux valeurs centrales, p95 au rang 69. Aucune erreur de console relevée par le banc. Chaque gant conserve une surface et le kit ajoute 111 180 octets. L'ouverture utilise un programme de rendu supplémentaire. Le cockpit reste préchargé. Hors vue intérieure, la boucle ne met pas à jour les bras et les gants sont invisibles.

Les écarts ne prouvent pas un gain de vitesse. Sur un passage antérieur avec la première courbe de retrait, la médiane passait de 115,7 à 113,7 ms mais le p95 de 178,0 à 196,7 ms, le tas de 178 à 185 Mio et les dessins médians de 187 à 192. Les véhicules visibles et la mémoire du chargement en arrière-plan varient. Il reste à comparer en conditions identiques sur iPhone, en particulier après une relance et en passant plusieurs fois d'une vue à l'autre. Aucun appareil Apple ni GPU physique n'a été testé.
