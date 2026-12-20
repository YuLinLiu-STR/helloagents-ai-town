extends WorldScene
## 室内场景（办公室 / 咖啡厅 / 公寓 / 酒吧），由场景根节点导出 scene_id 区分。

@export var interior_id: String = "office"


func _ready() -> void:
	if scene_id == "" or scene_id == "town":
		scene_id = interior_id
	super._ready()
