extends Control
## 启动页：像素城市天际线视差背景、雨滴、真实资源加载进度、AI 状态。

signal action_selected(action: String)

const TitleButton := preload("res://scripts/ui/title_button.gd")
const LOAD_LIST := [
	"res://assets/tilesets/town_bg.png", "res://assets/tilesets/town_glow.png",
	"res://assets/tilesets/office_bg.png", "res://assets/tilesets/office_glow.png",
	"res://assets/tilesets/cafe_bg.png", "res://assets/tilesets/cafe_glow.png",
	"res://assets/tilesets/apartment_bg.png", "res://assets/tilesets/apartment_glow.png",
	"res://assets/tilesets/bar_bg.png", "res://assets/tilesets/bar_glow.png",
	"res://assets/characters/zero.png", "res://assets/characters/rain.png", "res://assets/characters/chen.png",
	"res://assets/characters/summer.png", "res://assets/characters/m07.png", "res://assets/characters/echo.png",
	"res://assets/characters/pixel.png", "res://assets/characters/player.png",
	"res://assets/portraits/zero.png", "res://assets/portraits/rain.png", "res://assets/portraits/chen.png",
	"res://assets/portraits/summer.png", "res://assets/portraits/m07.png", "res://assets/portraits/echo.png",
	"res://assets/portraits/pixel.png", "res://assets/portraits/player.png",
	"res://assets/effects/light_radial.png", "res://assets/effects/rain_drop.png", "res://assets/effects/spark.png",
	"res://assets/audio/bgm/bgm_town.wav", "res://assets/audio/bgm/bgm_indoor.wav",
	"res://assets/audio/bgm/bgm_cafe.wav", "res://assets/audio/bgm/bgm_bar.wav",
	"res://assets/audio/ambient/ambient_street.wav", "res://assets/audio/ambient/ambient_office.wav",
	"res://assets/audio/ambient/ambient_cafe.wav", "res://assets/audio/ambient/ambient_room.wav",
	"res://assets/audio/ambient/ambient_bar.wav",
	"res://assets/audio/sfx/sfx_click.wav", "res://assets/audio/sfx/sfx_open.wav",
	"res://assets/audio/sfx/sfx_close.wav", "res://assets/audio/sfx/sfx_talk.wav",
	"res://assets/audio/sfx/sfx_coin.wav", "res://assets/audio/sfx/sfx_error.wav",
	"res://assets/audio/sfx/sfx_step.wav",
	"res://assets/fonts/zpix.ttf",
]

var _city := preload("res://scripts/ui/title_city.gd").new()
var _entry: Tween
var _footer: VBoxContainer
var _menu: Control
var _load_row: HBoxContainer
var _play_btn: Button
var _observe_btn: Button
var _about_btn: Button
var _status_dot: Label
var _status_label: Label
var _loading_bar: ProgressBar
var _loading_label: Label
var _error_label: Label
var _about_panel: PanelContainer
var _fade: ColorRect
var _health_timer: float = 4.0
var _health_pending: bool = false
var _busy: bool = false
var _load_done: Array = []
var _all_loaded: bool = false
var _loading_ready: bool = false


func _ready() -> void:
	UIKit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_PASS
	_build_background()
	_build_menu()
	_build_about()
	_fade = ColorRect.new()
	_fade.color = Color(0.03, 0.04, 0.09, 1.0)
	UIKit.full_rect(_fade)
	_fade.modulate.a = 0.0
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade)
	_start_loading()
	_check_health()


func _build_background() -> void:
	UIKit.full_rect(_city)
	add_child(_city)


func _caption(text: String, font_size: int, color: Color) -> Label:
	var label := UIKit.label(text, font_size, color)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_color_override("font_outline_color", Color("090d28"))
	label.add_theme_constant_override("outline_size", 5)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


func _place(item: Control, width: float, height: float, y: float) -> void:
	_menu.add_child(item)
	item.set_anchors_preset(Control.PRESET_CENTER)
	item.position = Vector2((_menu.size.x - width) * 0.5, (_menu.size.y - height) * 0.5 + y)
	item.size = Vector2(width, height)


