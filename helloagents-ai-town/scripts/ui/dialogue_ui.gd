extends Control
## AI 对话界面 NEURAL LINK：中文输入、逐字显示、快捷回复、心情与好感展示、请求去重与错误提示。

var _dim: ColorRect
var _panel: PanelContainer
var _header_status: Label
var _avatar: TextureRect
var _name_label: Label
var _job_label: Label
var _emotion_label: Label
var _relation_label: Label
var _scroll: ScrollContainer
var _messages: VBoxContainer
var _input_edit: LineEdit
var _send_btn: Button
var _quick_row: HBoxContainer
var _typing_label: Label
var _memory_tag: Label
var _source_tag: Label
var _privacy_label: Label

var _npc_id: String = ""
var _sending: bool = false
var _typing_tween: Tween
var _typing_label_node: Label
var _revision := 0


func _ready() -> void:
	UIKit.full_rect(self)
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()


func _build() -> void:
	_dim = ColorRect.new()
	_dim.color = Color(0.03, 0.04, 0.1, 0.45)
	UIKit.full_rect(_dim)
	_dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_dim)

	_panel = UIKit.panel(Color(0.065, 0.085, 0.17, 0.98), UIKit.C_CYAN, 12, 14)
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 1.0
	_panel.anchor_bottom = 1.0
	_panel.offset_left = -480.0
	_panel.offset_right = 480.0
	_panel.offset_top = -462.0
	_panel.offset_bottom = -14.0
	add_child(_panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	_panel.add_child(root)

	# 标题栏
	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 12)
	root.add_child(header)
	var title := UIKit.label("NEURAL LINK", 16, UIKit.C_CYAN)
	header.add_child(title)
	_header_status = UIKit.label("CONNECTED", 13, UIKit.C_GREEN)
	header.add_child(_header_status)
	_source_tag = UIKit.label("", 12, UIKit.C_YELLOW)
	header.add_child(_source_tag)
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(spacer)
	_memory_tag = UIKit.label("", 13, UIKit.C_GREEN)
	header.add_child(_memory_tag)
	var close_btn := UIKit.button("关闭 [Esc]", UIKit.C_TEXT2, 13, 10, 4)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	var sep := ColorRect.new()
	sep.color = Color(0.18, 0.25, 0.4, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	root.add_child(sep)

	# 主体
	var body := HBoxContainer.new()
	body.add_theme_constant_override("separation", 14)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root.add_child(body)

	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(150, 0)
	left.add_theme_constant_override("separation", 4)
	body.add_child(left)

	var avatar_frame := PanelContainer.new()
	avatar_frame.add_theme_stylebox_override("panel", UIKit.stylebox(Color("0E1428"), UIKit.C_CYAN, 8, 2, 4))
	left.add_child(avatar_frame)
	_avatar = TextureRect.new()
	_avatar.custom_minimum_size = Vector2(128, 128)
	_avatar.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_avatar.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_avatar.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	avatar_frame.add_child(_avatar)

	_name_label = UIKit.label("", 24, UIKit.C_TEXT)
	left.add_child(_name_label)
	_job_label = UIKit.label("", 13, UIKit.C_TEXT2)
	left.add_child(_job_label)
	_emotion_label = UIKit.label("", 14, UIKit.C_YELLOW)
	left.add_child(_emotion_label)
	_relation_label = UIKit.label("", 13, UIKit.C_PINK)
	_relation_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_relation_label.custom_minimum_size = Vector2(150, 0)
	left.add_child(_relation_label)

	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 6)
	body.add_child(right)

	_scroll = ScrollContainer.new()
	_scroll.custom_minimum_size = Vector2(0, 238)
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.gui_input.connect(_on_scroll_input)
	right.add_child(_scroll)

	_messages = VBoxContainer.new()
	_messages.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_messages.add_theme_constant_override("separation", 6)
	_scroll.add_child(_messages)

	var input_row := HBoxContainer.new()
	input_row.add_theme_constant_override("separation", 8)
	right.add_child(input_row)
	_input_edit = LineEdit.new()
	_input_edit.placeholder_text = "输入你想说的话……（Enter 发送）"
	_input_edit.max_length = 300
	_input_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_input_edit.custom_minimum_size = Vector2(0, 40)
	_input_edit.add_theme_font_size_override("font_size", 16)
	_input_edit.add_theme_color_override("font_color", UIKit.C_TEXT)
	_input_edit.add_theme_color_override("font_placeholder_color", Color(0.45, 0.53, 0.72, 0.9))
	_input_edit.add_theme_color_override("caret_color", UIKit.C_CYAN)
	var input_style := UIKit.stylebox(Color("0C1224"), UIKit.C_CYAN, 6, 2, 8)
	_input_edit.add_theme_stylebox_override("normal", input_style)
	var input_focus := UIKit.stylebox(Color("0E1730"), UIKit.C_PINK, 6, 2, 8)
	_input_edit.add_theme_stylebox_override("focus", input_focus)
	_input_edit.text_submitted.connect(_on_submit)
	input_row.add_child(_input_edit)
	_send_btn = UIKit.button("发送", UIKit.C_CYAN, 16, 18, 8)
	_send_btn.custom_minimum_size = Vector2(84, 40)
	_send_btn.pressed.connect(_on_send_pressed)
	input_row.add_child(_send_btn)

	var bottom_row := HBoxContainer.new()
	bottom_row.add_theme_constant_override("separation", 10)
	right.add_child(bottom_row)
	_typing_label = UIKit.label("", 14, UIKit.C_YELLOW)
	bottom_row.add_child(_typing_label)

	_quick_row = HBoxContainer.new()
	_quick_row.add_theme_constant_override("separation", 8)
	right.add_child(_quick_row)

	_privacy_label = UIKit.label("对话仅保存在你的会话中（24 小时后自动清理）· AI 生成内容可能存在错误 · Demo 模式回复由规则生成", 11, UIKit.C_TEXT2)
	root.add_child(_privacy_label)


