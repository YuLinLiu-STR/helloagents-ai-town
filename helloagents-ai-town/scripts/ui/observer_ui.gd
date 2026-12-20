extends Control
## 上帝观察模式 UI：实时统计、公共事件流、居民列表、跟随与自动巡游控制。

var _stat_labels: Dictionary = {}
var _events_box: VBoxContainer
var _resident_panel: PanelContainer
var _resident_list: VBoxContainer
var _selected_panel: PanelContainer
var _selected_name: Label
var _selected_info: Label
var _follow_btn: Button
var _tour_btn: Button
var _residents_btn: Button
var _refresh_timer: float = 0.0
var _events_dirty: bool = true
var _list_dirty: bool = true
var _last_live_count: int = -1
var _built: bool = false


func _ready() -> void:
	UIKit.full_rect(self)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false
	_build()
	EventBus.npc_selected.connect(_on_npc_selected)
	EventBus.follow_changed.connect(func(_n): _refresh_follow_button())
	EventBus.auto_tour_changed.connect(func(_e, _p): _refresh_tour_button())
	EventBus.stats_updated.connect(func(_s): _refresh_stats())
	EventBus.live_event.connect(func(_t): _events_dirty = true)
	EventBus.npc_speech.connect(func(_d): _events_dirty = true)
	EventBus.event_started.connect(func(_d): _events_dirty = true)
	EventBus.event_ended.connect(func(_d): _events_dirty = true)
	EventBus.mode_changed.connect(_on_mode_changed)


func _build() -> void:
	if _built:
		return
	_built = true
	# 右侧世界状态面板
	var panel := UIKit.panel(Color(0.07, 0.09, 0.18, 0.94), UIKit.C_PURPLE, 10, 12)
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.offset_left = -290.0
	panel.offset_right = -14.0
	panel.offset_top = 188.0
	panel.offset_bottom = 640.0
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(panel)
	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 5)
	panel.add_child(vb)
	vb.add_child(UIKit.label("WORLD STATUS", 16, UIKit.C_PURPLE))
	for item in [["day", "DAY"], ["time", "时间"], ["weather", "天气"], ["agents", "Active Agents"], ["working", "Working"],
			["socializing", "Socializing"], ["resting", "Resting"], ["moving", "Moving"], ["actions", "今日行动"],
			["social", "今日社交"], ["ai", "AI 服务"]]:
		var row := HBoxContainer.new()
		var kl := UIKit.label(str(item[1]), 13, UIKit.C_TEXT2)
		kl.custom_minimum_size = Vector2(112, 0)
		row.add_child(kl)
		var vl := UIKit.label("-", 14, UIKit.C_TEXT)
		vl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		vl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		row.add_child(vl)
		vb.add_child(row)
		_stat_labels[item[0]] = vl
	var sep := ColorRect.new()
	sep.color = Color(0.2, 0.25, 0.42, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	vb.add_child(sep)
	vb.add_child(UIKit.label("LIVE EVENTS", 15, UIKit.C_PINK))
	_events_box = VBoxContainer.new()
	_events_box.add_theme_constant_override("separation", 4)
	vb.add_child(_events_box)

	# 底部操作栏
	var bar := UIKit.panel(Color(0.07, 0.09, 0.18, 0.94), UIKit.C_PURPLE, 12, 8)
	bar.anchor_left = 0.5
	bar.anchor_right = 0.5
	bar.anchor_top = 1.0
	bar.anchor_bottom = 1.0
	bar.offset_left = -340.0
	bar.offset_right = 340.0
	bar.offset_top = -64.0
	bar.offset_bottom = -14.0
	bar.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(bar)
	var hb := HBoxContainer.new()
	hb.alignment = BoxContainer.ALIGNMENT_CENTER
	hb.add_theme_constant_override("separation", 8)
	bar.add_child(hb)
	_residents_btn = UIKit.button("居民", UIKit.C_CYAN, 15, 12, 6)
	_residents_btn.pressed.connect(_toggle_residents)
	hb.add_child(_residents_btn)
	var rel_btn := UIKit.button("关系", UIKit.C_PINK, 15, 12, 6)
	rel_btn.pressed.connect(func(): EventBus.open_panel.emit("relations"))
	hb.add_child(rel_btn)
	var ev_btn := UIKit.button("事件", UIKit.C_YELLOW, 15, 12, 6)
	ev_btn.pressed.connect(func(): EventBus.open_panel.emit("events"))
	hb.add_child(ev_btn)
	_follow_btn = UIKit.button("跟随", UIKit.C_GREEN, 15, 12, 6)
	_follow_btn.pressed.connect(_toggle_follow)
	hb.add_child(_follow_btn)
	var agent_btn := UIKit.button("Agent", UIKit.C_PURPLE, 15, 12, 6)
	agent_btn.pressed.connect(func():
		var nid := GameManager.selected_npc if GameManager.selected_npc != "" else GameManager.last_inspected_npc
		EventBus.inspect_npc.emit(nid))
	hb.add_child(agent_btn)
	_tour_btn = UIKit.button("自动巡游", UIKit.C_ORANGE, 15, 12, 6)
	_tour_btn.pressed.connect(_toggle_tour)
	hb.add_child(_tour_btn)

	# 选中角色信息卡
	_selected_panel = UIKit.panel(Color(0.07, 0.09, 0.18, 0.94), UIKit.C_CYAN, 10, 10)
	_selected_panel.anchor_left = 0.0
	_selected_panel.anchor_top = 1.0
	_selected_panel.anchor_bottom = 1.0
	_selected_panel.offset_left = 14.0
	_selected_panel.offset_right = 330.0
	_selected_panel.offset_top = -170.0
	_selected_panel.offset_bottom = -84.0
	_selected_panel.visible = false
	_selected_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_selected_panel)
	var sv := VBoxContainer.new()
	sv.add_theme_constant_override("separation", 4)
	_selected_panel.add_child(sv)
	_selected_name = UIKit.label("", 18, UIKit.C_CYAN)
	sv.add_child(_selected_name)
	_selected_info = UIKit.label("", 13, UIKit.C_TEXT)
	_selected_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sv.add_child(_selected_info)
	var btn_row := HBoxContainer.new()
	btn_row.add_theme_constant_override("separation", 8)
	var inspect_btn := UIKit.button("查看 Agent 面板", UIKit.C_PURPLE, 13, 10, 4)
	inspect_btn.pressed.connect(func(): EventBus.inspect_npc.emit(GameManager.selected_npc))
	btn_row.add_child(inspect_btn)
	var follow_btn2 := UIKit.button("跟随 / 取消", UIKit.C_GREEN, 13, 10, 4)
	follow_btn2.pressed.connect(_toggle_follow)
	btn_row.add_child(follow_btn2)
	sv.add_child(btn_row)

	# 居民列表
	_resident_panel = UIKit.panel(Color(0.07, 0.09, 0.18, 0.96), UIKit.C_CYAN, 10, 10)
	_resident_panel.position = Vector2(14, 190)
	_resident_panel.custom_minimum_size = Vector2(300, 0)
	_resident_panel.size = Vector2(300, 430)
	_resident_panel.visible = false
	_resident_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(_resident_panel)
	var rv := VBoxContainer.new()
	rv.add_theme_constant_override("separation", 6)
	_resident_panel.add_child(rv)
	rv.add_child(UIKit.label("居民 · 点击选中并跟随", 15, UIKit.C_CYAN))
	var rscroll := ScrollContainer.new()
	rscroll.custom_minimum_size = Vector2(276, 380)
	rscroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	rv.add_child(rscroll)
	_resident_list = VBoxContainer.new()
	_resident_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_resident_list.add_theme_constant_override("separation", 4)
	rscroll.add_child(_resident_list)


