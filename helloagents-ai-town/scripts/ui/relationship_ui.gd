extends Control
## 社会关系面板：玩家与居民的多维关系 + 居民之间的关系网络图。

class RelationGraph extends Control:
	var relations: Array = []
	var npc_order: Array = ["zero", "rain", "chen", "summer", "m07", "echo", "pixel"]
	var selected_id: String = ""
	var _t: float = 0.0

	func _process(delta: float) -> void:
		_t += delta
		if visible:
			queue_redraw()

	func _node_pos(i: int) -> Vector2:
		var n := npc_order.size()
		var cx := size.x * 0.5
		var cy := size.y * 0.5 + 4.0
		var rx := size.x * 0.34
		var ry := size.y * 0.34
		var ang := -PI * 0.5 + TAU * float(i) / float(n)
		return Vector2(cx + cos(ang) * rx, cy + sin(ang) * ry)

	func _draw() -> void:
		var font := ThemeDB.fallback_font
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.07, 0.14, 0.85))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.18, 0.24, 0.4, 1.0), false, 1.0)
		# 网格装饰
		for i in range(1, 5):
			draw_arc(size * 0.5, size.x * 0.1 * i, 0.0, TAU, 40, Color(0.15, 0.2, 0.36, 0.35), 1.0)
		var idx: Dictionary = {}
		for i in npc_order.size():
			idx[str(npc_order[i])] = i
		# 关系边（双向取平均，避免重复绘制）
		var drawn: Dictionary = {}
		for r in relations:
			var s := str(r.get("source_id", ""))
			var t := str(r.get("target_id", ""))
			if not idx.has(s) or not idx.has(t) or s == t:
				continue
			var key := s + "|" + t if s < t else t + "|" + s
			if drawn.has(key):
				continue
			drawn[key] = true
			# 找反向关系做平均
			var aff := float(r.get("affection", 0))
			var conf := float(r.get("conflict", 0))
			for r2 in relations:
				if str(r2.get("source_id", "")) == t and str(r2.get("target_id", "")) == s:
					aff = (aff + float(r2.get("affection", 0))) * 0.5
					conf = maxf(conf, float(r2.get("conflict", 0)))
					break
			var p1 := _node_pos(int(idx[s]))
			var p2 := _node_pos(int(idx[t]))
			if conf >= 25.0:
				draw_dashed_line(p1, p2, Color(1.0, 0.39, 0.49, 0.55), 2.0, 8.0)
			elif aff >= 40.0:
				var strength := clampf((aff - 40.0) / 50.0, 0.0, 1.0)
				var col := Color("FF4FA3").lerp(Color("00F5FF"), 1.0 - strength)
				col.a = 0.3 + 0.55 * strength
				draw_line(p1, p2, col, 1.0 + strength * 3.0, true)
		# 节点
		for i in npc_order.size():
			var nid := str(npc_order[i])
			var p := _node_pos(i)
			var col := WorldState.npc_color(nid)
			var is_sel := nid == selected_id
			if is_sel:
				draw_arc(p, 26.0 + sin(_t * 4.0) * 2.0, 0.0, TAU, 28, col, 2.5)
			draw_circle(p, 20.0, Color(0.06, 0.08, 0.16, 1.0))
			draw_circle(p, 16.0, col.darkened(0.25))
			draw_arc(p, 16.0, 0.0, TAU, 24, col, 2.0)
			var name := WorldState.npc_name(nid)
			draw_string(font, p + Vector2(-30, 36), name, HORIZONTAL_ALIGNMENT_CENTER, 60, 13, Color("E4ECFF"))
		# 图例
		draw_string(font, Vector2(10, 18), "实线：好感越高越粗  虚线：存在矛盾", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("91A2C6"))


