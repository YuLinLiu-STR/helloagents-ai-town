extends Control
## 以原画像素为坐标，雨丝、楼顶航标和天台积水在窗口变化时保持对齐。

const SKYLINE := preload("res://assets/ui/title_city.png")
const RESIDENTS := preload("res://assets/ui/title_residents.png")
const READER := preload("res://assets/ui/title_reader.png")
const READER_SCALE := 2.93
const HIP := Vector2(60, 98)
const GLOW := preload("res://assets/effects/light_radial.png")
const BEACONS := [Vector2(286, 59), Vector2(410, 141), Vector2(561, 406),
	Vector2(1307, 311), Vector2(1414, 79), Vector2(1625, 30)]
var _book := preload("res://scripts/ui/title_book.gd").new(self)
var closing := false
var page := 0.0
var framing := 0.0
var _time := 0.0
var _drift := Vector2.ZERO


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS
	set_process(not GameManager.low_performance)


func _process(delta: float) -> void:
	_time += delta
	var pointer := (get_local_mouse_position() / size - Vector2(0.5, 0.5)).limit_length(0.6)
	_drift = _drift.lerp(pointer * 12.0, 1.0 - exp(-3.0 * delta))
	queue_redraw()


func _draw() -> void:
	var extent := SKYLINE.get_size()
	# 保留酒店的最高层房间与玩家脚下空间。
	var zoom := (size + Vector2(22, 16)) / extent
	zoom.x = minf(maxf(zoom.x, zoom.y), size.x / 1620.0)
	zoom.y = maxf(zoom.y, minf(zoom.x, size.y / 860.0))
	var shift := _drift + Vector2(sin(_time * 0.23) * 3.0, 0)
	var origin := ((size - extent * zoom) * 0.5 + shift).round()
	# 开始时推近掌上的书，限制画面边缘，避免不同宽高比露底。
	var close_zoom := zoom * 1.62
	var close_origin := (size * Vector2(0.55, 0.50) - Vector2(1218, 661) * close_zoom).clamp(
		size - extent * close_zoom, Vector2.ZERO)
	origin = origin.lerp(close_origin, framing)
	zoom = zoom.lerp(close_zoom, framing)
	draw_set_transform(origin, 0.0, zoom)
	draw_texture(SKYLINE, Vector2.ZERO)
	_draw_cast(origin, zoom)
	draw_set_transform(origin, 0, zoom)
	if GameManager.low_performance:
		return
	for i in BEACONS.size():
		var strength := pow(maxf(0.0, cos(_time * 2.6 + i * 1.4)), 5.0)
		draw_texture_rect(GLOW, Rect2(BEACONS[i] - Vector2(39, 39), Vector2(78, 78)),
			false, Color(1.0, 0.12, 0.35, strength * 0.74))
	var pulse := 0.23 + 0.09 * sin(_time * 1.7)
	draw_texture_rect(GLOW, Rect2(90, 64, 242, 464), false, Color(0.0, 0.8, 1.0, pulse))
	draw_texture_rect(GLOW, Rect2(1330, 154, 268, 492), false, Color(1.0, 0.0, 0.44, 0.46 - pulse))
	# 天台上逐渐扩散的雨点倒影
	for i in 24:
		var t := fposmod(_time * 1.65 + i * 0.37, 1.0)
		var p := Vector2(334 + (i * 239) % 1030, 842 + (i * 37) % 98)
		var tint := Color("94edff") if p.x < 870 else Color("ff9edb")
		draw_set_transform((origin + p * zoom).round(), 0, zoom * Vector2(1, 0.2))
		draw_arc(Vector2.ZERO, 3 + t * 16, 0, TAU, 12, Color(tint, 0.42 * (1.0 - t)), 5.0)
	# 两层雨丝以不同速度穿过镜头，前景层稍亮。
	draw_set_transform(Vector2.ZERO)
	for i in 172:
		var near := i % 4 == 0
		var speed := 680.0 if near else 405.0
		var y := fposmod(i * 137.7 + _time * speed, size.y + 24.0)
		var x := fposmod(i * 293.2 - _time * speed * 0.15, size.x)
		var length := 18.0 if near else 10.0
		draw_line(Vector2(x, y), Vector2(x + length * 0.15, y - length),
			Color(0.66, 0.8, 1, 0.29 if near else 0.17), 1.6 if near else 1.0)