func _build_menu() -> void:
	_menu = Control.new()
	UIKit.full_rect(_menu)
	_menu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_menu)

	var halo := TextureRect.new()
	halo.texture = preload("res://assets/effects/light_radial.png")
	halo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	halo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	halo.modulate = Color(0.0, 0.78, 1.0, 0.21)
	_place(halo, 896, 306, -221)
	if not GameManager.low_performance:
		var pulse := halo.create_tween().set_loops().set_trans(Tween.TRANS_SINE)
		pulse.tween_property(halo, "modulate:a", 0.33, 2.1)
		pulse.tween_property(halo, "modulate:a", 0.21, 2.1)

	var logo := TextureRect.new()
	logo.texture = preload("res://assets/ui/title_neon.png")
	logo.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	logo.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	logo.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_place(logo, 686, 232, -215)

	var cn := _caption("霓 虹 小 镇", 44, Color("ff9cd4"))
	cn.add_theme_color_override("font_shadow_color", Color("bd1572"))
	cn.add_theme_constant_override("shadow_offset_y", 3)
	_place(cn, 300, 60, -119)
	for side in [-1, 1]:
		var line := UIKit.sep(Color("ff67b6"))
		_place(line, 82, 2, -118)
		line.position.x += side * 190
		var diamond := UIKit.sep(Color("ffd5f3"))
		_place(diamond, 8, 8, -118)
		diamond.position.x += side * 150
		diamond.pivot_offset = Vector2(4, 4)
		diamond.rotation = PI / 4.0
	_place(_caption("当每一个 NPC 都拥有自己的生活", 20, Color("d3e6ff")), 540, 32, -62)

	_play_btn = TitleButton.new(true)
	_observe_btn = TitleButton.new(false)
	_play_btn.pressed.connect(_on_button.bind("play"))
	_observe_btn.pressed.connect(_on_button.bind("observe"))
	_place(_play_btn, 346, 60, 32)
	_place(_observe_btn, 346, 60, 110)
	_about_btn = UIKit.button("项目介绍", Color("c1d6ff"), 18, 20, 6)
	_about_btn.add_theme_stylebox_override("normal", UIKit.stylebox(Color("10142bed"), Color("7484ad"), 4, 1, 6))
	_about_btn.focus_mode = Control.FOCUS_ALL
	_about_btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_about_btn.add_theme_color_override("font_focus_color", UIKit.C_CYAN)
	_about_btn.pressed.connect(_on_button.bind("about"))
	_place(_about_btn, 142, 40, 190)
	set_busy(false)

	_footer = VBoxContainer.new()
	_footer.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	_footer.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_footer.offset_left = -360
	_footer.offset_right = 360
	_footer.offset_bottom = -20
	_footer.offset_top = -52
	_footer.alignment = BoxContainer.ALIGNMENT_END
	_footer.add_theme_constant_override("separation", 8)
	add_child(_footer)
	_error_label = _caption("", 17, Color("ffacc4"))
	_error_label.visible = false
	_footer.add_child(_error_label)
	_load_row = HBoxContainer.new()
	_load_row.alignment = BoxContainer.ALIGNMENT_CENTER
	_load_row.add_theme_constant_override("separation", 10)
	_loading_bar = UIKit.bar(0.0, 100.0, UIKit.C_CYAN, 220.0, 8.0)
	_loading_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_loading_label = _caption("资源加载 0%", 16, UIKit.C_TEXT)
	_load_row.add_child(_loading_bar)
	_load_row.add_child(_loading_label)
	_footer.add_child(_load_row)
	var status := HBoxContainer.new()
	status.alignment = BoxContainer.ALIGNMENT_CENTER
	status.add_theme_constant_override("separation", 8)
	_status_dot = _caption("●", 16, UIKit.C_YELLOW)
	_status_label = _caption("连接中…", 16, Color("ddecff"))
	status.add_child(_status_dot)
	status.add_child(_status_label)
	_footer.add_child(status)


