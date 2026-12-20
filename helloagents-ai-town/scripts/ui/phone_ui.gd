extends Control
## 手机系统 NEON OS：消息 / 地图 / 好友 / 任务 / 新闻 / 设置。仅展示已实现的真实功能。

var _panel: PanelContainer
var _time_label: Label
var _content_title: Label
var _content: VBoxContainer
var _scroll: ScrollContainer
var _app_buttons: Dictionary = {}
var _current_tab: String = "messages"
var _loading: bool = false
var _loaded_tabs: Dictionary = {}

const APPS := [["messages", "消息", "C_CYAN"], ["map", "地图", "C_GREEN"], ["friends", "好友", "C_PINK"],
	["tasks", "任务", "C_YELLOW"], ["news", "新闻", "C_PURPLE"], ["settings", "设置", "C_TEXT2"]]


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

	_panel = UIKit.panel(Color(0.06, 0.08, 0.16, 0.99), UIKit.C_CYAN, 22, 14)
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 0.5
	_panel.anchor_bottom = 0.5
	_panel.offset_left = -200.0
	_panel.offset_right = 200.0
	_panel.offset_top = -340.0
	_panel.offset_bottom = 340.0
	add_child(_panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	_panel.add_child(root)

	var status_row := HBoxContainer.new()
	root.add_child(status_row)
	_time_label = UIKit.label("18:45", 14, UIKit.C_TEXT)
	status_row.add_child(_time_label)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	status_row.add_child(sp)
	status_row.add_child(UIKit.label("87%", 14, UIKit.C_GREEN))
	var os_title := UIKit.label("N E O N   O S", 20, UIKit.C_CYAN)
	os_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	root.add_child(os_title)

	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	root.add_child(grid)
	for app in APPS:
		var accent: Color = UIKit.C_CYAN
		match app[2]:
			"C_GREEN": accent = UIKit.C_GREEN
			"C_PINK": accent = UIKit.C_PINK
			"C_YELLOW": accent = UIKit.C_YELLOW
			"C_PURPLE": accent = UIKit.C_PURPLE
			"C_TEXT2": accent = UIKit.C_TEXT2
		var b := UIKit.button(str(app[1]), accent, 15, 10, 8)
		b.custom_minimum_size = Vector2(112, 38)
		b.pressed.connect(_on_app.bind(str(app[0])))
		grid.add_child(b)
		_app_buttons[app[0]] = b

	var sep := ColorRect.new()
	sep.color = Color(0.2, 0.25, 0.42, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	root.add_child(sep)

	_content_title = UIKit.label("消息", 15, UIKit.C_CYAN)
	root.add_child(_content_title)
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(_scroll)
	_content = VBoxContainer.new()
	_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.add_theme_constant_override("separation", 6)
	_scroll.add_child(_content)

	var close_btn := UIKit.button("收起手机 [Esc]", UIKit.C_TEXT2, 13, 10, 5)
	close_btn.pressed.connect(close)
	root.add_child(close_btn)


func open(tab: String = "messages") -> void:
	visible = true
	AudioManager.play_sfx("open")
	_switch(tab)


func close() -> void:
	if not visible:
		return
	visible = false
	AudioManager.play_sfx("close")


func _process(_delta: float) -> void:
	if not visible:
		return
	var w: Dictionary = WorldState.world
	if not w.is_empty():
		_time_label.text = UIKit.format_time(int(w.get("hour", 0)), int(w.get("minute", 0)))


func _on_app(app: String) -> void:
	AudioManager.play_sfx("click")
	if app == "settings":
		close()
		EventBus.open_panel.emit("settings")
		return
	_switch(app)


func _switch(tab: String) -> void:
	_current_tab = tab
	for k in _app_buttons.keys():
		var b: Button = _app_buttons[k]
		b.modulate = Color(1.3, 1.3, 1.3, 1.0) if k == tab else Color(0.72, 0.76, 0.88, 1.0)
	var titles := {"messages": "消息", "map": "地图", "friends": "好友 · 社会关系", "tasks": "个人任务", "news": "小镇新闻"}
	_content_title.text = str(titles.get(tab, tab))
	_render(tab)


func _clear() -> void:
	for c in _content.get_children():
		c.queue_free()


func _render(tab: String) -> void:
	_clear()
	_loading = true
	match tab:
		"messages": _render_messages()
		"map": _render_map()
		"friends": _render_friends()
		"tasks": _render_tasks()
		"news": _render_news()


func _note(text: String, color: Color = UIKit.C_TEXT2) -> void:
	var l := UIKit.label(text, 14, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.add_child(l)


func _render_messages() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/messages")
	_loading = false
	if _current_tab != "messages":
		return
	_clear()
	if not bool(res.get("success", false)):
		_note("无法读取消息：" + str(res.get("error", {}).get("message", "网络错误")), UIKit.C_DANGER)
		return
	var msgs: Array = res.get("data", {}).get("messages", [])
	if msgs.is_empty():
		_note("还没有消息。")
		return
	for i in range(msgs.size() - 1, -1, -1):
		var m: Dictionary = msgs[i]
		var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), Color(0.2, 0.26, 0.42, 1.0), 8, 8)
		var vb := VBoxContainer.new()
		vb.add_theme_constant_override("separation", 3)
		card.add_child(vb)
		var top := HBoxContainer.new()
		var name_col := UIKit.C_CYAN
		var kind := str(m.get("kind", "chat"))
		if kind == "initiative":
			name_col = UIKit.C_PINK
		elif kind == "system":
			name_col = UIKit.C_YELLOW
		top.add_child(UIKit.label(str(m.get("sender_name", "")), 15, name_col))
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		top.add_child(sp)
		if kind == "initiative":
			top.add_child(UIKit.label("主动消息", 11, UIKit.C_PINK))
		elif kind == "system":
			top.add_child(UIKit.label("系统", 11, UIKit.C_YELLOW))
		top.add_child(UIKit.label(str(m.get("game_time", "")), 12, UIKit.C_TEXT2))
		vb.add_child(top)
		var body := UIKit.label(str(m.get("content", "")), 15, UIKit.C_TEXT)
		body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		body.custom_minimum_size = Vector2(320, 0)
		vb.add_child(body)
		_content.add_child(card)


func _render_map() -> void:
	_loading = false
	_clear()
	_note("当前位置：%s" % UIKit.scene_label(GameManager.player_scene), UIKit.C_YELLOW)
	_note("坐标：(%.0f, %.0f)  ·  主界面右上角小地图可查看实时位置与居民分布。" % [GameManager.player_pos.x, GameManager.player_pos.y])
	_content.add_child(UIKit.label("", 4))
	for sid in ["town", "office", "cafe", "apartment", "bar", "clinic", "ai_lab", "store", "repair", "metro"]:
		var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), Color(0.2, 0.26, 0.42, 1.0), 8, 8)
		var hb := HBoxContainer.new()
		hb.add_theme_constant_override("separation", 8)
		card.add_child(hb)
		var accessible: bool = str(sid) in ["town", "office", "cafe", "apartment", "bar"]
		var col: Color = UIKit.C_CYAN if accessible else UIKit.C_TEXT2
		hb.add_child(UIKit.label(UIKit.scene_label(sid), 15, col))
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		hb.add_child(sp)
		hb.add_child(UIKit.label("可进入" if accessible else "外观展示", 12, UIKit.C_GREEN if accessible else UIKit.C_TEXT2))
		_content.add_child(card)
		# 该场景内的居民
		var inside: Array = WorldState.npcs_in_scene(sid)
		if not inside.is_empty():
			var names: Array = []
			for nid in inside:
				names.append(WorldState.npc_name(nid))
			var nl := UIKit.label("  居民：" + "、".join(PackedStringArray(names)), 12, UIKit.C_TEXT2)
			_content.add_child(nl)


