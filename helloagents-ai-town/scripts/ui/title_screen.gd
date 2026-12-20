extends Control
## 启动页：像素城市天际线视差背景、雨滴、真实资源加载进度、AI 状态。

signal action_selected(action: String)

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
	"res://assets/ui/title_sky.png", "res://assets/ui/title_far.png", "res://assets/ui/title_near.png",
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

var _sky: TextureRect
var _far: TextureRect
var _near: TextureRect
var _rain: CPUParticles2D
var _menu: VBoxContainer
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
var _time: float = 0.0
var _health_timer: float = 0.0
var _health_pending: bool = false
var _busy: bool = false
var _load_done: Array = []
var _loaded_count: int = 0
var _all_loaded: bool = false
var _loading_ready: bool = false
var _touch_checked: bool = false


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
	var bg := ColorRect.new()
	bg.color = Color("101426")
	UIKit.full_rect(bg)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(bg)

	_sky = _make_layer("res://assets/ui/title_sky.png", 0)
	_far = _make_layer("res://assets/ui/title_far.png", 8)
	_near = _make_layer("res://assets/ui/title_near.png", 18)

	# 渐变压暗底部，保证文字可读
	var shade := TextureRect.new()
	var grad := Gradient.new()
	grad.set_color(0, Color(0.04, 0.05, 0.11, 0.0))
	grad.set_color(1, Color(0.04, 0.05, 0.11, 0.72))
	var gt := GradientTexture2D.new()
	gt.gradient = grad
	gt.fill_from = Vector2(0.5, 0.35)
	gt.fill_to = Vector2(0.5, 1.0)
	shade.texture = gt
	shade.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shade.stretch_mode = TextureRect.STRETCH_SCALE
	UIKit.full_rect(shade)
	shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shade)

	# 动态雨丝
	_rain = CPUParticles2D.new()
	_rain.texture = UIKit.texture("res://assets/effects/rain_drop.png")
	_rain.amount = 110
	_rain.lifetime = 0.9
	_rain.preprocess = 1.0
	_rain.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	_rain.emission_rect_extents = Vector2(700, 8)
	_rain.direction = Vector2(0.15, 1.0)
	_rain.spread = 3.0
	_rain.gravity = Vector2(30, 320)
	_rain.initial_velocity_min = 480.0
	_rain.initial_velocity_max = 620.0
	_rain.color = Color(0.72, 0.86, 1.0, 0.42)
	_rain.position = Vector2(640, -10)
	_rain.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(_rain)


func _make_layer(path: String, extra_w: float) -> TextureRect:
	var tr := TextureRect.new()
	tr.texture = UIKit.texture(path)
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	tr.anchor_right = 1.0
	tr.anchor_bottom = 1.0
	tr.offset_left = -extra_w - 16.0
	tr.offset_right = extra_w + 16.0
	tr.offset_top = -8.0
	tr.offset_bottom = 8.0
	add_child(tr)
	return tr


func _build_menu() -> void:
	_menu = VBoxContainer.new()
	_menu.anchor_left = 0.5
	_menu.anchor_right = 0.5
	_menu.anchor_top = 0.0
	_menu.anchor_bottom = 1.0
	_menu.offset_left = -380.0
	_menu.offset_right = 380.0
	_menu.offset_top = 0.0
	_menu.offset_bottom = 0.0
	_menu.alignment = BoxContainer.ALIGNMENT_CENTER
	_menu.add_theme_constant_override("separation", 8)
	_menu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_menu)

	var title := UIKit.label("NEON TOWN", 76, Color("7FF8FF"))
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_color_override("font_outline_color", Color(0.0, 0.96, 1.0, 0.28))
	title.add_theme_constant_override("outline_size", 10)
	title.add_theme_color_override("font_shadow_color", Color(1.0, 0.31, 0.64, 0.65))
	title.add_theme_constant_override("shadow_offset_x", 4)
	title.add_theme_constant_override("shadow_offset_y", 4)
	_menu.add_child(title)

	var cn := UIKit.label("霓 虹 小 镇", 40, Color("FF7FBC"))
	cn.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cn.add_theme_color_override("font_shadow_color", Color(0.06, 0.05, 0.15, 0.9))
	cn.add_theme_constant_override("shadow_offset_x", 3)
	cn.add_theme_constant_override("shadow_offset_y", 3)
	_menu.add_child(cn)

	var sub := UIKit.label("A Living World Powered by AI Agents.", 18, UIKit.C_TEXT)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_menu.add_child(sub)

	var tag := UIKit.label("当每一个 NPC 都拥有自己的生活。", 15, UIKit.C_TEXT2)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_menu.add_child(tag)

	var sp := Control.new()
	sp.custom_minimum_size = Vector2(0, 26)
	_menu.add_child(sp)

	_play_btn = UIKit.button("PLAY  进入小镇", UIKit.C_CYAN, 24, 26, 12)
	_play_btn.custom_minimum_size = Vector2(340, 58)
	_play_btn.pressed.connect(_on_button.bind("play"))
	_add_centered(_play_btn)

	_observe_btn = UIKit.button("OBSERVE  观察世界", UIKit.C_PURPLE, 20, 22, 10)
	_observe_btn.custom_minimum_size = Vector2(300, 48)
	_observe_btn.pressed.connect(_on_button.bind("observe"))
	_add_centered(_observe_btn)

	_about_btn = UIKit.button("项目介绍", UIKit.C_TEXT2, 16, 18, 7)
	_about_btn.custom_minimum_size = Vector2(180, 36)
	_about_btn.pressed.connect(_on_button.bind("about"))
	_add_centered(_about_btn)

	var sp2 := Control.new()
	sp2.custom_minimum_size = Vector2(0, 16)
	_menu.add_child(sp2)

	var status_row := HBoxContainer.new()
	status_row.alignment = BoxContainer.ALIGNMENT_CENTER
	status_row.add_theme_constant_override("separation", 6)
	_status_dot = UIKit.label("●", 16, UIKit.C_YELLOW)
	_status_label = UIKit.label("连接中…", 16, UIKit.C_TEXT)
	status_row.add_child(_status_dot)
	status_row.add_child(_status_label)
	_menu.add_child(status_row)

	var powered := UIKit.label("Powered by HelloAgents  ·  Godot 4 Web", 12, UIKit.C_TEXT2)
	powered.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_menu.add_child(powered)

	var load_row := HBoxContainer.new()
	load_row.alignment = BoxContainer.ALIGNMENT_CENTER
	load_row.add_theme_constant_override("separation", 10)
	_loading_bar = UIKit.bar(0.0, 100.0, UIKit.C_CYAN, 220.0, 8.0)
	_loading_label = UIKit.label("资源加载 0%", 12, UIKit.C_TEXT2)
	load_row.add_child(_loading_bar)
	load_row.add_child(_loading_label)
	_menu.add_child(load_row)

	_error_label = UIKit.label("", 14, UIKit.C_DANGER)
	_error_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_error_label.visible = false
	_menu.add_child(_error_label)