# ---------------------------------------------------------------------------
func open(npc_id: String) -> void:
	if _sending:
		return
	_revision += 1
	_npc_id = npc_id
	GameManager.dialogue_partner = npc_id
	visible = true
	GameManager.set_dialogue_open(true)
	var ch: Dictionary = WorldState.characters.get(npc_id, {})
	var color := Color(str(ch.get("theme_color", "#00F5FF")))
	_name_label.add_theme_color_override("font_color", color)
	_avatar.texture = UIKit.texture("res://assets/portraits/%s.png" % npc_id)
	_name_label.text = str(ch.get("name", npc_id))
	_job_label.text = str(ch.get("occupation", ""))
	_emotion_label.text = "心情：" + UIKit.emotion_label(_current_emotion())
	_relation_label.text = "关系：初次见面"
	_memory_tag.text = ""
	_typing_label.text = ""
	_source_tag.text = ""
	_input_edit.text = ""
	_input_edit.editable = true
	_send_btn.disabled = false
	_clear_messages()
	_build_quick_replies(ch)
	_load_history()
	_input_edit.grab_focus()
	AudioManager.play_sfx("open")


func close() -> void:
	if not visible:
		return
	_revision += 1
	_skip_typing()
	visible = false
	_sending = false
	GameManager.dialogue_partner = ""
	GameManager.set_dialogue_open(false)
	_input_edit.release_focus()
	AudioManager.play_sfx("close")


func _current_emotion() -> String:
	if WorldState.npcs.has(_npc_id):
		return str(WorldState.npcs[_npc_id].get("emotion", "neutral"))
	return "neutral"


func _clear_messages() -> void:
	for c in _messages.get_children():
		c.queue_free()