func _render_friends() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/relationships")
	_loading = false
	if _current_tab != "friends":
		return
	_clear()
	var player_rels: Array = []
	if bool(res.get("success", false)):
		player_rels = res.get("data", {}).get("player", [])
	var rel_map: Dictionary = {}
	for r in player_rels:
		rel_map[str(r.get("npc_id", ""))] = r
	if rel_map.is_empty():
		_note("你还没有和居民建立关系。去和他们聊聊天，或者送一份小礼物吧。")
	else:
		for nid in WorldState.NPC_ORDER:
			if not rel_map.has(nid):
				continue
			var r: Dictionary = rel_map[nid]
			var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), WorldState.npc_color(nid), 8, 8)
			var vb := VBoxContainer.new()
			vb.add_theme_constant_override("separation", 3)
			card.add_child(vb)
			var top := HBoxContainer.new()
			top.add_child(UIKit.label(WorldState.npc_name(nid), 16, WorldState.npc_color(nid)))
			top.add_child(UIKit.label("  %s" % str(r.get("level", "认识")), 14, UIKit.C_YELLOW))
			vb.add_child(top)
			var bars := HBoxContainer.new()
			bars.add_theme_constant_override("separation", 10)
			for pair in [["好感", "affection", UIKit.C_PINK], ["信任", "trust", UIKit.C_CYAN], ["熟悉", "familiarity", UIKit.C_GREEN]]:
				var col := VBoxContainer.new()
				col.add_theme_constant_override("separation", 2)
				col.add_child(UIKit.label("%s %d" % [pair[0], int(r.get(pair[1], 0))], 11, UIKit.C_TEXT2))
				col.add_child(UIKit.bar(float(r.get(pair[1], 0)), 100.0, pair[2], 86.0, 6.0))
				bars.add_child(col)
			vb.add_child(bars)
			_content.add_child(card)
	_content.add_child(UIKit.label("", 4))
	_note("全部居民", UIKit.C_CYAN)
	for nid in WorldState.NPC_ORDER:
		if not WorldState.characters.has(nid):
			continue
		var ch: Dictionary = WorldState.characters[nid]
		var card2 := UIKit.panel(Color(0.09, 0.11, 0.21, 0.9), Color(0.2, 0.26, 0.42, 1.0), 8, 8)
		var hb := HBoxContainer.new()
		hb.add_theme_constant_override("separation", 8)
		card2.add_child(hb)
		var av := TextureRect.new()
		av.texture = UIKit.texture("res://assets/portraits/%s.png" % nid)
		av.custom_minimum_size = Vector2(36, 36)
		av.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		av.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		av.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		hb.add_child(av)
		var vb2 := VBoxContainer.new()
		vb2.add_theme_constant_override("separation", 1)
		hb.add_child(vb2)
		vb2.add_child(UIKit.label("%s · %s" % [str(ch.get("name", nid)), str(ch.get("occupation", ""))], 14, WorldState.npc_color(nid)))
		var scene_txt := UIKit.scene_label(WorldState.npc_scene(nid))
		vb2.add_child(UIKit.label("现在在：%s" % scene_txt, 12, UIKit.C_TEXT2))
		_content.add_child(card2)


