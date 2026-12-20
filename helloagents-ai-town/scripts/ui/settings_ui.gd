extends Control
## 设置面板：音量、低性能模式、会话管理、隐私说明与关于。

var _bgm_slider: HSlider
var _sfx_slider: HSlider
var _bgm_value: Label
var _sfx_value: Label
var _low_cb: CheckBox
var _ai_label: Label
var _msg_label: Label
var _busy: bool = false


func _ready() -> void:
	UIKit.full_rect(self)
	visible = false
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()


func _build() -> void:
	var dim := ColorRect.new()
	dim.color = Color(0.03, 0.04, 0.1, 0.5)
	UIKit.full_rect(dim)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dim)

	var panel := UIKit.panel(Color(0.065, 0.085, 0.17, 0.98), UIKit.C_TEXT2, 12, 18)
	panel.anchor_left = 0.5
	panel.anchor_right = 0.5
	panel.anchor_top = 0.5
	panel.anchor_bottom = 0.5
	panel.offset_left = -320.0
	panel.offset_right = 320.0
	panel.offset_top = -310.0
	panel.offset_bottom = 310.0
	add_child(panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 10)
	panel.add_child(root)

	var header := HBoxContainer.new()
	root.add_child(header)
	header.add_child(UIKit.label("设置", 24, UIKit.C_TEXT))
	header.add_child(UIKit.label("  SETTINGS", 14, UIKit.C_TEXT2))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(sp)
	var close_btn := UIKit.button("关闭 [Esc]", UIKit.C_TEXT2, 13, 10, 4)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)
	root.add_child(_sep())

	# 音量
	var bgm_row := HBoxContainer.new()
	bgm_row.add_theme_constant_override("separation", 10)
	var bl := UIKit.label("音乐音量", 15, UIKit.C_TEXT)
	bl.custom_minimum_size = Vector2(90, 0)
	bgm_row.add_child(bl)
	_bgm_slider = HSlider.new()
	_bgm_slider.min_value = 0.0
	_bgm_slider.max_value = 1.0
	_bgm_slider.step = 0.05
	_bgm_slider.value = GameManager.bgm_volume
	_bgm_slider.custom_minimum_size = Vector2(280, 24)
	_bgm_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_bgm_slider.value_changed.connect(_on_bgm_changed)
	bgm_row.add_child(_bgm_slider)
	_bgm_value = UIKit.label("%d%%" % int(GameManager.bgm_volume * 100.0), 14, UIKit.C_TEXT2)
	bgm_row.add_child(_bgm_value)
	root.add_child(bgm_row)

	var sfx_row := HBoxContainer.new()
	sfx_row.add_theme_constant_override("separation", 10)
	var sl := UIKit.label("音效音量", 15, UIKit.C_TEXT)
	sl.custom_minimum_size = Vector2(90, 0)
	sfx_row.add_child(sl)
	_sfx_slider = HSlider.new()
	_sfx_slider.min_value = 0.0
	_sfx_slider.max_value = 1.0
	_sfx_slider.step = 0.05
	_sfx_slider.value = GameManager.sfx_volume
	_sfx_slider.custom_minimum_size = Vector2(280, 24)
	_sfx_slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_sfx_slider.value_changed.connect(_on_sfx_changed)
	sfx_row.add_child(_sfx_slider)
	_sfx_value = UIKit.label("%d%%" % int(GameManager.sfx_volume * 100.0), 14, UIKit.C_TEXT2)
	sfx_row.add_child(_sfx_value)
	root.add_child(sfx_row)

	_low_cb = CheckBox.new()
	_low_cb.text = "低性能模式（关闭动态灯光 / 霓虹辉光 / 雨滴粒子）"
	_low_cb.button_pressed = GameManager.low_performance
	_low_cb.focus_mode = Control.FOCUS_NONE
	_low_cb.add_theme_font_size_override("font_size", 15)
	_low_cb.add_theme_color_override("font_color", UIKit.C_TEXT)
	_low_cb.add_theme_color_override("font_pressed_color", UIKit.C_CYAN)
	_low_cb.add_theme_color_override("font_hover_color", UIKit.C_TEXT)
	_low_cb.add_theme_color_override("font_hover_pressed_color", UIKit.C_CYAN)
	_low_cb.toggled.connect(_on_low_toggled)
	root.add_child(_low_cb)
	root.add_child(_sep())

	_ai_label = UIKit.label("AI 服务：Demo Mode", 15, UIKit.C_YELLOW)
	root.add_child(_ai_label)

	var btn_row := HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 10)
	var restart_btn := UIKit.button("重新开始（新会话）", UIKit.C_CYAN, 15, 14, 7)
	restart_btn.pressed.connect(_on_restart)
	btn_row.add_child(restart_btn)
	var clear_btn := UIKit.button("清除我的数据", UIKit.C_DANGER, 15, 14, 7)
	clear_btn.pressed.connect(_on_clear_data)
	btn_row.add_child(clear_btn)
	root.add_child(btn_row)
	_msg_label = UIKit.label("", 14, UIKit.C_GREEN)
	root.add_child(_msg_label)
	root.add_child(_sep())

	var privacy := UIKit.wrapped_label(
		"隐私与说明\n· 不要求填写真实身份信息；私人对话与记忆只属于你的会话，不会展示给其他游客。\n"
		+ "· 会话有效期 24 小时，过期后对话、私人记忆、关系、消息与任务将自动清理。\n"
		+ "· 启用真实大模型时，对话内容会发送至服务器配置的第三方模型服务；Demo 模式下不会外发。\n"
		+ "· AI 生成内容可能存在错误，请勿输入敏感个人信息。\n"
		+ "· 游戏世界由服务器统一推进：所有访问者共享同一座小镇的时间、天气、居民行为与公共事件。",
		13, UIKit.C_TEXT2, 590.0)
	root.add_child(privacy)


