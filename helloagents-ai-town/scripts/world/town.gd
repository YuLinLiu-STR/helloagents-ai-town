extends WorldScene
## 小镇主街场景。


func _ready() -> void:
	if scene_id == "" or scene_id != "town":
		scene_id = "town"
	super._ready()
