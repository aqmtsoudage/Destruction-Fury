# 4. Charte graphique

Lire pour les menus, le HUD, la charte visuelle et les choix graphiques. Pour les nouvelles arènes, voir également le module Blender correspondant.

## 4. Charte graphique

**Interface (Godot `scripts/ui/ui_theme.gd`, web en tête du `<style>` de `docs/index.html`)**
- Ton : destruction derby de campagne un samedi soir, bruyant et crasseux. Portes peintes à la bombe, numéros sur les portières, tôle larmée.
- Couleurs : fond brun très sombre `#0b0907` / `#17110c` / `#2a2017`, texte crème `#f3ead8`, texte secondaire `#efe0c2`, petits textes `#d6c5a3`, filets `#5c4934`, **un seul orange** `#ff6a13`. Mode Fury : rouge `#d8301c`. Mode Nawak : rose `#ff2fa8`.
- Polices : **Anton** pour les titres et les gros chiffres, **Barlow Condensed** pour le reste ; police de pictogrammes `assets/fonts/Symbols.ttf` en secours.
- Logo : lettres en tôle froissée, « DESTRUCTION » crème et « FURY » orange, choc dans le R (`tools/blender/logo.py` ; web `icons/logo.webp`, Godot `UiTheme.brand_logo`) ; accueil, chargement, fiches. Toujours entier, sans cadre ni plaque derrière.
- Plaque de course : titres d'écran et barre de chargement (fond noir, filet crème `#efe0bd`, vis, tirets orange ; `scripts/ui/plaque.gd`, `.plq` du web) ; `icons/plate.webp` ne sert plus qu'au marquage des arènes web.
- Lisibilité : aucun texte de menu sous 15 px (14 px pour les onglets sous 340 px de large), aucun texte coupé par « … » : il passe à la ligne ou réduit son corps. Une liste garde sa position quand on y choisit un élément.
- Téléphone debout (moins de 600 px de large) : la hauteur va aux listes et aux réglages. En-tête sur une ligne (retour, plaque, pastilles d'étapes sans libellé), véhicule 3D réduit. Les huit arènes et les réglages du match tiennent sans glisser dès 360 × 640. Contrôler avec les marges de l'iPhone (59 px en haut, 34 px en bas à 393 × 852).
- Garage en deux pages : la liste des véhicules (la même que dans Jouer), puis la décoration du véhicule choisi. « Personnaliser » depuis Véhicule ou Départ ouvre directement la décoration ; « Valider » et le retour ramènent d'où l'on vient.
- Mise en page : jeu en plein écran derrière l'interface, HUD dans les coins (zones sûres), pouce gauche pour diriger, pédales à droite, gros boutons faciles à toucher.

**Décors et nouvelles arènes** : module « Charte graphique des nouvelles maps » de `tools/blender/PROMPTS.md`. Albédo à 0,8 maximum sans éclairage cuit, matières usées ; les couleurs de sécurité (orange, jaune, rouge, blanc) sont réservées à ce qui se renverse ou se casse ; test en niveaux de gris ; un repère visible de partout par arène.

**Véhicules** : modèles d'après de vrais véhicules (cotes réelles, photos et plans cotés), sans logo ; noms en clin d'œil au vrai modèle (« Comette 611 », « Edison Speed », « Fjord Bronchite »…).