func _draw_cast(origin: Vector2, zoom: Vector2) -> void:
	# 小雨在咖啡馆玻璃后面。保留玻璃反光与前景窗棂的遮挡。
	draw_texture_rect_region(RESIDENTS, Rect2(208, 600, 84, 83), Rect2(22, 35, 678, 669))
	draw_texture_rect_region(SKYLINE, Rect2(218, 590, 8, 96), Rect2(218, 590, 8, 96))
	draw_texture_rect_region(SKYLINE, Rect2(284, 590, 8, 96), Rect2(284, 590, 8, 96))
	draw_rect(Rect2(226, 596, 58, 86), Color(1.0, 0.63, 0.4, 0.09))
	draw_line(Vector2(234, 652), Vector2(252, 598), Color(1, 0.92, 0.86, 0.15), 3)

	# 林零站在酒店最高一层的窗内。半身藏在窗台后，头部绕领口转动。
	var cycle := fmod(_time, 8.0)
	var glance := smoothstep(4.5, 5.1, cycle) - smoothstep(6.1, 6.85, cycle)
	var neck := Vector2(1612, 284)
	var angle := deg_to_rad(lerpf(-30.0, 5.0, glance))
	var indoor := zoom * 0.60
	draw_set_transform(origin + neck * zoom, angle, indoor)
	draw_texture_rect_region(RESIDENTS, Rect2(-23, -35, 39, 37), Rect2(1604, 120, 494, 460))
	draw_set_transform(origin + neck * zoom, 0, indoor)
	draw_texture_rect_region(RESIDENTS, Rect2(-25, -3, 40, 38), Rect2(962, 18, 250, 241))
	draw_texture_rect(GLOW, Rect2(-43, -16, 52, 54), false, Color(0.1, 0.96, 1, 0.64 - glance * 0.25))
	draw_set_transform(origin, 0, zoom)
	draw_rect(Rect2(1596, 263, 26, 40), Color(1.0, 0.65, 0.49, 0.10))
	for frame in [Rect2(1621, 260, 4, 47), Rect2(1595, 303, 31, 5), Rect2(1595, 258, 31, 5)]:
		draw_texture_rect_region(SKYLINE, frame, frame)

	# 腰靠横杆，鞋底落在天台。角色和书使用同一个像素网格。
	var actor_scale := Vector2.ONE * minf(zoom.y, zoom.x * 1.06) * READER_SCALE
	var rail := origin + Vector2(1243, 735) * zoom
	draw_set_transform((rail - HIP * actor_scale).round(), 0, actor_scale)
	draw_rect(Rect2(32, 144, 52, 3), Color(0.02, 0.01, 0.09, 0.66))
	draw_rect(Rect2(36, 147, 43, 2), Color(0.02, 0.01, 0.09, 0.52))
	draw_texture(READER, Vector2.ZERO)
	_book.draw(closing, page)
	if framing == 0 and not GameManager.low_performance and fmod(_time + 1.7, 4.8) < 0.14:
		for x in [45, 59]:
			draw_rect(Rect2(x - 1, 57, 5, 5), Color("ffdbb2"))
			draw_rect(Rect2(x - 1, 60, 5, 1), Color("20162e"))
	if not GameManager.low_performance:
		for side in 2:
			var tip := Vector2(3, 40) if side == 0 else Vector2(117, 40)
			var tint := Color("8deaff") if side == 0 else Color("ff98e7")
			var age := fposmod(_time + 0.56 * side, 1.65 + 0.14 * side)
			if age < 0.9:
				var point := tip + Vector2(-3, 58) * age * age
				draw_rect(Rect2(point.round(), Vector2(1, 1 + floorf(age * 3))), Color(tint, 0.86 - age))