var _panel: PanelContainer
var _player_list: VBoxContainer
var _graph: RelationGraph
var _hint_label: Label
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

	_panel = UIKit.panel(Color(0.065, 0.085, 0.17, 0.98), UIKit.C_PINK, 12, 16)
	_panel.anchor_left = 0.5
	_panel.anchor_right = 0.5
	_panel.anchor_top = 0.5
	_panel.anchor_bottom = 0.5
	_panel.offset_left = -480.0
	_panel.offset_right = 480.0
	_panel.offset_top = -336.0
	_panel.offset_bottom = 336.0
	add_child(_panel)

	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	_panel.add_child(root)

	var header := HBoxContainer.new()
	root.add_child(header)
	header.add_child(UIKit.label("社会关系网络", 24, UIKit.C_PINK))
	header.add_child(UIKit.label("  RELATIONSHIPS", 14, UIKit.C_TEXT2))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header.add_child(sp)
	var close_btn := UIKit.button("关闭 [Esc]", UIKit.C_TEXT2, 13, 10, 4)
	close_btn.pressed.connect(close)
	header.add_child(close_btn)

	var sep := ColorRect.new()
	sep.color = Color(0.2, 0.25, 0.42, 0.8)
	sep.custom_minimum_size = Vector2(0, 1)
	root.add_child(sep)

	var body := HBoxContainer.new()
	body.add_theme_constant_override("separation", 14)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	root.add_child(body)

	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(420, 0)
	left.add_theme_constant_override("separation", 6)
	body.add_child(left)
	left.add_child(UIKit.label("你与居民的关系", 16, UIKit.C_YELLOW))
	var lscroll := ScrollContainer.new()
	lscroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	lscroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(lscroll)
	_player_list = VBoxContainer.new()
	_player_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_player_list.add_theme_constant_override("separation", 6)
	lscroll.add_child(_player_list)

	var right := VBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_theme_constant_override("separation", 6)
	body.add_child(right)
	right.add_child(UIKit.label("居民之间的关系（NPC 公共网络）", 16, UIKit.C_CYAN))
	_graph = RelationGraph.new()
	_graph.custom_minimum_size = Vector2(480, 430)
	_graph.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_graph.selected_id = GameManager.selected_npc
	right.add_child(_graph)
	_hint_label = UIKit.label("", 13, UIKit.C_TEXT2)
	right.add_child(_hint_label)


func open() -> void:
	visible = true
	AudioManager.play_sfx("open")
	_graph.selected_id = GameManager.selected_npc
	_refresh()


func close() -> void:
	visible = false


func _refresh() -> void:
	if _loading:
		return
	_loading = true
	var res: Dictionary = await NetworkManager.api_get("/api/v1/relationships")
	_loading = false
	if not visible:
		return
	_clear_player()
	if not bool(res.get("success", false)):
		_hint_label.text = "读取关系数据失败"
		return
	var d: Dictionary = res.get("data", {})
	_graph.relations = d.get("public", [])
	_graph.queue_redraw()
	var player_rels: Array = d.get("player", [])
	_hint_label.text = "已公开的居民关系共 %d 条 · 与你有交集的居民 %d 位" % [_graph.relations.size(), player_rels.size()]
	if player_rels.is_empty():
		var hint := UIKit.wrapped_label("你还没有和居民建立关系。\n去和他们交谈、送一份小礼物，关系会随着真实互动而变化。", 15, UIKit.C_TEXT2, 380.0)
		_player_list.add_child(hint)
		return
	var by_id: Dictionary = {}
	for r in player_rels:
		by_id[str(r.get("npc_id", ""))] = r
	for nid in WorldState.NPC_ORDER:
		if not by_id.has(nid):
			continue
		_player_list.add_child(_make_card(nid, by_id[nid]))


func _clear_player() -> void:
	for c in _player_list.get_children():
		c.queue_free()


func _make_card(nid: String, r: Dictionary) -> Control:
	var col := WorldState.npc_color(nid)
	var card := UIKit.panel(Color(0.09, 0.11, 0.21, 0.95), col.darkened(0.2), 8, 8)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 10)
	card.add_child(hb)
	var av := TextureRect.new()
	av.texture = UIKit.texture("res://assets/portraits/%s.png" % nid)
	av.custom_minimum_size = Vector2(52, 52)
	av.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	av.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	av.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	hb.add_child(av)
	var vb := VBoxContainer.new()
	vb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	vb.add_theme_constant_override("separation", 3)
	hb.add_child(vb)
	var top := HBoxContainer.new()
	top.add_child(UIKit.label(WorldState.npc_name(nid), 17, col.lightened(0.15)))
	top.add_child(UIKit.label("  %s" % str(r.get("level", "认识")), 14, UIKit.C_YELLOW))
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(sp)
	top.add_child(UIKit.label("互动 %d 次" % int(r.get("interactions_count", 0)), 12, UIKit.C_TEXT2))
	vb.add_child(top)
	for pair in [["好感", "affection", UIKit.C_PINK], ["信任", "trust", UIKit.C_CYAN], ["尊重", "respect", UIKit.C_GREEN], ["熟悉", "familiarity", UIKit.C_YELLOW], ["矛盾", "conflict", UIKit.C_DANGER]]:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		var nl := UIKit.label(str(pair[0]), 12, UIKit.C_TEXT2)
		nl.custom_minimum_size = Vector2(34, 0)
		row.add_child(nl)
		var bar := UIKit.bar(float(r.get(pair[1], 0)), 100.0, pair[2], 220.0, 8.0)
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(bar)
		var vl := UIKit.label("%d" % int(r.get(pair[1], 0)), 12, UIKit.C_TEXT)
		vl.custom_minimum_size = Vector2(28, 0)
		row.add_child(vl)
		vb.add_child(row)
	return card