func _render_tasks() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/tasks")
	_loading = false
	if _current_tab != "tasks":
		return
	_clear()
	if not bool(res.get("success", false)):
		_note("无法读取任务：" + str(res.get("error", {}).get("message", "网络错误")), UIKit.C_DANGER)
		return
	var tasks: Array = res.get("data", {}).get("tasks", [])
	if tasks.is_empty():
		_note("暂时没有个人任务。")
		return
	for t in tasks:
		var done := str(t.get("status", "active")) == "done"
		var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), UIKit.C_GREEN if done else UIKit.C_YELLOW, 8, 8)
		var vb := VBoxContainer.new()
		vb.add_theme_constant_override("separation", 3)
		card.add_child(vb)
		var top := HBoxContainer.new()
		top.add_child(UIKit.label(("✓ " if done else "○ ") + str(t.get("title", "")), 16, UIKit.C_TEXT if not done else UIKit.C_TEXT2))
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		top.add_child(sp)
		top.add_child(UIKit.label("已完成" if done else "进行中", 12, UIKit.C_GREEN if done else UIKit.C_YELLOW))
		vb.add_child(top)
		var desc := UIKit.label(str(t.get("description", "")), 13, UIKit.C_TEXT2)
		desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		desc.custom_minimum_size = Vector2(320, 0)
		vb.add_child(desc)
		_content.add_child(card)


func _render_news() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/news")
	_loading = false
	if _current_tab != "news":
		return
	_clear()
	if not bool(res.get("success", false)):
		_note("无法读取新闻：" + str(res.get("error", {}).get("message", "网络错误")), UIKit.C_DANGER)
		return
	var d: Dictionary = res.get("data", {})
	var today: Dictionary = d.get("today", {})
	_note("第 %d 天 · %s · 今日天气：%s" % [int(today.get("day", 1)), str(today.get("weekday", "")), str(today.get("weather_label", ""))], UIKit.C_YELLOW)
	var daily: Variant = d.get("daily", null)
	if daily is Dictionary and not daily.is_empty():
		var paper := UIKit.panel(Color(0.1, 0.09, 0.18, 0.98), UIKit.C_PURPLE, 8, 10)
		var pvb := VBoxContainer.new()
		pvb.add_theme_constant_override("separation", 4)
		paper.add_child(pvb)
		pvb.add_child(UIKit.label("NEON DAILY · 霓虹小镇日报", 15, UIKit.C_PURPLE))
		var ptxt := UIKit.label(str(daily.get("content", daily.get("summary", ""))), 14, UIKit.C_TEXT)
		ptxt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		ptxt.custom_minimum_size = Vector2(320, 0)
		pvb.add_child(ptxt)
		_content.add_child(paper)
	for n in d.get("news", []):
		if str(n.get("category", "")) == "日报":
			continue
		var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), Color(0.2, 0.26, 0.42, 1.0), 8, 8)
		var vb := VBoxContainer.new()
		vb.add_theme_constant_override("separation", 3)
		card.add_child(vb)
		var top := HBoxContainer.new()
		top.add_child(UIKit.label("【%s】" % str(n.get("category", "")), 13, UIKit.C_CYAN))
		var sp := Control.new()
		sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		top.add_child(sp)
		top.add_child(UIKit.label("第%d天" % int(n.get("game_day", 1)), 12, UIKit.C_TEXT2))
		vb.add_child(top)
		var title := UIKit.label(str(n.get("title", "")), 15, UIKit.C_TEXT)
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		title.custom_minimum_size = Vector2(320, 0)
		vb.add_child(title)
		var summary := UIKit.label(str(n.get("summary", "")), 13, UIKit.C_TEXT2)
		summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		summary.custom_minimum_size = Vector2(320, 0)
		vb.add_child(summary)
		_content.add_child(card)
