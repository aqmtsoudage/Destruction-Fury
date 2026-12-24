// Arène Alaska : lumière ajoutée à l'image (blend_add) à partir d'une couleur affichée — halos, lampes, flocons.
// Le noir affiché vaut une petite lumière (df_untonemap(0) > 0). Là où l'image est convertie après le mélange (rendus
// Mobile et Forward+ ; Compatibilité quand la 3D passe par un tampon intermédiaire : résolution 3D réduite, vue
// aérienne), il faut la retrancher, sinon chaque carré s'ajoute en entier et dessine son contour. En Compatibilité à
// pleine résolution, chaque fragment est converti avant le mélange, comme dans le jeu web : rien à retrancher.
// Le script (alaska_decor.gd) règle « post » à chaque image selon l'échelle 3D de la vue.
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform float post = 0.0;
#else
const float post = 1.0;
#endif

vec3 ak_ajout(vec3 d, float e) {
	return max(df_untonemap(d, e) - post * df_untonemap(vec3(0.0), e), vec3(0.0));
}
