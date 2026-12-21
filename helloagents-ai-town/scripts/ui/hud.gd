extends Control
## 游戏 HUD：时间 / 天气 / 地点、玩家状态、小地图、模式切换、快捷菜单、交互提示、提示条与事件横幅。

const MINIMAP_SCENE := preload("res://scenes/ui/minimap.tscn")

var _time_label: Label
var _weather_label: Label
var _scene_label: Label
var _ai_label: Label
var _conn_label: Label
var _energy_bar: ProgressBar
var _energy_label: Label
var _shown_stamina := -1.0
var _stamina_row: HBoxContainer
var _stamina_bar: ProgressBar
var _stamina_label: Label
var _stamina_title: Label
var _credit_label: Label
var _mode_play: Button
var _mode_observe: Button
var _hint_panel: PanelContainer
var _hint_label: Label
var _toast_panel: PanelContainer
var _toast_label: Label
var _toast_timer: float = 0.0
var _event_panel: PanelContainer
var _event_title: Label
var _event_body: Label
var _event_timer: float = 0.0
var _minimap: Control
var _menu_buttons: Dictionary = {}
var _joystick: Control
var _touch_interact: Button
var _banner_box: VBoxContainer
var _last_hint: Dictionary = {}


func _ready() -> void:
	UIKit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build_top_bar()
	_build_status_panel()
	_build_minimap()
	_build_bottom_bar()
	_build_overlays()
	_build_touch_controls()
	_connect_signals()
	_refresh_all()


func _connect_signals() -> void:
	EventBus.world_time.connect(func(_d): _refresh_time())
	EventBus.world_snapshot.connect(func(_d): _refresh_all())
	EventBus.world_weather.connect(func(_d): _refresh_time())
	EventBus.scene_changed.connect(func(_s): _refresh_all())
	EventBus.connection_changed.connect(_on_connection_changed)
	EventBus.interaction_changed.connect(_on_interaction_changed)
	EventBus.toast.connect(show_toast)
	EventBus.event_started.connect(_on_event_started)
	EventBus.event_ended.connect(_on_event_ended)
	EventBus.mode_changed.connect(_on_mode_changed)
	EventBus.system_status.connect(func(_d): _refresh_ai())
	EventBus.session_changed.connect(_refresh_player)
	EventBus.dialogue_state_changed.connect(func(_o): _refresh_hint_visibility())
	EventBus.live_event.connect(func(_t): pass)


# ---------------------------------------------------------------------------
func _build_top_bar() -> void:
	var panel := UIKit.panel(Color(0.07, 0.09, 0.18, 0.92), UIKit.C_BORDER, 10, 8)
	panel.position = Vector2(14, 12)
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(panel)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 14)
	panel.add_child(hb)

	_time_label = UIKit.label("DAY 01  18:30", 20, UIKit.C_TEXT)
	hb.add_child(_time_label)
	_weather_label = UIKit.label("晴", 18, UIKit.C_YELLOW)
	hb.add_child(_weather_label)
	hb.add_child(_vsep())
	_scene_label = UIKit.label("霓虹小镇 · 主街", 16, UIKit.C_TEXT2)
	hb.add_child(_scene_label)
	hb.add_child(_vsep())

	_mode_play = UIKit.button("PLAY", UIKit.C_CYAN, 15, 12, 5)
	_mode_play.pressed.connect(_on_mode_button.bind("play"))
	hb.add_child(_mode_play)
	_mode_observe = UIKit.button("OBSERVE", UIKit.C_PURPLE, 15, 12, 5)
	_mode_observe.pressed.connect(_on_mode_button.bind("observe"))
	hb.add_child(_mode_observe)
	hb.add_child(_vsep())

	_ai_label = UIKit.label("● Demo Mode", 15, UIKit.C_YELLOW)
	hb.add_child(_ai_label)
	_conn_label = UIKit.label("● 连接中", 13, UIKit.C_TEXT2)
	hb.add_child(_conn_label)


func _vsep() -> ColorRect:
	var r := ColorRect.new()
	r.color = Color(0.25, 0.32, 0.5, 0.6)
	r.custom_minimum_size = Vector2(1, 20)
	return r


