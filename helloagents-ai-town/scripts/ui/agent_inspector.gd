extends Control
## Agent 观察器：展示真实世界状态——状态 / 记忆 / 日程 / 关系 / 行为记录。不显示提示词、推理过程与任何密钥。

const TABS := [["status", "状态"], ["memory", "记忆"], ["schedule", "日程"], ["relations", "关系"], ["actions", "行为记录"]]

var _panel: PanelContainer
var _avatar: TextureRect
var _name_label: Label
var _sub_label: Label
var _online_label: Label
var _tabs_row: HBoxContainer
var _tab_buttons: Dictionary = {}
var _scroll: ScrollContainer
var _content: VBoxContainer
var _footer_label: Label

var _npc_id: String = ""
var _tab: String = "status"
var _data: Dictionary = {}
var _loading: bool = false
var _refresh_timer: float = 0.0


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

	_panel = UIKit.panel(Color(0.065, 0.085, 0.17, 0.98), UIKit.C_PURPLE, 12, 16)
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 0.5
	_panel.anchor_bottom = 0.5
	_panel.offset_left = -470.0
	_panel.offset_right = 470.0
	_panel.offset_top = -330.0
	_panel.offset_bottom = 330.0
	add_child(_panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	_panel.add_child(root)

	# 头部
	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 12)
	root.add_child(header)
	var av_frame := PanelContainer.new()
	av_frame.add_theme_stylebox_override("panel", UIKit.stylebox(Color("0E1428"), UIKit.C_PURPLE, 8, 2, 3))
	header.add_child(av_frame)
	_avatar = TextureRect.new()
	_avatar.custom_minimum_size = Vector2(72, 72)
	_avatar.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_avatar.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_avatar.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	av_frame.add_child(_avatar)
	var hv := VBoxContainer.new()
	hv.add_theme_constant_override("separation", 2)
	header.add_child(hv)
	_name_label = UIKit.label("", 26, UIKit.C_TEXT)
	hv.add_child(_name_label)
	_sub_label = UIKit.label("", 14, UIKit.C_TEXT2)
	hv.add_child(_sub_label)
	_online_label = UIKit.label("● ONLINE", 13, UIKit.C_GREEN)
	hv.add_child(_online_label)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(sp)
	var title := UIKit.label("AGENT INSPECTOR", 15, UIKit.C_PURPLE)
	header.add_child(title)
	var close_btn := UIKit.button("关闭 [Esc]", UIKit.C_TEXT2, 13, 10, 4)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	# 标签页
	_tabs_row = HBoxContainer.new()
	_tabs_row.add_theme_constant_override("separation", 8)
	root.add_child(_tabs_row)
	for t in TABS:
		var b := UIKit.button(t[1], UIKit.C_PURPLE, 15, 16, 6)
		b.pressed.connect(_on_tab.bind(t[0]))
		_tabs_row.add_child(b)
		_tab_buttons[t[0]] = b

	var sep := ColorRect.new()
	sep.color = Color(0.2, 0.25, 0.42, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	root.add_child(sep)

	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	root.add_child(_scroll)
	_content = VBoxContainer.new()
	_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.add_theme_constant_override("separation", 8)
	_scroll.add_child(_content)

	_footer_label = UIKit.label("数据来自真实世界状态 · 不展示系统提示词与模型内部推理", 11, UIKit.C_TEXT2)
	root.add_child(_footer_label)


func open(npc_id: String) -> void:
	_npc_id = npc_id
	visible = true
	_tab = "status"
	_data = {}
	_update_tab_styles()
	_render_loading()
	_fetch_and_render()
	AudioManager.play_sfx("open")


func close() -> void:
	visible = false


func _on_tab(tab: String) -> void:
	_tab = tab
	_update_tab_styles()
	AudioManager.play_sfx("click")
	_render()


func _update_tab_styles() -> void:
	for k in _tab_buttons.keys():
		var b: Button = _tab_buttons[k]
		var active: bool = str(k) == _tab
		b.modulate = Color(1.25, 1.25, 1.25, 1.0) if active else Color(0.7, 0.74, 0.86, 1.0)
		b.add_theme_color_override("font_color", Color.WHITE if active else UIKit.C_PURPLE.lightened(0.2))


func _process(delta: float) -> void:
	if not visible or _npc_id == "":
		return
	_refresh_timer -= delta
	if _refresh_timer <= 0.0:
		_refresh_timer = 3.0
		_fetch_and_render()


func _fetch_and_render() -> void:
	if _loading or _npc_id == "":
		return
	_loading = true
	var res: Dictionary = await NetworkManager.api_get("/api/v1/npcs/%s/inspector" % _npc_id)
	_loading = false
	if not visible:
		return
	if bool(res.get("success", false)):
		_data = res.get("data", {})
		_render()
	else:
		_render_loading("无法读取角色数据（%s）" % str(res.get("error", {}).get("message", "网络错误")))


func _render_loading(text: String = "读取中…") -> void:
	_clear()
	_content.add_child(UIKit.label(text, 16, UIKit.C_TEXT2))


func _clear() -> void:
	for c in _content.get_children():
		c.queue_free()


func _render() -> void:
	if _data.is_empty():
		return
	var ch: Dictionary = _data.get("profile", {})
	var color := Color(str(ch.get("theme_color", "#00F5FF")))
	_avatar.texture = UIKit.texture("res://assets/portraits/%s.png" % _npc_id)
	_name_label.text = "%s / %s" % [str(_data.get("name", "")), str(_data.get("english_name", ""))]
	_sub_label.text = "%s  ·  %s" % [str(_data.get("occupation", "")), "、".join(PackedStringArray(ch.get("traits", []).slice(0, 3)))]
	_online_label.text = "● ONLINE  ·  决策方式：%s" % _decision_label(str(_data.get("decision_source", "rule")))
	_online_label.add_theme_color_override("font_color", UIKit.C_GREEN)
	_clear()
	match _tab:
		"status": _render_status(color)
		"memory": _render_memory()
		"schedule": _render_schedule()
		"relations": _render_relations(color)
		"actions": _render_actions()


func _decision_label(src: String) -> String:
	match src:
		"schedule": return "日程"
		"need": return "需求规则"
		"event": return "公共事件"
		"llm": return "规则 + Agent"
		_: return "规则"


func _section(title: String, color: Color = UIKit.C_TEXT2) -> void:
	var lbl := UIKit.label("── %s ──────────────────────────" % title, 14, color)
	_content.add_child(lbl)


func _kv(k: String, v: String, vcolor: Color = UIKit.C_TEXT) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	var kl := UIKit.label(k, 15, UIKit.C_TEXT2)
	kl.custom_minimum_size = Vector2(86, 0)
	row.add_child(kl)
	var vl := UIKit.label(v, 15, vcolor)
	vl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	vl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(vl)
	_content.add_child(row)


func _stat_bar(name: String, value: float, color: Color) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	var nl := UIKit.label(name, 15, UIKit.C_TEXT2)
	nl.custom_minimum_size = Vector2(70, 0)
	row.add_child(nl)
	var bar := UIKit.bar(value, 100.0, color, 300.0, 12.0)
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(bar)
	var vl := UIKit.label("%d" % int(round(value)), 15, UIKit.C_TEXT)
	row.add_child(vl)
	_content.add_child(row)


func _render_status(color: Color) -> void:
	var st: Dictionary = _data.get("state", {})
	_section("当前状态", color)
	_kv("行为", "%s（%s）" % [str(st.get("action_label", "")), str(st.get("action", ""))])
	_kv("地点", "%s / %s" % [str(st.get("scene_name", "")), str(engine_spot_name(str(st.get("target_id", ""))))])
	_kv("目标", str(st.get("goal", "")))
	_kv("原因", str(_data.get("reason", "")))
	var sep := ColorRect.new()
	sep.color = Color(0.16, 0.2, 0.34, 0.7)
	sep.custom_minimum_size = Vector2(0, 1)
	_content.add_child(sep)
	_stat_bar("精力", float(st.get("energy", 0)), UIKit.C_GREEN)
	_stat_bar("饥饿", float(st.get("hunger", 0)), UIKit.C_ORANGE)
	_stat_bar("心情", float(st.get("happiness", 0)), UIKit.C_YELLOW)
	_stat_bar("压力", float(st.get("stress", 0)), UIKit.C_DANGER)
	_stat_bar("社交", float(st.get("social_need", 0)), UIKit.C_CYAN)
	_content.add_child(UIKit.label("", 6))
	_kv("当前情绪", UIKit.emotion_label(str(st.get("emotion", "neutral"))), UIKit.C_YELLOW)
	_kv("决策方式", _decision_label(str(_data.get("decision_source", "rule"))))
	_kv("今日行动", "%d 次" % int(_data.get("today_actions", 0)))
	_kv("相关记忆", "%d 条" % int(_data.get("memory_count", 0)))
	var goals: Array = _data.get("profile", {}).get("goals", [])
	if not goals.is_empty():
		_kv("人生目标", "\n".join(PackedStringArray(goals)))
	var likes: Array = _data.get("profile", {}).get("likes", [])
	_kv("喜欢", "、".join(PackedStringArray(likes)))


func engine_spot_name(spot_id: String) -> String:
	if spot_id == "":
		return "无固定位置"
	var scene_id := WorldState.npc_scene(_npc_id)
	for sp in SceneManager.scene_data(scene_id).get("spots", []):
		if str(sp.get("id", "")) == spot_id:
			return str(sp.get("name", spot_id))
	return spot_id


func _render_memory() -> void:
	var mems: Array = _data.get("memories", [])
	_section("最近记忆（公共 + 当前会话私人记忆）", UIKit.C_PURPLE)
	if mems.is_empty():
		_content.add_child(UIKit.label("暂无记忆。", 15, UIKit.C_TEXT2))
		return
	for m in mems:
		var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), Color(0.22, 0.28, 0.46, 1.0), 8, 8)
		var vb := VBoxContainer.new()
		vb.add_theme_constant_override("separation", 3)
		card.add_child(vb)
		var top := HBoxContainer.new()
		top.add_theme_constant_override("separation", 10)
		var scope_private := str(m.get("scope", "public")) == "private"
		var sl := UIKit.label("私人记忆" if scope_private else "公共记忆", 12, UIKit.C_PINK if scope_private else UIKit.C_CYAN)
		top.add_child(sl)
		top.add_child(UIKit.label("重要度 %d/10" % int(m.get("importance", 5)), 12, UIKit.C_YELLOW))
		top.add_child(UIKit.label("第%d天" % int(m.get("game_day", 1)), 12, UIKit.C_TEXT2))
		top.add_child(UIKit.label("· " + UIKit.emotion_label(str(m.get("emotion", "neutral"))), 12, UIKit.C_TEXT2))
		var tags: Array = m.get("tags", [])
		if not tags.is_empty():
			top.add_child(UIKit.label("· #" + " #".join(PackedStringArray(tags.slice(0, 4))), 12, UIKit.C_TEXT2))
		vb.add_child(top)
		var cl := UIKit.label(str(m.get("content", "")), 15, UIKit.C_TEXT)
		cl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		cl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		vb.add_child(cl)
		_content.add_child(card)


