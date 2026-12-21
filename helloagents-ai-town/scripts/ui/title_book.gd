extends RefCounted
## 同步绘制头部、围巾、持书手和书页。每组 8 列 × 6 行，共 48 帧。
const FRAMES := preload("res://assets/ui/title_reading.png")
const FRAME_SIZE := Vector2(120, 148)
var _canvas: CanvasItem


func _init(canvas: CanvasItem) -> void:
	_canvas = canvas


func draw(close: bool, progress: float) -> void:
	var step := roundi(clampf(progress, 0, 1) * 47)
	var source := Rect2(Vector2(step % 8, floori(step / 8.0) + int(close) * 6) * FRAME_SIZE, FRAME_SIZE)
	_canvas.draw_texture_rect_region(FRAMES, Rect2(Vector2.ZERO, FRAME_SIZE), source)

