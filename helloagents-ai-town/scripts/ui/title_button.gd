extends Button
## 标题页专用的切角霓虹按钮。使用原生按钮处理鼠标、触屏和键盘。

const INK := Color("07162d")
const CYAN := Color("46f5ff")
const LILAC := Color("c69aff")
var _primary: bool


func _init(primary: bool) -> void:
	_primary = primary
	custom_minimum_size = Vector2(346, 60)
	focus_mode = Control.FOCUS_ALL
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	for state in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())
	var ink := INK if primary else Color("f1eaff")
	var caption := UIKit.label("进入小镇" if primary else "观察世界", 26, ink)
	caption.position = Vector2(82, 0)
	caption.size = Vector2(118, 60)
	caption.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	caption.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(caption)
	var code := UIKit.label("PLAY" if primary else "OBSERVE", 18, INK if primary else LILAC)
	code.position = Vector2(216, 1)
	code.size = Vector2(84, 60)
	code.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	code.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(code)
	accessibility_name = caption.text


func _plate(inset: float, offset: float, color: Color) -> void:
	var x := size.x - inset
	var y := size.y - inset + offset
	var top := inset + offset
	var cut := 12.0 - inset * 0.5
	draw_colored_polygon(PackedVector2Array([
		Vector2(inset, top + cut), Vector2(inset + cut, top),
		Vector2(x, top), Vector2(x, y - cut),
		Vector2(x - cut, y), Vector2(inset, y)
	]), color)


func _draw() -> void:
	var active := (is_hovered() or has_focus()) and not disabled
	var accent := CYAN if _primary else LILAC
	var ink := INK if _primary else accent
	var fill := Color("42e6f1") if _primary else Color("171435")
	var offset := 3.0 if is_pressed() else 0.0
	modulate = Color(0.67, 0.68, 0.8) if disabled else Color.WHITE
	if active:
		_plate(-5, 0, Color(accent, 0.18))
		fill = Color("89ffff") if _primary else Color("422865")
	_plate(0, 4, Color("08617c") if _primary else Color("55377d"))
	_plate(0, offset, Color.WHITE if active else accent)
	_plate(2, offset, fill)
	draw_rect(Rect2(14, offset + 2, 330, 2), Color(1, 1, 1, 0.48 if _primary else 0.13))
	draw_rect(Rect2(2, offset + 54, 328, 4), Color(0.06, 0.12, 0.32, 0.16))
	draw_rect(Rect2(200, offset + 19, 2, 22), Color(ink, 0.4))
	# 像素播放键与观察眼
	if _primary:
		for i in range(-4, 5):
			draw_rect(Rect2(42, 29 + 3 * i, 3 * (6 - absi(i)), 3), ink)
	else:
		for i in range(-3, 4):
			var edge := 15 - absi(i) * 3
			draw_rect(Rect2(51 - edge, 29 + i * 3, 2 * edge, 3), ink)
			if absi(i) < 3:
				draw_rect(Rect2(57 - edge, 29 + i * 3, 2 * edge - 12, 3), fill)
		draw_rect(Rect2(47, 26, 8, 9), ink)
	for i in 3:
		var x := 303 + i * 7 + (4 if active else 0)
		draw_line(Vector2(x, 36), Vector2(x + 6, 24), Color(ink, 0.3 + i * 0.25), 3)