func _render_schedule() -> void:
	_section("今日日程（基础计划，会被需求与事件动态调整）", UIKit.C_CYAN)
	for item in _data.get("schedule", []):
		var status := str(item.get("status", "upcoming"))
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var icon := "○"
		var col := UIKit.C_TEXT2
		match status:
			"done":
				icon = "✓"; col = UIKit.C_GREEN.darkened(0.2)
			"current":
				icon = "→"; col = UIKit.C_YELLOW
			"next":
				icon = "○"; col = UIKit.C_CYAN
		var il := UIKit.label(icon, 16, col)
		il.custom_minimum_size = Vector2(22, 0)
		row.add_child(il)
		var tl := UIKit.label(str(item.get("time", "")), 16, col)
		tl.custom_minimum_size = Vector2(56, 0)
		row.add_child(tl)
		var al := UIKit.label(str(item.get("action_label", item.get("action", ""))), 16, UIKit.C_TEXT if status in ["current", "next"] else UIKit.C_TEXT2)
		al.custom_minimum_size = Vector2(110, 0)
		row.add_child(al)
		var ll := UIKit.label("· %s" % str(item.get("location_name", "")), 14, UIKit.C_TEXT2)
		row.add_child(ll)
		if status == "current":
			row.add_child(UIKit.label("  ← 当前", 13, UIKit.C_YELLOW))
		elif status == "next":
			row.add_child(UIKit.label("  ← 下一步", 13, UIKit.C_CYAN))
		_content.add_child(row)