func _build_quick_replies(ch: Dictionary) -> void:
	for c in _quick_row.get_children():
		c.queue_free()
	var replies: Array = ch.get("quick_replies", [])
	if replies.is_empty():
		replies = ["最近怎么样", "聊聊工作", "离开"]
	for r in replies:
		var text := str(r)
		var accent := UIKit.C_PINK if text == "离开" else UIKit.C_CYAN
		var b := UIKit.button(text, accent, 14, 12, 5)
		b.pressed.connect(_on_quick_reply.bind(text))
		_quick_row.add_child(b)


func _load_history() -> void:
	var revision := _revision
	var npc := _npc_id
	var res: Dictionary = await NetworkManager.api_get("/api/v1/dialogue/%s" % npc)
	if revision != _revision or not visible:
		return
	if bool(res.get("success", false)):
		var msgs: Array = res.get("data", {}).get("messages", [])
		_clear_messages()
		if msgs.is_empty():
			var ch: Dictionary = WorldState.characters.get(npc, {})
			var greeting := str(ch.get("greeting", "……"))
			if not _sending:
				_add_bubble(str(ch.get("name", npc)), greeting, false, Color(str(ch.get("theme_color", "#00F5FF"))), true)
		else:
			for m in msgs:
				var is_player := str(m.get("role", "")) == "user"
				_add_bubble("你" if is_player else WorldState.npc_name(npc), str(m.get("content", "")), is_player,
					Color("FFD166") if is_player else WorldState.npc_color(npc), false)
		_scroll_to_bottom()
	# 同步关系与情绪
	await _refresh_relationship()
	if revision != _revision:
		return
	_emotion_label.text = "心情：" + UIKit.emotion_label(_current_emotion())


func _refresh_relationship() -> void:
	var revision := _revision
	var res: Dictionary = await NetworkManager.api_get("/api/v1/relationships")
	if revision != _revision or not bool(res.get("success", false)):
		return
	var player_rels: Array = res.get("data", {}).get("player", [])
	for r in player_rels:
		if str(r.get("npc_id", "")) == _npc_id:
			_set_relation_text(r)
			return
	_relation_label.text = "关系：初次见面 · 好感 32"


func _set_relation_text(r: Dictionary) -> void:
	_relation_label.text = "关系：%s\n好感 %d · 信任 %d" % [str(r.get("level", "认识")), int(r.get("affection", 0)), int(r.get("trust", 0))]


func _on_quick_reply(text: String) -> void:
	if text == "离开" or text == "告辞":
		close()
		return
	if _sending:
		return
	_send(text)


func _on_submit(_text: String) -> void:
	_on_send_pressed()


func _on_send_pressed() -> void:
	if _sending:
		return
	var text := _input_edit.text.strip_edges()
	if text == "":
		_skip_typing()
		return
	_input_edit.text = ""
	_send(text)


func _send(text: String) -> void:
	if _sending or _npc_id == "":
		return
	if text.length() > 300:
		text = text.substr(0, 300)
	# 关闭、换人或发送后，过期的历史请求不能覆盖新消息。
	_revision += 1
	var revision := _revision
	_skip_typing()
	_sending = true
	_send_btn.disabled = true
	_input_edit.editable = false
	_memory_tag.text = ""
	_typing_label.text = "正在思考…"
	_add_bubble("你", text, true, Color("FFD166"), false)
	_scroll_to_bottom()
	var request_id: String = NetworkManager.make_request_id()
	var res: Dictionary = await NetworkManager.api_post("/api/v1/dialogue", {
		"request_id": request_id, "npc_id": _npc_id, "message": text,
	}, 36.0)
	if revision != _revision:
		return
	_typing_label.text = ""
	_sending = false
	_send_btn.disabled = false
	_input_edit.editable = true
	if not is_inside_tree() or not visible:
		return
	if bool(res.get("success", false)):
		var d: Dictionary = res.get("data", {})
		var reply := str(d.get("reply", "……"))
		_add_bubble(WorldState.npc_name(_npc_id), reply, false, WorldState.npc_color(_npc_id), true)
		if d.has("emotion"):
			if WorldState.npcs.has(_npc_id):
				WorldState.npcs[_npc_id]["emotion"] = d["emotion"]
			_emotion_label.text = "心情：" + UIKit.emotion_label(str(d["emotion"]))
		if d.has("relationship"):
			var rel: Dictionary = d["relationship"]
			_relation_label.text = "关系：%s\n好感 %d · 信任 %d" % [str(rel.get("level", "认识")), int(rel.get("affection", 0)), int(rel.get("trust", 0))]
		var src := str(d.get("source", "demo"))
		_source_tag.text = "● AI 生成" if src == "llm" else "● Demo 回复"
		_source_tag.add_theme_color_override("font_color", UIKit.C_GREEN if src == "llm" else UIKit.C_YELLOW)
		if bool(d.get("memory_saved", false)):
			_memory_tag.text = "✓ 已记住"
		if bool(d.get("degraded", false)):
			_typing_label.text = "模型暂不可用，已使用演示回复"
		AudioManager.play_sfx("talk")
	else:
		var err: Dictionary = res.get("error", {}) if res.get("error") is Dictionary else {}
		var msg := str(err.get("message", "发送失败，请稍后再试"))
		_add_system_bubble("（%s）" % msg, UIKit.C_DANGER)
		AudioManager.play_sfx("error")
	_input_edit.grab_focus()
	_scroll_to_bottom()