func _on_mode_changed(mode: String) -> void:
	if mode == "observe":
		_list_dirty = true
		_events_dirty = true
		_refresh_stats()
		_refresh_follow_button()
		_refresh_tour_button()
		_refresh_selected()
	else:
		_resident_panel.visible = false


func _process(delta: float) -> void:
	if not visible:
		return
	_refresh_timer -= delta
	if _refresh_timer <= 0.0:
		_refresh_timer = 0.5
		_refresh_stats()
		if _events_dirty:
			_events_dirty = false
			_rebuild_events()
		if _list_dirty:
			_list_dirty = false
			_rebuild_residents()
		_refresh_selected()
		_refresh_follow_button()
		_refresh_tour_button()


func _refresh_stats() -> void:
	if not _built:
		return
	var s: Dictionary = WorldState.stats
	var w: Dictionary = WorldState.world
	if not w.is_empty():
		_stat_labels["day"].text = "Day %02d" % int(w.get("day", 1))
		_stat_labels["time"].text = UIKit.format_time(int(w.get("hour", 0)), int(w.get("minute", 0)))
		_stat_labels["weather"].text = UIKit.weather_label(str(w.get("weather", "clear")))
	if not s.is_empty():
		_stat_labels["agents"].text = str(int(s.get("residents", 7)))
		_stat_labels["working"].text = str(int(s.get("working", 0)))
		_stat_labels["socializing"].text = str(int(s.get("socializing", 0)))
		_stat_labels["resting"].text = str(int(s.get("resting", 0)))
		_stat_labels["moving"].text = str(int(s.get("moving", 0)))
		_stat_labels["actions"].text = str(int(s.get("actions_today", 0)))
		_stat_labels["social"].text = str(int(s.get("social_today", 0)))
		var online := str(s.get("ai_mode", "demo")) == "llm"
		_stat_labels["ai"].text = "AI Online" if online else "Demo Mode"
		_stat_labels["ai"].add_theme_color_override("font_color", UIKit.C_GREEN if online else UIKit.C_YELLOW)


