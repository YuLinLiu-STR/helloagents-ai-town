extends Camera2D
## 观察模式自由摄像机：鼠标拖动、滚轮缩放、WASD 平移、跟随 NPC。

signal manual_input()

const MIN_ZOOM := 0.8
const MAX_ZOOM := 3.4
const PAN_SPEED := 520.0

var active: bool = false
var world: Node2D = null
var scene_size: Vector2 = Vector2(2048, 1536)
var follow_node: Node2D = null
var follow_npc_id: String = ""
var zoom_level: float = 1.35
var dragging: bool = false
var _press_pos: Vector2 = Vector2.ZERO
var _drag_start: Vector2 = Vector2.ZERO
var _drag_moved: bool = false


func setup(world_scene: Node2D, size: Vector2) -> void:
	world = world_scene
	scene_size = size
	position = size * 0.5
	zoom = Vector2(zoom_level, zoom_level)
	position_smoothing_enabled = false


func set_active(value: bool) -> void:
	active = value
	if active:
		make_current()
		position = _clamp_pos(position)
		zoom = Vector2(zoom_level, zoom_level)
	else:
		dragging = false


func set_follow(node: Node2D, npc_id: String) -> void:
	follow_node = node
	follow_npc_id = npc_id


func focus_on(pos: Vector2, new_zoom: float = -1.0) -> void:
	if new_zoom > 0.0:
		zoom_level = clampf(new_zoom, MIN_ZOOM, MAX_ZOOM)
		zoom = Vector2(zoom_level, zoom_level)
	position = _clamp_pos(pos)


func _manual() -> void:
	manual_input.emit()


func _process(delta: float) -> void:
	if not active:
		return
	var pan := Vector2.ZERO
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		pan.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		pan.x += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		pan.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		pan.y += 1.0
	if pan != Vector2.ZERO:
		_manual()
		if follow_node != null:
			follow_node = null
			follow_npc_id = ""
			EventBus.follow_changed.emit("")
		position += pan.normalized() * (PAN_SPEED / zoom_level) * delta
	elif follow_node != null:
		if is_instance_valid(follow_node):
			position = position.lerp(follow_node.position, clampf(delta * 4.5, 0.0, 1.0))
		else:
			follow_node = null
	position = _clamp_pos(position)


func _clamp_pos(p: Vector2) -> Vector2:
	var view := get_viewport_rect().size / zoom_level
	var half := view * 0.5
	var out := p
	if scene_size.x <= view.x:
		out.x = scene_size.x * 0.5
	else:
		out.x = clampf(p.x, half.x, scene_size.x - half.x)
	if scene_size.y <= view.y:
		out.y = scene_size.y * 0.5
	else:
		out.y = clampf(p.y, half.y, scene_size.y - half.y)
	return out


func _unhandled_input(event: InputEvent) -> void:
	if not active:
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_apply_zoom(zoom_level * 1.12)
			_manual()
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_apply_zoom(zoom_level / 1.12)
			_manual()
		elif mb.button_index == MOUSE_BUTTON_LEFT or mb.button_index == MOUSE_BUTTON_RIGHT or mb.button_index == MOUSE_BUTTON_MIDDLE:
			if mb.pressed:
				dragging = true
				_press_pos = mb.position
				_drag_start = position
				_drag_moved = false
			else:
				dragging = false
	elif event is InputEventMouseMotion and dragging:
		var mm := event as InputEventMouseMotion
		if mm.position.distance_to(_press_pos) > 8.0:
			_drag_moved = true
		if _drag_moved:
			_manual()
			if follow_node != null:
				follow_node = null
				follow_npc_id = ""
				EventBus.follow_changed.emit("")
			position = _clamp_pos(_drag_start - (mm.position - _press_pos) / zoom_level)
	elif event is InputEventScreenTouch and event.pressed:
		_manual()


func _apply_zoom(new_zoom: float) -> void:
	zoom_level = clampf(new_zoom, MIN_ZOOM, MAX_ZOOM)
	zoom = Vector2(zoom_level, zoom_level)
	position = _clamp_pos(position)