func _add_bubble(speaker: String, text: String, is_player: bool, color: Color, animate: bool) -> void:
	var row := HBoxContainer.new()
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.alignment = BoxContainer.ALIGNMENT_END if is_player else BoxContainer.ALIGNMENT_BEGIN
	var box := PanelContainer.new()
	var bg := Color(0.12, 0.16, 0.3, 0.95) if is_player else Color(0.1, 0.13, 0.25, 0.95)
	var border := color.darkened(0.25) if is_player else color.darkened(0.35)
	var sb := UIKit.stylebox(bg, border, 8, 2, 8)
	box.add_theme_stylebox_override("panel", sb)
	box.size_flags_horizontal = Control.SIZE_SHRINK_END if is_player else Control.SIZE_SHRINK_BEGIN
	row.add_child(box)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 2)
	box.add_child(vb)
	var who := UIKit.label(speaker, 11, color)
	who.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT if is_player else HORIZONTAL_ALIGNMENT_LEFT
	vb.add_child(who)
	var lbl := UIKit.label(text, 16, UIKit.C_TEXT)
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.custom_minimum_size = Vector2(0, 0)
	lbl.add_theme_constant_override("line_spacing", 4)
	# 限制最大宽度
	var max_w := 560.0
	var font := lbl.get_theme_font("font")
	var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	lbl.custom_minimum_size.x = clampf(ceilf(width) + 6.0, 60.0, max_w)
	vb.add_child(lbl)
	_messages.add_child(row)
	if animate:
		lbl.visible_characters = 0
		if _typing_tween != null and _typing_tween.is_valid():
			_typing_tween.kill()
		_typing_label_node = lbl
		_typing_tween = create_tween()
		_typing_tween.tween_property(lbl, "visible_characters", text.length(), clampf(text.length() * 0.028, 0.35, 2.2))


func _add_system_bubble(text: String, color: Color) -> void:
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var lbl := UIKit.label(text, 14, color)
	row.add_child(lbl)
	_messages.add_child(row)


func _on_scroll_input(event: InputEvent) -> void:
	# 点击消息区域跳过打字动画
	if event is InputEventMouseButton and event.pressed:
		_skip_typing()


func _skip_typing() -> void:
	if _typing_tween != null and _typing_tween.is_valid() and _typing_tween.is_running():
		_typing_tween.kill()
		if _typing_label_node != null and is_instance_valid(_typing_label_node):
			_typing_label_node.visible_characters = -1


func _scroll_to_bottom() -> void:
	await get_tree().process_frame
	if _scroll != null:
		_scroll.scroll_vertical = int(_scroll.get_v_scroll_bar().max_value)


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if (event as InputEventKey).keycode == KEY_ESCAPE:
			close()
			get_viewport().set_input_as_handled()