func _rebuild_events() -> void:
	for c in _events_box.get_children():
		c.queue_free()
	var items: Array = WorldState.live_events
	var start := maxi(0, items.size() - 7)
	for i in range(items.size() - 1, start - 1, -1):
		var e: Dictionary = items[i]
		var lbl := UIKit.label("%s  %s" % [str(e.get("time", "")), str(e.get("text", ""))], 12, UIKit.C_TEXT)
		lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lbl.custom_minimum_size = Vector2(250, 0)
		_events_box.add_child(lbl)
	if items.is_empty():
		_events_box.add_child(UIKit.label("暂无公共事件记录", 12, UIKit.C_TEXT2))


func _rebuild_residents() -> void:
	for c in _resident_list.get_children():
		c.queue_free()
	for cid in WorldState.NPC_ORDER:
		if not WorldState.npcs.has(cid):
			continue
		var n: Dictionary = WorldState.npcs[cid]
		var col := WorldState.npc_color(cid)
		var text := "%s  ·  %s\n%s  ·  %s" % [WorldState.npc_name(cid), UIKit.action_label(str(n.get("action", "idle"))),
			UIKit.emotion_label(str(n.get("emotion", "neutral"))), UIKit.scene_label(str(n.get("scene_id", "town")))]
		var b := UIKit.button(text, col, 13, 10, 6)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.pressed.connect(_on_resident_clicked.bind(cid))
		_resident_list.add_child(b)


func _on_resident_clicked(cid: String) -> void:
	GameManager.select_npc(cid)
	EventBus.npc_selected.emit(cid)
	GameManager.set_follow(cid)
	AudioManager.play_sfx("click")
	# 若该居民在其他场景，切换过去跟随
	if WorldState.npc_scene(cid) != SceneManager.current_scene_id:
		SceneManager.change_scene(WorldState.npc_scene(cid))


func _on_npc_selected(nid: String) -> void:
	_refresh_selected()
	_refresh_follow_button()
	if nid != "":
		AudioManager.play_sfx("click")


func _refresh_selected() -> void:
	var nid := GameManager.selected_npc
	if nid == "" or not WorldState.npcs.has(nid):
		_selected_panel.visible = false
		return
	_selected_panel.visible = true
	var n: Dictionary = WorldState.npcs[nid]
	var col := WorldState.npc_color(nid)
	_selected_panel.add_theme_stylebox_override("panel", UIKit.stylebox(Color(0.07, 0.09, 0.18, 0.94), col, 10, 10))
	_selected_name.text = WorldState.npc_name(nid)
	_selected_name.add_theme_color_override("font_color", col.lightened(0.2))
	_selected_info.text = "行为：%s\n情绪：%s  ·  位置：%s" % [UIKit.action_label(str(n.get("action", "idle"))),
		UIKit.emotion_label(str(n.get("emotion", "neutral"))), UIKit.scene_label(str(n.get("scene_id", "town")))]


func _toggle_residents() -> void:
	_resident_panel.visible = not _resident_panel.visible
	if _resident_panel.visible:
		_list_dirty = true
		_rebuild_residents()
	AudioManager.play_sfx("click")


func _toggle_follow() -> void:
	var nid := GameManager.selected_npc
	if nid == "":
		nid = GameManager.observer_follow
	if nid == "":
		# 没有选中时，选择当前场景中的第一位居民
		var in_scene := WorldState.npcs_in_scene(SceneManager.current_scene_id)
		if in_scene.is_empty():
			return
		nid = str(in_scene[0])
		GameManager.select_npc(nid)
		EventBus.npc_selected.emit(nid)
	if GameManager.observer_follow == nid:
		GameManager.set_follow("")
	else:
		GameManager.set_follow(nid)
		if WorldState.npc_scene(nid) != SceneManager.current_scene_id:
			SceneManager.change_scene(WorldState.npc_scene(nid))
	AudioManager.play_sfx("click")


func _refresh_follow_button() -> void:
	if _follow_btn == null:
		return
	var f := GameManager.observer_follow
	if f == "":
		_follow_btn.text = "跟随"
	else:
		_follow_btn.text = "跟随中：%s" % WorldState.npc_name(f)


func _toggle_tour() -> void:
	AudioManager.play_sfx("click")
	if GameManager.auto_tour:
		if GameManager.auto_tour_paused:
			GameManager.set_auto_tour(true, false)
		else:
			GameManager.set_auto_tour(false, false)
	else:
		if GameManager.mode != "observe":
			GameManager.set_mode("observe")
		GameManager.set_auto_tour(true, false)


func _refresh_tour_button() -> void:
	if _tour_btn == null:
		return
	if GameManager.auto_tour and not GameManager.auto_tour_paused:
		_tour_btn.text = "自动巡游：进行中"
	elif GameManager.auto_tour and GameManager.auto_tour_paused:
		_tour_btn.text = "自动巡游：已暂停（点击恢复）"
	else:
		_tour_btn.text = "自动巡游"
