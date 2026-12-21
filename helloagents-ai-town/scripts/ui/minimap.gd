extends Control
## 右上角与手机共用场景底图。空的 preview_scene 表示跟随当前场景。

const SHORT_NAMES := {"town": "主街", "office": "公司", "cafe": "咖啡厅", "apartment": "公寓", "bar": "酒吧"}
# 标注与世界交互共用地点 ID，地形调整后会跟随地点移动。
const LANDMARKS := {
	"cafe": {"counter_01": "吧台", "cat_bed": "猫窝", "coffee_pickup": "取餐"},
	"bar": {"bar_counter": "吧台", "stage_01": "舞台", "bar_center": "舞池"},
	"office": {"server_rack": "机柜", "meeting_02": "会议区", "desk_rain": "工位", "sofa_office_01": "休息区"},
	"apartment": {"sleep_apartment": "卧室", "desk_apartment": "书桌", "kitchen": "厨房", "sofa_apartment": "客厅"},
}
const INK := Color("090F22")
const PORTRAIT_CROP := Rect2(18, 5, 92, 92)

var preview_scene := ""
var _scene := ""
var _terrain: Texture2D
var _faces: Dictionary = {}
var _scale := 1.0
var _area := Rect2()
var _clock := 0.0
var _next_draw := 0.0
var _occupied: Array[Rect2] = []


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	custom_minimum_size = Vector2(180, 130) if preview_scene == "" else Vector2(0, 240)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_clock += delta
	_next_draw -= delta
	if _next_draw <= 0.0:
		_next_draw = 0.1 if GameManager.low_performance else 0.05
		queue_redraw()


func _point(pos: Vector2) -> Vector2:
	return (_area.position + pos * _scale).round()


func _draw() -> void:
	var sid := GameManager.player_scene if preview_scene == "" else preview_scene
	var data := SceneManager.scene_data(sid)
	if data.is_empty():
		return
	if sid != _scene:
		_scene = sid
		_terrain = UIKit.texture("res://" + str(data["image"]))
	var large := preview_scene != ""
	var bounds := Rect2(Vector2.ZERO, size)
	draw_rect(bounds, INK)
	var header := 0.0 if large else 19.0
	var extent := SceneManager.scene_size(sid)
	var available := size - Vector2(4, header + 4)
	_scale = minf(available.x / extent.x, available.y / extent.y)
	_area = Rect2(((size - extent * _scale + Vector2(0, header)) * 0.5).round(), extent * _scale)
	if _terrain != null:
		draw_texture_rect(_terrain, _area, false, Color(0.91, 0.94, 1.0))
	else:
		# 缺图时仍按布局绘制通道与家具。
		for rect in data.get("walk", []):
			_draw_layout_rect(rect, Color("354665"))
		for rect in data.get("blockers", []):
			_draw_layout_rect(rect, Color("182038"))

	var residents := WorldState.npcs_in_scene(sid)
	if not large:
		var title := str(SHORT_NAMES[sid]) if sid == "office" else UIKit.scene_label(sid)
		if sid == "town":
			title = "霓虹主街"
		draw_string(ThemeDB.fallback_font, Vector2(7, 15), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UIKit.C_TEXT)
		draw_string(ThemeDB.fallback_font, Vector2(size.x - 59, 15), "居民 %d" % residents.size(), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UIKit.C_CYAN)
		if not WorldState.active_events.is_empty():
			draw_circle(Vector2(size.x - 12, 10), 3.0, UIKit.C_PINK)

	_occupied.clear()
	var here := sid == GameManager.player_scene
	var player_point := _point(GameManager.player_pos)
	if here:
		_occupied.append(Rect2(player_point - Vector2(9, 9), Vector2(18, 18)))
	for door in data.get("doors", []):
		if not door.get("available", false):
			continue
		var pos: Array = door["pos"]
		var point := _point(Vector2(pos[0], pos[1]))
		var target := str(door.get("target_scene", ""))
		_draw_door(point, target, large, sid == "town", here and player_point.distance_to(point) < 18.0)

	# 本地使用实际脚下坐标，包含插值和同地点错开的站位。
	var live := SceneManager.current_scene
	for nid in residents:
		var pos := WorldState.npc_pos(nid)
		if is_instance_valid(live) and live.scene_id == sid:
			var actor: Node2D = live.get_npc_node(nid)
			if is_instance_valid(actor):
				pos = actor.position
		_draw_resident(nid, _point(pos), large)
	if large and LANDMARKS.has(sid):
		_draw_landmarks(data, LANDMARKS[sid])
	if here:
		_draw_player(player_point, large)
	draw_rect(bounds, UIKit.C_BORDER if large else UIKit.C_CYAN.darkened(0.25), false, 1.0)


func _draw_layout_rect(coords: Array, color: Color) -> void:
	var start := _point(Vector2(coords[0], coords[1]))
	var end := _point(Vector2(coords[2], coords[3]))
	draw_rect(Rect2(start, end - start), color)