func _render_relations(color: Color) -> void:
	_section("与玩家的关系", UIKit.C_PINK)
	var pr: Variant = _data.get("player_relationship", null)
	if pr is Dictionary and not pr.is_empty():
		_relation_card(str(WorldState.npc_name(_npc_id)), str(pr.get("level", "")), pr, color)
	else:
		_content.add_child(UIKit.label("还没有和这位居民交流过。", 15, UIKit.C_TEXT2))
	_content.add_child(UIKit.label("", 6))
	_section("居民之间的关系（NPC 视角）", UIKit.C_CYAN)
	for r in _data.get("relationships", []):
		_relation_card(str(r.get("target_name", r.get("target_id", ""))), str(r.get("level", "")), r, UIKit.C_CYAN)


func _relation_card(name: String, level: String, r: Dictionary, color: Color) -> void:
	var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), Color(0.22, 0.28, 0.46, 1.0), 8, 8)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 4)
	card.add_child(vb)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 10)
	top.add_child(UIKit.label(name, 16, color))
	top.add_child(UIKit.label(level, 14, UIKit.C_YELLOW))
	top.add_child(UIKit.label("互动 %d 次" % int(r.get("interactions_count", 0)), 12, UIKit.C_TEXT2))
	vb.add_child(top)
	var grid := HBoxContainer.new()
	grid.add_theme_constant_override("separation", 12)
	vb.add_child(grid)
	for pair in [["好感", "affection", UIKit.C_PINK], ["信任", "trust", UIKit.C_CYAN], ["尊重", "respect", UIKit.C_GREEN], ["熟悉", "familiarity", UIKit.C_YELLOW], ["矛盾", "conflict", UIKit.C_DANGER]]:
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 2)
		col.add_child(UIKit.label("%s %d" % [pair[0], int(r.get(pair[1], 0))], 11, UIKit.C_TEXT2))
		col.add_child(UIKit.bar(float(r.get(pair[1], 0)), 100.0, pair[2], 80.0, 6.0))
		grid.add_child(col)
	_content.add_child(card)


func _render_actions() -> void:
	_section("行为记录（真实世界事件）", UIKit.C_YELLOW)
	var actions: Array = _data.get("actions", [])
	if actions.is_empty():
		_content.add_child(UIKit.label("暂无行为记录。", 15, UIKit.C_TEXT2))
		return
	for a in actions:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var tl := UIKit.label(str(a.get("time", "")), 13, UIKit.C_TEXT2)
		tl.custom_minimum_size = Vector2(120, 0)
		row.add_child(tl)
		var status := str(a.get("status", ""))
		var scol := UIKit.C_GREEN
		if status == "failed":
			scol = UIKit.C_DANGER
		elif status == "cancelled":
			scol = UIKit.C_TEXT2
		elif status == "started":
			scol = UIKit.C_CYAN
		var sl := UIKit.label(str(a.get("status_label", status)), 13, scol)
		sl.custom_minimum_size = Vector2(40, 0)
		row.add_child(sl)
		var lbl := UIKit.label(str(a.get("summary", "")), 14, UIKit.C_TEXT)
		lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(lbl)
		_content.add_child(row)
