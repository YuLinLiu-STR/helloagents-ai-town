extends Node2D
## NPC 表现层：位置插值、行走/待机动画、名字、情绪、头顶气泡与点击检测。

signal clicked(npc_id: String, double_click: bool)

var world_scene: Node
var _in_contact := false
var _bump_cooldown := 0.0
var _reaction := 0.0
var _reaction_length := 0.32
var _bump_index := 0
var _bump_speech := false

# 本地擦碰不写入居民记忆，也不打断服务端的对话事件。
const BUMP_LINES := {
	"zero": ["哎，注意看路呀！", "差点把思路撞没了…"],
	"rain": ["小心，画稿要掉啦！", "慢点，借过一下。"],
	"chen": ["当心脚下。", "别急，路还长呢。"],
	"summer": ["哎呀，咖啡差点洒了！", "慢点走，小心烫！"],
	"m07": ["检测到碰撞。请绕行。", "请保持安全距离。"],
	"echo": ["哎，慢半拍！", "差点跟丢节奏了。"],
	"pixel": ["喵？！", "喵呜…"],
}

var npc_id: String = ""
var character: Dictionary = {}
var is_cat: bool = false
var theme_color: Color = Color("00F5FF")
var server_pos: Vector2 = Vector2.ZERO
var standing_offset := Vector2.ZERO
var facing: String = "down"
var action: String = "idle"
var action_label: String = "发呆"
var emotion: String = "neutral"

var sprite: AnimatedSprite2D
var name_label: Label
var action_tag: Label
var bubble: PanelContainer
var bubble_label: Label
var click_area: Area2D
var _speech_timer: float = 0.0
var _click_stamp: float = 0.0
var _moving: bool = false

const MOVE_SPEED := 34.0
const EMOTION_ICON_COLORS := {
	"happy": Color("FFD166"), "excited": Color("FF4FA3"), "tired": Color("91A2C6"), "focused": Color("00F5FF"),
	"curious": Color("65F7AD"), "stressed": Color("FF647C"), "sleepy": Color("A66CFF"), "sad": Color("6C8CFF"),
	"angry": Color("FF647C"), "calm": Color("65F7AD"), "neutral": Color("91A2C6"),
}


func setup(p_npc_id: String, p_character: Dictionary, state: Dictionary) -> void:
	npc_id = p_npc_id
	character = p_character
	is_cat = bool(character.get("is_cat", npc_id == "pixel"))
	theme_color = Color(str(character.get("theme_color", "#00F5FF")))
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

	# 精灵
	sprite = AnimatedSprite2D.new()
	sprite.name = "AnimatedSprite2D"
	sprite.centered = true
	sprite.position = Vector2(0, -24)
	var sheet_path := "res://assets/characters/%s.png" % npc_id
	if ResourceLoader.exists(sheet_path):
		sprite.sprite_frames = SheetAnim.build_frames(load(sheet_path))
		facing = str(state.get("facing", "down"))
		if not facing in SheetAnim.DIRS:
			facing = "down"
		sprite.play("idle_%s" % facing)
	add_child(sprite)

	# 名字
	name_label = Label.new()
	name_label.name = "NameLabel"
	name_label.text = str(character.get("name", npc_id))
	name_label.add_theme_font_size_override("font_size", 12)
	name_label.add_theme_color_override("font_color", theme_color.lightened(0.25))
	name_label.add_theme_color_override("font_outline_color", Color(0.03, 0.04, 0.09, 0.95))
	name_label.add_theme_constant_override("outline_size", 4)
	name_label.position = Vector2(-20, -70)
	add_child(name_label)

	# 观察模式下的行为标签
	action_tag = Label.new()
	action_tag.name = "ActionTag"
	action_tag.text = ""
	action_tag.add_theme_font_size_override("font_size", 10)
	action_tag.add_theme_color_override("font_color", Color("E4ECFF"))
	action_tag.add_theme_color_override("font_outline_color", Color(0.03, 0.04, 0.09, 0.95))
	action_tag.add_theme_constant_override("outline_size", 4)
	action_tag.position = Vector2(-24, -56)
	action_tag.visible = false
	add_child(action_tag)

	# 气泡
	bubble = PanelContainer.new()
	bubble.name = "SpeechBubble"
	bubble.z_index = 4
	bubble.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sb := UIKit.stylebox(Color(0.06, 0.08, 0.16, 0.95), theme_color, 6, 2, 6)
	bubble.add_theme_stylebox_override("panel", sb)
	bubble_label = Label.new()
	bubble_label.add_theme_font_size_override("font_size", 12)
	bubble_label.add_theme_color_override("font_color", Color("E4ECFF"))
	bubble_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	bubble_label.custom_minimum_size = Vector2(130, 0)
	bubble_label.max_lines_visible = 4
	bubble.add_child(bubble_label)
	bubble.visible = false
	add_child(bubble)

	# 点击区域（观察模式选中 NPC）
	click_area = Area2D.new()
	click_area.name = "ClickArea"
	click_area.input_pickable = true
	click_area.collision_layer = 2
	click_area.collision_mask = 0
	click_area.position = Vector2(0, -22)
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(34, 52)
	shape.shape = rect
	click_area.add_child(shape)
	click_area.input_event.connect(_on_click_area_input)
	add_child(click_area)

	apply_action(state)
	var pos_data: Variant = state.get("position", null)
	if pos_data is Dictionary:
		server_pos = Vector2(float(pos_data.get("x", 0.0)), float(pos_data.get("y", 0.0)))
	position = server_pos
	if state.has("emotion"):
		set_emotion(str(state["emotion"]))


