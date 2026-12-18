# Animations du décor

Lire [le bloc commun](commun.md) si la tâche utilise Blender. Choisir uniquement les modules correspondant à la mission. Les règles et les références d'origine sont conservées.

## Module Animations

```
Cible : animations du décor : public (crowd.png, MultiMesh), drapeaux, sapins qui se balancent, feu et fumée (fx.png), confettis.
Pourquoi : dans le jeu, ces animations sont faites par des shaders et des atlas en planches d'images (flipbook), pas par des armatures. Blender doit donc précalculer des planches d'images qui bouclent.
Attendu : boucles sans saut visible (même première et dernière image), mouvements décalés d'un spectateur ou d'un drapeau à l'autre, fumée et feu avec un vrai volume (rendu volumétrique Cycles) mais un alpha propre.
Cycles : Animated Seed (le bruit change d'une image à l'autre, donc il se voit moins), Persistent Data (rendu des images suivantes plus rapide), Motion Blur seulement si le shader du jeu n'en ajoute pas déjà.
Vérification : montre-moi une boucle complète en GIF.
```
