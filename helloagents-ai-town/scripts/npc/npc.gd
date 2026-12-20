extends Node2D
## NPC 表现层：位置插值、行走/待机动画、名字、情绪、头顶气泡与点击检测。

signal clicked(npc_id: String, double_click: bool)

var npc_id: String = ""
var character: Dictionary = {}
var is_cat: bool = false
var theme_color: Color = Color("00F5FF")
var server_pos: Vector2 = Vector2.ZERO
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
	is_cat = bool(character.get("is_cat", false))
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


func _process(delta: float) -> void:
	if sprite == null:
		return
	# 位置插值（服务端每秒推进，客户端平滑追随）
	var dist := position.distance_to(server_pos)
	if dist > 0.6:
		var step := maxf(MOVE_SPEED * delta, dist * 3.2 * delta)
		var before := position
		position = position.move_toward(server_pos, step)
		_moving = true
		if facing == "" or dist > 4.0:
			var dv := server_pos - before
			if absf(dv.x) > absf(dv.y) and absf(dv.x) > 0.05:
				facing = "right" if dv.x > 0.0 else "left"
			elif absf(dv.y) > 0.05 and dist < 40.0:
				pass
	else:
		_moving = false

	var kind := "walk" if _moving else "idle"
	var anim := "%s_%s" % [kind, facing]
	if sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)
	if action == "talk":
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