func apply_action(data: Dictionary) -> void:
	if data.has("action"):
		action = str(data["action"])
	action_label = str(data.get("action_label", UIKit.action_label(action)))
	if data.has("emotion"):
		set_emotion(str(data["emotion"]))
	if data.has("facing"):
		var f := str(data["facing"])
		if f in SheetAnim.DIRS:
			facing = f
	if data.has("position") and data["position"] is Dictionary:
		var pd: Dictionary = data["position"]
		set_server_position(Vector2(float(pd.get("x", server_pos.x)), float(pd.get("y", server_pos.y))), "")
	action_tag.text = action_label
	action_tag.visible = GameManager.mode == "observe" and action not in ["idle", "walk"]
	# 说话时轻微弹跳
	if action == "talk" and sprite != null:
		sprite.position.y = -26


func set_emotion(new_emotion: String) -> void:
	emotion = new_emotion
	if name_label != null:
		var col: Color = EMOTION_ICON_COLORS.get(emotion, Color("91A2C6"))
		name_label.add_theme_color_override("font_color", theme_color.lightened(0.25))


func set_server_position(pos: Vector2, p_facing: String) -> void:
	server_pos = pos
	if p_facing != "" and p_facing in SheetAnim.DIRS:
		facing = p_facing
	if position.distance_to(server_pos) > 180.0:
		position = server_pos


func show_speech(text: String, duration: float = 3.2) -> void:
	if text == "":
		return
	_bump_speech = false
	bubble_label.text = text
	bubble.visible = true
	bubble.reset_size()
	_speech_timer = duration


func _on_click_area_input(_viewport: Node, event: InputEvent, _shape_idx: int) -> void:
	if GameManager.mode != "observe":
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var now := Time.get_ticks_msec() / 1000.0
		var is_double := (now - _click_stamp) < 0.38
		_click_stamp = now
		clicked.emit(npc_id, is_double)


func contact_radius() -> Vector2:
	return Vector2(17, 11) if is_cat else Vector2(20, 14)


func _turn(dir: Vector2) -> void:
	if absf(dir.x) > absf(dir.y):
		facing = "right" if dir.x > 0 else "left"
	elif not dir.is_zero_approx():
		facing = "down" if dir.y > 0 else "up"


func face_player() -> void:
	_turn(world_scene.player.position - position)
	if _bump_speech:
		bubble.visible = false
		_speech_timer = 0.0
		_bump_speech = false