func _build_status_panel() -> void:
	var panel := UIKit.panel(Color(0.07, 0.09, 0.18, 0.92), UIKit.C_BORDER, 10, 10)
	panel.position = Vector2(14, 70)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 6)
	panel.add_child(vb)

	var row1 := HBoxContainer.new()
	row1.add_theme_constant_override("separation", 8)
	var e_lbl := UIKit.label("ENERGY", 13, UIKit.C_GREEN)
	e_lbl.custom_minimum_size.x = 54
	row1.add_child(e_lbl)
	_energy_bar = UIKit.bar(80.0, 100.0, UIKit.C_GREEN, 130.0, 12.0)
	row1.add_child(_energy_bar)
	_energy_label = UIKit.label("80", 13, UIKit.C_TEXT)
	row1.add_child(_energy_label)
	vb.add_child(row1)

	_stamina_row = HBoxContainer.new()
	_stamina_row.add_theme_constant_override("separation", 8)
	_stamina_title = UIKit.label("耐力", 13, UIKit.C_CYAN)
	_stamina_title.custom_minimum_size.x = 54
	_stamina_row.add_child(_stamina_title)
	_stamina_bar = UIKit.bar(100.0, GameManager.STAMINA_MAX, UIKit.C_CYAN, 130.0, 12.0)
	_stamina_bar.step = 0.1
	_stamina_row.add_child(_stamina_bar)
	_stamina_label = UIKit.label("100", 13, UIKit.C_TEXT)
	_stamina_label.custom_minimum_size.x = 26
	_stamina_row.add_child(_stamina_label)
	vb.add_child(_stamina_row)
	_refresh_stamina()

	_credit_label = UIKit.label("CREDIT  ¥ 120", 15, UIKit.C_YELLOW)
	vb.add_child(_credit_label)


func _refresh_stamina() -> void:
	var value := GameManager.stamina
	_shown_stamina = value
	var color := UIKit.C_YELLOW if value < GameManager.RECOVERY_THRESHOLD else UIKit.C_CYAN
	if GameManager.exhausted:
		color = UIKit.C_DANGER
	_stamina_title.text = "喘气" if GameManager.exhausted else "耐力"
	_stamina_title.add_theme_color_override("font_color", color)
	_stamina_bar.value = value
	_stamina_label.text = str(ceili(value))
	var fill := _stamina_bar.get_theme_stylebox("fill") as StyleBoxFlat
	fill.bg_color = color


func _build_minimap() -> void:
	var panel := UIKit.panel(Color(0.07, 0.09, 0.18, 0.92), UIKit.C_BORDER, 10, 6)
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.offset_left = -214.0
	panel.offset_right = -14.0
	panel.offset_top = 12.0
	panel.offset_bottom = 180.0
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(panel)
	_minimap = MINIMAP_SCENE.instantiate()
	_minimap.custom_minimum_size = Vector2(180, 130)
	panel.add_child(_minimap)


func _build_bottom_bar() -> void:
	var panel := UIKit.panel(Color(0.07, 0.09, 0.18, 0.92), UIKit.C_BORDER, 12, 8)
	panel.anchor_left = 0.5
	panel.anchor_right = 0.5
	panel.anchor_top = 1.0
	panel.anchor_bottom = 1.0
	panel.offset_left = -330.0
	panel.offset_right = 330.0
	panel.offset_top = -64.0
	panel.offset_bottom = -14.0
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(panel)
	var hb := HBoxContainer.new()
	hb.alignment = BoxContainer.ALIGNMENT_CENTER
	hb.add_theme_constant_override("separation", 8)
	panel.add_child(hb)
	var defs := [
		["phone", "手机 [P]", UIKit.C_CYAN],
		["map", "地图 [M]", UIKit.C_CYAN],
		["relations", "关系 [R]", UIKit.C_PINK],
		["inspector", "Agent [F3]", UIKit.C_PURPLE],
		["events", "事件 [F4]", UIKit.C_YELLOW],
		["settings", "设置 [Esc]", UIKit.C_TEXT2],
	]
	for d in defs:
		var b := UIKit.button(d[1], d[2], 15, 12, 6)
		b.pressed.connect(_on_menu_button.bind(d[0]))
		hb.add_child(b)
		_menu_buttons[d[0]] = b