func _build_about() -> void:
	_about_panel = UIKit.panel(Color(0.07, 0.09, 0.18, 0.98), UIKit.C_CYAN, 12, 20)
	_about_panel.anchor_left = 0.5
	_about_panel.anchor_right = 0.5
	_about_panel.anchor_top = 0.5
	_about_panel.anchor_bottom = 0.5
	_about_panel.offset_left = -360.0
	_about_panel.offset_right = 360.0
	_about_panel.offset_top = -240.0
	_about_panel.offset_bottom = 240.0
	_about_panel.visible = false
	add_child(_about_panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 10)
	_about_panel.add_child(vb)
	var t := UIKit.label("NEON TOWN · 霓虹小镇", 26, UIKit.C_CYAN)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vb.add_child(t)
	var text := (
		"一座由 HelloAgents 和 Godot 驱动的像素城市，七位居民各有自己的生活。\n\n"
		+ "· 居民：林零、小雨、陈默、夏葵、M-07、Echo 与机械猫 Pixel\n"
		+ "· 他们按照自己的日程工作、喝咖啡、散步、社交，也会对小镇事件做出反应\n"
		+ "· 聊天时，他们会记住你的名字、喜好和共同经历。记忆仅保存在你的会话中。\n"
		+ "· 进入小镇  操控旅行者探索小镇、进入建筑、与居民交谈\n"
		+ "· 观察世界  上帝视角自由观察，支持跟随居民与自动镜头巡游\n\n"
		+ "WASD / 方向键 移动　 Shift 奔跑　 E 交互　 P 手机　 M 地图　 R 关系\nF3 智能体观察器　 F4 事件　 Esc 返回 / 设置\n\n"
		+ "演示模式使用预设和规则生成回复，并标注来源。"
		+ "私人对话和记忆随会话保存，24 小时后自动清理。"
		+ "启用大模型后，对话内容会发送至配置的第三方模型服务。AI 生成内容可能有误。"
	)
	var body := UIKit.wrapped_label(text, 16, UIKit.C_TEXT, 660.0)
	body.add_theme_constant_override("line_spacing", 4)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(body)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var back := UIKit.button("返回", UIKit.C_PINK, 18, 30, 8)
	back.focus_mode = Control.FOCUS_ALL
	back.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	back.add_theme_color_override("font_focus_color", Color.WHITE)
	_about_panel.visibility_changed.connect(func() -> void:
		if _about_panel.is_visible_in_tree():
			back.grab_focus()
	)
	back.pressed.connect(_toggle_about)
	row.add_child(back)
	vb.add_child(row)


func _on_button(action: String) -> void:
	if not GameManager.audio_ready:
		AudioManager.init_audio()
		AudioManager.play_scene("town")
	AudioManager.play_sfx("click")
	if action == "about":
		_toggle_about()
		return
	if _busy:
		return
	action_selected.emit(action)


func _toggle_about() -> void:
	_about_panel.visible = not _about_panel.visible
	_menu.visible = not _about_panel.visible
	_footer.visible = _menu.visible
	if _menu.visible:
		_about_btn.grab_focus()


func _unhandled_input(event: InputEvent) -> void:
	if not _busy and _menu.visible and get_viewport().gui_get_focus_owner() == null:
		if event.is_action_pressed("ui_down") or event.is_action_pressed("ui_up"):
			if _all_loaded:
				_play_btn.grab_focus()
			else:
				_about_btn.grab_focus()
			get_viewport().set_input_as_handled()
	if _about_panel.visible and event.is_action_pressed("ui_cancel"):
		_toggle_about()
		get_viewport().set_input_as_handled()


# 联网与动作同时开始。动作播放完毕才淡出，连接失败时复原读书姿势。
func begin_entry(mode: String) -> void:
	set_busy(true)
	_city.closing = mode == "play"
	_status_label.text = "正在进入小镇…" if _city.closing else "正在进入观察模式…"
	_entry = create_tween()
	_entry.tween_method(_advance_entry, 0.0, 1.0, 2.45)
	# 仅在网络等待较久时恢复状态文字。
	var delay := create_tween()
	delay.tween_interval(3.1)
	delay.tween_callback(func() -> void:
		if _busy and not _entry.is_running() and _fade.modulate.a == 0.0:
			_footer.modulate.a = 1.0
	)