func _add_centered(child: Control) -> void:
	var cc := CenterContainer.new()
	cc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cc.add_child(child)
	_menu.add_child(cc)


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
		"一个拥有独立人格、长期记忆、自主行为与社会关系的 AI 像素赛博小镇。\n\n"
		+ "· 7 位居民：林零、小雨、陈默、夏葵、M-07、Echo 与机械猫 Pixel\n"
		+ "· 他们按照自己的日程工作、喝咖啡、散步、社交，也会对小镇事件做出反应\n"
		+ "· 与居民自由聊天：他们会记住你的名字、喜好与共同经历（仅保存在你自己的会话中）\n"
		+ "· PLAY 模式：操控旅行者探索小镇、进入建筑、与居民交谈\n"
		+ "· OBSERVE 模式：上帝视角自由观察，支持跟随居民与自动镜头巡游\n\n"
		+ "操作：WASD / 方向键移动，Shift 奔跑，E 交互，P 手机，M 地图，R 关系，F3 Agent 观察器，F4 事件，Esc 关闭 / 设置。\n\n"
		+ "说明：未配置大模型密钥时以 Demo 模式运行，回复由规则与预设生成并明确标注；"
		+ "AI 生成内容可能存在错误。私人对话与记忆随会话保存，24 小时后自动清理；"
		+ "启用真实大模型时，对话内容会发送至所配置的第三方模型服务。"
	)
	var body := UIKit.wrapped_label(text, 15, UIKit.C_TEXT, 660.0)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vb.add_child(body)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var back := UIKit.button("返回", UIKit.C_PINK, 16)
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


func set_busy(value: bool) -> void:
	_busy = value
	_play_btn.disabled = value or not _all_loaded
	_observe_btn.disabled = value or not _all_loaded
	if value:
		_status_dot.add_theme_color_override("font_color", UIKit.C_CYAN)
		_status_label.text = "正在进入小镇…"


func show_error(text: String) -> void:
	_error_label.text = text
	_error_label.visible = true


func play_transition() -> void:
	_busy = true
	_play_btn.disabled = true
	_observe_btn.disabled = true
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
	_loaded_count = 0
	_loading_ready = true


func _process(delta: float) -> void:
	_time += delta
	if _far != null:
		_far.position.x = sin(_time * 0.22) * 7.0
	if _near != null:
		_near.position.x = sin(_time * 0.22 + 0.8) * 15.0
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
		_loading_label.text = "资源加载完成"
		if not _busy:
			_play_btn.disabled = false
			_observe_btn.disabled = false


func _check_health() -> void:
	if _health_pending:
		return
	_health_pending = true
	var res: Dictionary = await NetworkManager.api_get("/api/health")
	_health_pending = false
	if not is_inside_tree():
		return
	if bool(res.get("success", false)):
		var d: Dictionary = res.get("data", {})
		var online := bool(d.get("llm_enabled", false))
		_status_dot.add_theme_color_override("font_color", UIKit.C_GREEN if online else UIKit.C_YELLOW)
		_status_label.text = ("AI Online" if online else "Demo Mode") + "  ·  7 Residents"
		_error_label.visible = false
	else:
		_status_dot.add_theme_color_override("font_color", UIKit.C_DANGER)
		_status_label.text = "Reconnecting…"