func react_to_bump(sprint: bool) -> void:
	if _in_contact:
		return
	_in_contact = true
	if _bump_cooldown > 0.0 or _speech_timer > 0.0 or action == "sleep":
		return
	_bump_cooldown = 3.5
	_reaction_length = 0.4 if sprint else 0.28
	_reaction = _reaction_length
	_turn(world_scene.player.position - position)
	var lines: Array = BUMP_LINES.get(npc_id, ["注意看路呀！"])
	show_speech(lines[_bump_index % lines.size()], 1.85)
	_bump_speech = true
	_bump_index += 1


# 仅调整本地插值路径，绕过玩家后继续追随服务端坐标。
func _avoid_player(dest: Vector2, step: float) -> Vector2:
	var center: Vector2 = world_scene.player.position
	var radius := contact_radius()
	var rel := (dest - center) / radius
	if rel.length_squared() >= 1.0:
		return dest
	var normal := ((position - center) / radius).normalized()
	if normal == Vector2.ZERO:
		normal = Vector2.RIGHT
	var target := (server_pos + standing_offset - center) / radius
	if target.length_squared() >= 1.0 and target.dot(normal) < 0.98:
		var side := 1.0 if normal.cross(target) >= 0.0 else -1.0
		var angle := side * minf(step / (normal.orthogonal() * radius).length(), 0.35)
		var around := center + normal.rotated(angle) * radius
		if world_scene.can_walk(around):
			return around
	if rel.is_zero_approx() or rel.dot(normal) < 0.0:
		rel = normal
	var edge := center + rel.normalized() * radius
	return edge if world_scene.can_walk(edge) else position


func _process(delta: float) -> void:
	if sprite == null:
		return
	_bump_cooldown = maxf(_bump_cooldown - delta, 0.0)
	_reaction = maxf(_reaction - delta, 0.0)
	var local := GameManager.mode == "play" and world_scene != null
	var talking := false
	if local:
		var offset: Vector2 = world_scene.player.position - position
		if (offset / contact_radius()).length() > 1.32:
			_in_contact = false
		talking = GameManager.dialogue_open and GameManager.dialogue_partner == npc_id and offset.length() < 60.0
		if talking or _reaction > 0.0:
			_turn(offset)
	var before := position
	var goal := server_pos + standing_offset
	var dist := position.distance_to(goal)
	if _reaction <= 0.0 and not talking:
		var step := maxf(MOVE_SPEED, dist * 3.2) * delta
		var dest := position.move_toward(goal, step) if dist > 0.6 else position
		position = _avoid_player(dest, step) if local else dest
	_moving = before.distance_squared_to(position) > 0.0001
	if _moving:
		_turn(position - before)

	var kind := "walk" if _moving else "idle"
	sprite.flip_h = facing == "left"
	var anim := "%s_%s" % [kind, "right" if sprite.flip_h else facing]
	if sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)
	if _reaction > 0.0:
		var progress := 1.0 - _reaction / _reaction_length
		var lift := sin(minf(progress * 1.5, 1.0) * PI)
		sprite.position.y = -24.0 - roundf(8.0 * _reaction_length * lift)
	elif action == "talk":
		sprite.position.y = -24.0 + sin(Time.get_ticks_msec() / 160.0) * 1.5
	elif action == "sleep":
		sprite.position.y = -24.0 + (1.0 if int(Time.get_ticks_msec() / 700) % 2 == 0 else 0.0)
	else:
		sprite.position.y = -24.0

	# 标签居中
	if name_label != null:
		name_label.position = Vector2(-name_label.size.x * 0.5, -72)
		action_tag.position = Vector2(-action_tag.size.x * 0.5, -57)
		action_tag.visible = GameManager.mode == "observe" and action not in ["idle", "walk"] and _speech_timer <= 0.0
	if bubble.visible:
		bubble.position = Vector2(-bubble.size.x * 0.5, -88 - bubble.size.y)
		_speech_timer -= delta
		if _speech_timer <= 0.0:
			bubble.visible = false