func _build_overlays() -> void:
	# 交互提示
	_hint_panel = UIKit.panel(Color(0.06, 0.08, 0.16, 0.94), UIKit.C_CYAN, 8, 8)
	_hint_panel.anchor_left = 0.5
	_hint_panel.anchor_right = 0.5
	_hint_panel.anchor_top = 1.0
	_hint_panel.anchor_bottom = 1.0
	_hint_panel.offset_left = -150.0
	_hint_panel.offset_right = 150.0
	_hint_panel.offset_top = -108.0
	_hint_panel.offset_bottom = -72.0
	_hint_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hint_panel.visible = false
	add_child(_hint_panel)
	_hint_label = UIKit.label("", 17, UIKit.C_TEXT)
	_hint_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint_panel.add_child(_hint_label)

	# 提示条
	_toast_panel = UIKit.panel(Color(0.06, 0.08, 0.16, 0.96), UIKit.C_YELLOW, 8, 10)
	_toast_panel.anchor_left = 0.5
	_toast_panel.anchor_right = 0.5
	_toast_panel.offset_left = -260.0
	_toast_panel.offset_right = 260.0
	_toast_panel.offset_top = 14.0
	_toast_panel.offset_bottom = 54.0
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_panel.visible = false
	add_child(_toast_panel)
	_toast_label = UIKit.label("", 16, UIKit.C_TEXT)
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_toast_panel.add_child(_toast_label)

	# 事件横幅
	_event_panel = UIKit.panel(Color(0.10, 0.06, 0.16, 0.96), UIKit.C_PINK, 10, 12)
	_event_panel.anchor_left = 0.5
	_event_panel.anchor_right = 0.5
	_event_panel.offset_left = -300.0
	_event_panel.offset_right = 300.0
	_event_panel.offset_top = 64.0
	_event_panel.offset_bottom = 140.0
	_event_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_event_panel.visible = false
	add_child(_event_panel)
	_banner_box = VBoxContainer.new()
	_banner_box.add_theme_constant_override("separation", 4)
	_event_panel.add_child(_banner_box)
	_event_title = UIKit.label("● 公共事件", 14, UIKit.C_PINK)
	_banner_box.add_child(_event_title)
	_event_body = UIKit.label("", 16, UIKit.C_TEXT)
	_event_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_banner_box.add_child(_event_body)


func _build_touch_controls() -> void:
	var touch := DisplayServer.is_touchscreen_available()
	if OS.has_feature("web") and not touch and Engine.has_singleton("JavaScriptBridge"):
		var js: Object = Engine.get_singleton("JavaScriptBridge")
		var has_touch: Variant = js.call("eval", "('ontouchstart' in window) || navigator.maxTouchPoints > 0", true)
		touch = bool(has_touch)
	if not touch:
		return
	_joystick = load("res://scripts/ui/virtual_joystick.gd").new()
	_joystick.anchor_left = 0.0
	_joystick.anchor_top = 1.0
	_joystick.anchor_bottom = 1.0
	_joystick.offset_left = 30.0
	_joystick.offset_top = -210.0
	_joystick.offset_right = 190.0
	_joystick.offset_bottom = -50.0
	add_child(_joystick)
	_touch_interact = UIKit.button("交互", UIKit.C_CYAN, 20, 18, 18)
	_touch_interact.anchor_left = 1.0
	_touch_interact.anchor_right = 1.0
	_touch_interact.anchor_top = 1.0
	_touch_interact.anchor_bottom = 1.0
	_touch_interact.offset_left = -150.0
	_touch_interact.offset_right = -30.0
	_touch_interact.offset_top = -150.0
	_touch_interact.offset_bottom = -70.0
	_touch_interact.pressed.connect(_on_touch_interact)
	add_child(_touch_interact)


# ---------------------------------------------------------------------------
func _on_mode_button(mode: String) -> void:
	AudioManager.play_sfx("click")
	if mode == GameManager.mode:
		return
	if mode == "observe":
		EventBus.close_all_panels.emit()
	GameManager.set_mode(mode)
	EventBus.toast.emit("已切换到 OBSERVE 观察模式" if mode == "observe" else "已切换到 PLAY 玩家模式")


func _on_menu_button(panel: String) -> void:
	AudioManager.play_sfx("click")
	EventBus.open_panel.emit(panel)


func _on_touch_interact() -> void:
	var ws := SceneManager.current_scene
	if ws != null and ws.has_method("_do_interact"):
		ws.call("_do_interact")


func _on_mode_changed(mode: String) -> void:
	_stamina_row.visible = mode == "play"
	_style_mode_button(_mode_play, mode == "play", UIKit.C_CYAN)
	_style_mode_button(_mode_observe, mode == "observe", UIKit.C_PURPLE)


