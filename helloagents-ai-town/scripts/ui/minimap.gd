extends Control
## 小地图：小镇缩略图 + 玩家 / 居民 / 事件标记；室内场景显示房间轮廓。

var _town_tex: Texture2D
var _blink: float = 0.0


func _ready() -> void:
	_town_tex = UIKit.texture("res://assets/tilesets/town_bg.png")
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_contents = true
	custom_minimum_size = Vector2(180, 130)


func _process(delta: float) -> void:
	_blink += delta
	if visible:
		queue_redraw()


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	draw_rect(r, Color("0C1224"))
	var scene_id := GameManager.player_scene
	if scene_id == "town" and _town_tex != null:
		draw_texture_rect(_town_tex, r, false, Color(0.86, 0.9, 1.0, 0.95))
		var town_size := Vector2(2048.0, 1536.0)
		for nid in WorldState.npcs_in_scene("town"):
			var np := WorldState.npc_pos(nid)
			var sp := Vector2(np.x / town_size.x * size.x, np.y / town_size.y * size.y)
			var col := WorldState.npc_color(nid)
			draw_circle(sp, 3.2, col)
			draw_arc(sp, 5.0, 0.0, TAU, 10, Color(col.r, col.g, col.b, 0.5), 1.0)
		var pp := Vector2(GameManager.player_pos.x / town_size.x * size.x, GameManager.player_pos.y / town_size.y * size.y)
		draw_circle(pp, 4.0, Color("FFD166"))
		draw_arc(pp, 7.0 + sin(_blink * 4.0) * 1.6, 0.0, TAU, 16, Color("FFD166"), 1.5)
		if not WorldState.active_events.is_empty():
			var ec := Vector2(size.x * 0.5, size.y * 0.5)
			var pulse := 6.0 + sin(_blink * 5.0) * 2.0
			draw_arc(ec, pulse, 0.0, TAU, 16, Color("FF4FA3"), 2.0)
			draw_circle(ec, 3.0, Color("FF4FA3"))
	else:
		var sz := SceneManager.scene_size(scene_id)
		if sz.x <= 0.0:
			sz = Vector2(960.0, 640.0)
		var inner := Rect2(10, 22, size.x - 20, size.y - 32)
		draw_rect(inner, Color("1B2342"))
		draw_rect(inner, Color("2E3C60"), false, 1.0)
		for nid in WorldState.npcs_in_scene(scene_id):
			var np2 := WorldState.npc_pos(nid)
			var sp2 := inner.position + Vector2(np2.x / sz.x * inner.size.x, np2.y / sz.y * inner.size.y)
			draw_circle(sp2, 3.2, WorldState.npc_color(nid))
		var pp2 := inner.position + Vector2(GameManager.player_pos.x / sz.x * inner.size.x, GameManager.player_pos.y / sz.y * inner.size.y)
		draw_circle(pp2, 4.0, Color("FFD166"))
		draw_arc(pp2, 7.0 + sin(_blink * 4.0) * 1.6, 0.0, TAU, 16, Color("FFD166"), 1.5)
		draw_string(ThemeDB.fallback_font, Vector2(8, 16), UIKit.scene_label(scene_id), HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("91A2C6"))
	draw_rect(r, Color("00F5FF"), false, 2.0)