func _sep() -> ColorRect:
	var sep := ColorRect.new()
	sep.color = Color(0.2, 0.25, 0.42, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	return sep


func open() -> void:
	visible = true
	_msg_label.text = ""
	_bgm_slider.set_value_no_signal(GameManager.bgm_volume)
	_sfx_slider.set_value_no_signal(GameManager.sfx_volume)
	_bgm_value.text = "%d%%" % int(GameManager.bgm_volume * 100.0)
	_sfx_value.text = "%d%%" % int(GameManager.sfx_volume * 100.0)
	_low_cb.set_pressed_no_signal(GameManager.low_performance)
	var online := WorldState.ai_mode == "llm" or WorldState.ai_status == "AI Online"
	_ai_label.text = "AI 服务：" + ("AI Online（真实大模型已启用）" if online else "Demo Mode（未配置大模型密钥，使用演示回复）")
	_ai_label.add_theme_color_override("font_color", UIKit.C_GREEN if online else UIKit.C_YELLOW)
	AudioManager.play_sfx("open")


func close() -> void:
	visible = false


func _on_bgm_changed(v: float) -> void:
	GameManager.set_bgm_volume(v)
	_bgm_value.text = "%d%%" % int(v * 100.0)


func _on_sfx_changed(v: float) -> void:
	GameManager.set_sfx_volume(v)
	_sfx_value.text = "%d%%" % int(v * 100.0)


func _on_low_toggled(v: bool) -> void:
	GameManager.set_low_performance(v)
	AudioManager.play_sfx("click")


func _on_restart() -> void:
	if _busy:
		return
	_busy = true
	_msg_label.text = "正在清除旧会话并重新开始…"
	await NetworkManager.delete_session()
	_reload_game()


func _on_clear_data() -> void:
	if _busy:
		return
	_busy = true
	_msg_label.text = "正在清除你的会话数据…"
	var ok: bool = await NetworkManager.delete_session()
	_msg_label.text = "已清除当前会话的全部私人数据。" if ok else "清除失败，请稍后再试。"
	_msg_label.add_theme_color_override("font_color", UIKit.C_GREEN if ok else UIKit.C_DANGER)
	await get_tree().create_timer(0.8).timeout
	_reload_game()


func _reload_game() -> void:
	if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
		var js: Object = Engine.get_singleton("JavaScriptBridge")
		js.call("eval", "window.location.reload()", true)
	else:
		NetworkManager.stop_all()
		WorldState.reset()
		GameManager.set_mode("title")
		get_tree().reload_current_scene()
