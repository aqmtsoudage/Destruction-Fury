extends SceneTree
## Fiches des véhicules pour Godot : convertit docs/fiches/*.webp (fabriquées par tools/blender/fiches.py) en
## textures assets/ui/fiches/*.res, compressées en WebP avec perte (l'import standard des .webp, sans perte,
## serait environ cinq fois plus lourd).
## Usage (à la racine du projet) : godot --headless --path . -s tools/gen_fiches.gd [-- g1 p9…]
## (sans liste : tous les véhicules)

const SRC := "res://docs/fiches/"
const OUT := "res://assets/ui/fiches/"


func _initialize() -> void:
	var ids := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	for f in DirAccess.get_files_at(ProjectSettings.globalize_path(SRC)):
		if f.get_extension() != "webp" or (not ids.is_empty() and not ids.has(f.left(2))):
			continue
		var img := Image.load_from_file(ProjectSettings.globalize_path(SRC + f))
		img.generate_mipmaps()
		var tex := PortableCompressedTexture2D.new()
		tex.keep_compressed_buffer = true      # sans quoi le fichier enregistré est vide
		tex.create_from_image(img, PortableCompressedTexture2D.COMPRESSION_MODE_LOSSY, false, 0.72)
		var err := ResourceSaver.save(tex, OUT + f.get_basename() + ".res")
		print(f, " ", error_string(err))
	quit()
