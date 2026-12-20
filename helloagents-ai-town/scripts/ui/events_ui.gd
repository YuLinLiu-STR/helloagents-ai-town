extends Control
## 世界事件面板：当前公共事件与历史事件记录（真实世界事件）。

var _content: VBoxContainer
var _loading: bool = false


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

	var panel := UIKit.panel(Color(0.065, 0.085, 0.17, 0.98), UIKit.C_YELLOW, 12, 16)
	panel.anchor_left = 0.5
	panel.anchor_right = 0.5
	panel.anchor_top = 0.5
	panel.anchor_bottom = 0.5
	panel.offset_left = -360.0
	panel.offset_right = 360.0
	panel.offset_top = -310.0
	panel.offset_bottom = 310.0
	add_child(panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	panel.add_child(root)

	var header := HBoxContainer.new()
	root.add_child(header)
	header.add_child(UIKit.label("小镇事件", 24, UIKit.C_YELLOW))
	header.add_child(UIKit.label("  WORLD EVENTS", 14, UIKit.C_TEXT2))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(sp)
	var refresh_btn := UIKit.button("刷新", UIKit.C_CYAN, 13, 10, 4)
	refresh_btn.pressed.connect(_refresh)
	header.add_child(refresh_btn)
	var close_btn := UIKit.button("关闭 [Esc]", UIKit.C_TEXT2, 13, 10, 4)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	var sep := ColorRect.new()
	sep.color = Color(0.2, 0.25, 0.42, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	root.add_child(sep)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(scroll)
	_content = VBoxContainer.new()
	_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.add_theme_constant_override("separation", 6)
	scroll.add_child(_content)


func open() -> void:
	visible = true
	AudioManager.play_sfx("open")
	_refresh()


func close() -> void:
	visible = false


func _refresh() -> void:
	if _loading:
		return
	_loading = true
	var res: Dictionary = await NetworkManager.api_get("/api/v1/world/events")
	_loading = false
	if not visible:
		return
	for c in _content.get_children():
		c.queue_free()
	if not bool(res.get("success", false)):
		_content.add_child(UIKit.label("读取事件失败：" + str(res.get("error", {}).get("message", "网络错误")), 15, UIKit.C_DANGER))
		return
	var d: Dictionary = res.get("data", {})
	var active: Array = d.get("active", [])
	if active.is_empty():
		_content.add_child(UIKit.label("当前没有正在发生的公共事件。", 15, UIKit.C_TEXT2))
	else:
		_content.add_child(UIKit.label("── 正在发生 ──────────────", 14, UIKit.C_PINK))
		for ev in active:
			var card := UIKit.panel(Color(0.12, 0.07, 0.18, 0.98), UIKit.C_PINK, 8, 10)
			var vb := VBoxContainer.new()
			vb.add_theme_constant_override("separation", 4)
			card.add_child(vb)
			var top := HBoxContainer.new()
			top.add_child(UIKit.label("● " + str(ev.get("name", "")), 18, UIKit.C_PINK))
			var sp := Control.new()
			sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			top.add_child(sp)
			top.add_child(UIKit.label("剩余约 %d 分钟" % int(ev.get("remaining_minutes", 0)), 13, UIKit.C_YELLOW))
			vb.add_child(top)
			var body := UIKit.label(str(ev.get("announcement", "")), 15, UIKit.C_TEXT)
			body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			body.custom_minimum_size = Vector2(620, 0)
			vb.add_child(body)
			var fx: Dictionary = ev.get("effects", {})
			if not fx.is_empty():
				var parts: Array = []
				if fx.has("lighting_multiplier"):
					parts.append("照明 %.0f%%" % (float(fx["lighting_multiplier"]) * 100.0))
				if bool(fx.get("disable_neon", false)):
					parts.append("霓虹灯暂时熄灭")
				if fx.has("weather_override"):
					parts.append("天气转为 " + UIKit.weather_label(str(fx["weather_override"])))
				if bool(fx.get("coffee_disabled", false)):
					parts.append("咖啡机暂停使用")
				if bool(fx.get("bar_show", false)):
					parts.append("酒吧演出进行中")
				if not parts.is_empty():
					vb.add_child(UIKit.label("效果：" + "、".join(PackedStringArray(parts)), 13, UIKit.C_TEXT2))
			_content.add_child(card)
	_content.add_child(UIKit.label("", 4))
	_content.add_child(UIKit.label("── 历史记录 ──────────────", 14, UIKit.C_CYAN))
	var events: Array = d.get("events", [])
	if events.is_empty():
		_content.add_child(UIKit.label("还没有事件记录。", 15, UIKit.C_TEXT2))
		return
	for ev in events:
		var is_active := str(ev.get("status", "ended")) == "active"
		var card2 := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), Color(0.2, 0.26, 0.42, 1.0), 8, 8)
		var vb2 := VBoxContainer.new()
		vb2.add_theme_constant_override("separation", 3)
		card2.add_child(vb2)
		var top2 := HBoxContainer.new()
		top2.add_child(UIKit.label(str(ev.get("name", "")), 16, UIKit.C_TEXT))
		top2.add_child(UIKit.label("  第%d天 %s - %s" % [int(ev.get("game_day", 1)), str(ev.get("start_time", "")), str(ev.get("end_time", ""))], 12, UIKit.C_TEXT2))
		var sp2 := Control.new()
		sp2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		top2.add_child(sp2)
		top2.add_child(UIKit.label("进行中" if is_active else "已结束", 12, UIKit.C_PINK if is_active else UIKit.C_TEXT2))
		vb2.add_child(top2)
		var ann := UIKit.label(str(ev.get("announcement", "")), 14, UIKit.C_TEXT2)
		ann.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		ann.custom_minimum_size = Vector2(620, 0)
		vb2.add_child(ann)
		_content.add_child(card2)