func _draw_landmarks(data: Dictionary, labels: Dictionary) -> void:
	for spot in data.get("spots", []):
		var id := str(spot.get("id", ""))
		if not labels.has(id):
			continue
		var point := _point(Vector2(spot.pos[0], spot.pos[1]))
		var text: String = labels[id]
		var width := ThemeDB.fallback_font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
		var box := Rect2(Vector2.ZERO, Vector2(width + 8, 16))
		for shift in [Vector2(0, 4), Vector2(0, -20), Vector2(-26, 2), Vector2(24, 2)]:
			box.position = (point + shift - Vector2(box.size.x / 2, 0)).round()
			if not _area.encloses(box) or not _free(box):
				continue
			draw_rect(box, Color(0.035, 0.05, 0.13, 0.88))
			draw_string(ThemeDB.fallback_font, box.position + Vector2(4, 12), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, UIKit.C_TEXT)
			_occupied.append(box)
			break


func _free(box: Rect2) -> bool:
	for taken in _occupied:
		if taken.intersects(box.grow(1.0)):
			return false
	return true


func _draw_door(point: Vector2, target: String, large: bool, town: bool, nearby: bool) -> void:
	var col := UIKit.C_GREEN
	if town and large:
		var caption := str(SHORT_NAMES.get(target, ""))
		var w := ThemeDB.fallback_font.get_string_size(caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
		var plaque := Rect2((point - Vector2(w * 0.5 + 5, 24)).round(), Vector2(w + 10, 18))
		draw_rect(plaque, INK)
		draw_rect(plaque, col.darkened(0.28), false, 1)
		draw_string(ThemeDB.fallback_font, plaque.position + Vector2(5, 13), caption, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, col)
		_occupied.append(plaque)
	if not town:
		point.y = minf(point.y, _area.end.y - 6.0)
	# 门口的金色定位环与出口分开，短线指向门的实际位置。
	if nearby:
		var side := 1.0 if _point(GameManager.player_pos).x < point.x else -1.0
		var offset := Vector2(side * (20.0 if large else 15.0), 0)
		draw_line(point, point + offset, INK, 3.0)
		draw_line(point, point + offset, col, 1.0)
		point += offset
	var radius := 5.0 if large else 3.0
	var marker := Rect2(point - Vector2.ONE * radius, Vector2.ONE * radius * 2.0)
	draw_rect(marker.grow(2), INK)
	draw_rect(marker, col, false, 2.0)
	_occupied.append(marker)


func _draw_player(point: Vector2, large: bool) -> void:
	var r := 6.0 if large else 4.0
	var gold := UIKit.C_YELLOW
	draw_circle(point, r + 2.0, INK)
	draw_circle(point, r, gold)
	draw_arc(point, r + 3.5 + sin(_clock * 4.0), 0, TAU, 24, gold, 1.5, true)
	var actor := SceneManager.current_scene
	if is_instance_valid(actor) and is_instance_valid(actor.player):
		var forward: Vector2 = {"left": Vector2.LEFT, "right": Vector2.RIGHT, "up": Vector2.UP, "down": Vector2.DOWN}[actor.player.facing]
		var base := point + forward * (r + 2.0)
		var side := forward.orthogonal() * 3.0
		draw_colored_polygon(PackedVector2Array([base - side, base + forward * 5.0, base + side]), gold)


func _pin_box(point: Vector2, diameter: float) -> Rect2:
	# 密集时把头像排到邻近空位，连线末端保留真实坐标。
	var space := Rect2(Vector2(2, _area.position.y), Vector2(size.x - 4, size.y - _area.position.y - 2))
	var box := Rect2(Vector2.ZERO, Vector2.ONE * diameter)
	for ring in [0.7, 1.55, 2.5, 3.5]:
		for direction in [Vector2.UP, Vector2.RIGHT, Vector2.LEFT, Vector2.DOWN, Vector2(1,-1), Vector2(-1,-1), Vector2(1,1), Vector2(-1,1)]:
			var origin: Vector2 = point + direction * diameter * ring - box.size * 0.5
			box.position = origin.round().clamp(space.position, space.end - box.size)
			if _free(box):
				return box
	return box


func _draw_resident(nid: String, point: Vector2, large: bool) -> void:
	var tint := WorldState.npc_color(nid)
	if not large and _scene == "town":
		draw_circle(point, 3.6, INK)
		draw_circle(point, 2.5, tint)
		return
	if not _faces.has(nid):
		_faces[nid] = UIKit.texture("res://assets/portraits/%s.png" % nid)
	var box := _pin_box(point, 24.0 if large else 16.0)
	_occupied.append(box)
	draw_line(point, box.get_center(), INK, 3.0)
	draw_line(point, box.get_center(), tint, 1.0)
	draw_circle(point, 2.8, INK)
	draw_circle(point, 1.8, tint)
	draw_rect(box.grow(1), INK)
	draw_rect(box, tint)
	draw_rect(box.grow(-1), INK)
	if _faces[nid] != null:
		draw_texture_rect_region(_faces[nid], box.grow(-2), PORTRAIT_CROP)
	else:
		draw_circle(box.get_center(), 3.0, tint)