func _style_mode_button(btn: Button, active: bool, accent: Color) -> void:
	if btn == null:
		return
	btn.add_theme_color_override("font_color", Color.WHITE if active else accent.darkened(0.1))
	btn.modulate = Color(1.25, 1.25, 1.25, 1.0) if active else Color(0.72, 0.76, 0.86, 1.0)


func _on_connection_changed(state: String) -> void:
	match state:
		"online":
			_conn_label.text = "● 已连接"
			_conn_label.add_theme_color_override("font_color", UIKit.C_GREEN)
		"reconnecting":
			_conn_label.text = "● 重连中…"
			_conn_label.add_theme_color_override("font_color", UIKit.C_YELLOW)
		"polling":
			_conn_label.text = "● 轮询同步"
			_conn_label.add_theme_color_override("font_color", UIKit.C_ORANGE)
		_:
			_conn_label.text = "● 离线"
			_conn_label.add_theme_color_override("font_color", UIKit.C_DANGER)


func _on_interaction_changed(hint: Dictionary) -> void:
	_last_hint = hint
	if hint.is_empty():
		_hint_panel.visible = false
		return
	_hint_label.text = str(hint.get("hint", ""))
	_hint_panel.visible = true
	_refresh_hint_visibility()


func _refresh_hint_visibility() -> void:
	if _hint_panel == null:
		return
	_hint_panel.visible = (not _last_hint.is_empty()) and not GameManager.dialogue_open and GameManager.mode == "play"


func show_toast(text: String) -> void:
	_toast_label.text = text
	_toast_panel.visible = true
	_toast_timer = 3.2


func _on_event_started(data: Dictionary) -> void:
	_event_title.text = "● 公共事件 · " + str(data.get("name", ""))
	_event_body.text = str(data.get("announcement", ""))
	_event_panel.visible = true
	_event_timer = 6.5
	AudioManager.play_sfx("coin", 0.8)


func _on_event_ended(data: Dictionary) -> void:
	show_toast("事件结束：%s" % str(data.get("name", "")))


func _process(delta: float) -> void:
	# 室内门就在屏幕下沿，提示避开玩家身体。
	if _hint_panel.visible and is_instance_valid(SceneManager.current_scene):
		var actor: Node2D = SceneManager.current_scene.player
		if is_instance_valid(actor):
			var feet := actor.get_global_transform_with_canvas().origin
			var over_hint := feet.y > size.y - 116.0 and absf(feet.x - size.x * 0.5) < 176.0
			var top := -206.0 if over_hint else -108.0
			if _hint_panel.offset_top != top:
				_hint_panel.offset_top = top
				_hint_panel.offset_bottom = top + 36.0
	if _stamina_row.visible and GameManager.stamina != _shown_stamina:
		_refresh_stamina()
	if _toast_timer > 0.0:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			_toast_panel.visible = false
	if _event_timer > 0.0:
		_event_timer -= delta
		if _event_timer <= 0.0:
			_event_panel.visible = false


func _refresh_all() -> void:
	_refresh_time()
	_refresh_player()
	_refresh_ai()
	_on_connection_changed(WorldState.ws_state if WorldState.ws_state != "offline" else NetworkManager.connection_state)
	_on_mode_changed(GameManager.mode)


func _refresh_time() -> void:
	var w: Dictionary = WorldState.world
	if w.is_empty():
		return
	_time_label.text = "%s  %s" % [UIKit.day_label(int(w.get("day", 1))), UIKit.format_time(int(w.get("hour", 18)), int(w.get("minute", 30)))]
	var weather := str(w.get("weather", "clear"))
	_weather_label.text = UIKit.weather_label(weather)
	var wcol := UIKit.C_YELLOW
	if weather == "light_rain" or weather == "heavy_rain":
		wcol = UIKit.C_CYAN
	elif weather == "cloudy":
		wcol = UIKit.C_TEXT2
	_weather_label.add_theme_color_override("font_color", wcol)
	_scene_label.text = UIKit.scene_label(GameManager.player_scene)


func _refresh_player() -> void:
	_energy_bar.value = GameManager.player_energy
	_energy_label.text = str(GameManager.player_energy)
	_credit_label.text = "CREDIT  ¥ %d" % GameManager.player_credit


func _refresh_ai() -> void:
	var online := WorldState.ai_mode == "llm" or WorldState.ai_status == "AI Online"
	_ai_label.text = "● " + ("AI Online" if online else "Demo Mode")
	_ai_label.add_theme_color_override("font_color", UIKit.C_GREEN if online else UIKit.C_YELLOW)
