extends Node
## 场景管理：加载布局数据、淡入淡出切换小镇 / 室内场景。

const SCENE_PATHS := {
	"town": "res://scenes/world/town.tscn",
	"office": "res://scenes/interiors/office.tscn",
	"cafe": "res://scenes/interiors/cafe.tscn",
	"apartment": "res://scenes/interiors/apartment.tscn",
	"bar": "res://scenes/interiors/bar.tscn",
}

var layout: Dictionary = {}
var current_scene_id: String = ""
var current_scene: Node = null
var switching: bool = false
var _fade_layer: CanvasLayer
var _fade_rect: ColorRect
var _loading_label: Label


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_load_layout()
	_fade_layer = CanvasLayer.new()
	_fade_layer.layer = 120
	add_child(_fade_layer)
	_fade_rect = ColorRect.new()
	_fade_rect.color = Color(0.04, 0.05, 0.1, 1.0)
	_fade_rect.anchor_right = 1.0
	_fade_rect.anchor_bottom = 1.0
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade_rect.modulate.a = 0.0
	_fade_layer.add_child(_fade_rect)
	_loading_label = Label.new()
	_loading_label.text = "LOADING…"
	_loading_label.add_theme_font_size_override("font_size", 18)
	_loading_label.add_theme_color_override("font_color", Color("91A2C6"))
	_loading_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_loading_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_loading_label.anchor_right = 1.0
	_loading_label.anchor_bottom = 1.0
	_loading_label.modulate.a = 0.0
	_fade_layer.add_child(_loading_label)


func _load_layout() -> void:
	var f := FileAccess.open("res://data/town_layout.json", FileAccess.READ)
	if f == null:
		push_error("town_layout.json 缺失")
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	if parsed is Dictionary:
		layout = parsed


func scene_data(scene_id: String) -> Dictionary:
	if layout.has("scenes") and layout["scenes"].has(scene_id):
		return layout["scenes"][scene_id]
	return {}


func scene_name(scene_id: String) -> String:
	return str(scene_data(scene_id).get("name", scene_id))


func scene_size(scene_id: String) -> Vector2:
	var s: Array = scene_data(scene_id).get("size", [1280, 720])
	return Vector2(float(s[0]), float(s[1]))


func spot_pos(scene_id: String, spot_id: String) -> Vector2:
	for sp in scene_data(scene_id).get("spots", []):
		if str(sp.get("id", "")) == spot_id:
			var p: Array = sp.get("pos", [0, 0])
			return Vector2(float(p[0]), float(p[1]))
	return Vector2.ZERO


func door_targeting(scene_id: String, target_scene: String) -> Dictionary:
	for d in scene_data(scene_id).get("doors", []):
		if str(d.get("target_scene", "")) == target_scene:
			return d
	return {}


func change_scene(scene_id: String, spawn_spot: String = "", instant: bool = false) -> void:
	if switching or not SCENE_PATHS.has(scene_id):
		return
	switching = true
	if not instant:
		await _fade_to(1.0, 0.22)
	var main := get_tree().current_scene
	if main == null:
		switching = false
		return
	var layer := main.get_node_or_null("WorldLayer")
	if layer == null:
		switching = false
		return
	if current_scene != null and is_instance_valid(current_scene):
		current_scene.queue_free()
		await get_tree().process_frame
	var packed: PackedScene = load(SCENE_PATHS[scene_id])
	if packed == null:
		push_error("场景缺失: " + scene_id)
		switching = false
		return
	var inst := packed.instantiate()
	if inst.has_method("configure"):
		inst.call("configure", scene_id, spawn_spot)
	layer.add_child(inst)
	current_scene = inst
	current_scene_id = scene_id
	EventBus.scene_changed.emit(scene_id)
	AudioManager.play_scene(scene_id)
	await get_tree().process_frame
	if not instant:
		await _fade_to(0.0, 0.28)
	switching = false


func _fade_to(alpha: float, duration: float) -> void:
	_loading_label.modulate.a = alpha if alpha > 0.5 else 0.0
	var tw := create_tween()
	tw.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	tw.tween_property(_fade_rect, "modulate:a", alpha, duration)
	await tw.finished


func quick_fade_out() -> void:
	var tw := create_tween()
	tw.tween_property(_fade_rect, "modulate:a", 1.0, 0.25)
	await tw.finished


func quick_fade_in() -> void:
	_loading_label.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(_fade_rect, "modulate:a", 0.0, 0.3)
	await tw.finished