func _advance_entry(t: float) -> void:
	_menu.modulate.a = 1.0 - smoothstep(0.0, 0.17, t)
	_footer.modulate.a = _menu.modulate.a
	_city.framing = smoothstep(0.0, 0.33, t)
	_city.page = clampf((t - 0.21) / 0.72, 0.0, 1.0)
	_city.queue_redraw()


func _finish_entry() -> void:
	if _entry != null and _entry.is_running():
		await _entry.finished


func cancel_entry(message: String) -> void:
	await _finish_entry()
	var reset := create_tween()
	reset.tween_method(_advance_entry, 1.0, 0.0, 0.45)
	await reset.finished
	show_error(message)
	set_busy(false)


func set_busy(value: bool) -> void:
	_busy = value
	_play_btn.disabled = value or not _all_loaded
	_observe_btn.disabled = value or not _all_loaded
	_about_btn.disabled = value
	if value:
		_error_label.visible = false
		_status_dot.add_theme_color_override("font_color", UIKit.C_CYAN)
		_status_label.text = "正在进入小镇…"


func show_error(text: String) -> void:
	_status_label.text = "等待重试"
	_status_dot.add_theme_color_override("font_color", UIKit.C_DANGER)
	_error_label.text = text
	_error_label.visible = true


func play_transition() -> void:
	await _finish_entry()
	var tw := create_tween()
	tw.tween_property(_fade, "modulate:a", 1.0, 0.45)
	await tw.finished


# ---------------------------------------------------------------------------
# 真实资源加载进度
# ---------------------------------------------------------------------------
func _start_loading() -> void:
	_load_done.clear()
	for path in LOAD_LIST:
		if ResourceLoader.exists(path):
			var err := ResourceLoader.load_threaded_request(path)
			if err == OK:
				_load_done.append(false)
				continue
		_load_done.append(true)
	_loading_ready = true


func _process(delta: float) -> void:
	if _loading_ready and not _all_loaded:
		_poll_loading()
	_health_timer -= delta
	if _health_timer <= 0.0 and not _busy:
		_health_timer = 4.0
		_check_health()


func _poll_loading() -> void:
	var total := LOAD_LIST.size()
	var progress_sum := 0.0
	for i in total:
		if _load_done[i]:
			progress_sum += 1.0
			continue
		var prog: Array = []
		var st := ResourceLoader.load_threaded_get_status(LOAD_LIST[i], prog)
		if st == ResourceLoader.THREAD_LOAD_LOADED:
			ResourceLoader.load_threaded_get(LOAD_LIST[i])
			_load_done[i] = true
			progress_sum += 1.0
		elif st == ResourceLoader.THREAD_LOAD_FAILED or st == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			_load_done[i] = true
			progress_sum += 1.0
		elif prog.size() > 0:
			progress_sum += clampf(float(prog[0]), 0.0, 1.0)
	var pct := int(progress_sum / float(total) * 100.0)
	_loading_bar.value = pct
	_loading_label.text = "资源加载 %d%%" % pct
	if pct >= 100:
		_all_loaded = true
		_load_row.visible = false
		if not _busy:
			_play_btn.disabled = false
			_observe_btn.disabled = false


func _check_health() -> void:
	if _health_pending:
		return
	_health_pending = true
	var res: Dictionary = await NetworkManager.api_get("/api/health")
	_health_pending = false
	if not is_inside_tree() or _busy:
		return
	if bool(res.get("success", false)):
		var d: Dictionary = res.get("data", {})
		var online := bool(d.get("llm_enabled", false))
		_status_dot.add_theme_color_override("font_color", UIKit.C_GREEN if online else UIKit.C_YELLOW)
		_status_label.text = ("AI 在线" if online else "演示模式") + "  ·  7 位居民"
		_error_label.visible = false
	else:
		_status_dot.add_theme_color_override("font_color", UIKit.C_DANGER)
		_status_label.text = "正在重新连接小镇…"
