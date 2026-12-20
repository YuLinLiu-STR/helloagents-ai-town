extends Control
## 移动端虚拟摇杆：触摸 / 鼠标拖动输出归一化方向到 GameManager.joystick。

const RADIUS := 52.0

var _active: bool = false
var _center: Vector2 = Vector2.ZERO
var _knob: Vector2 = Vector2.ZERO


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	custom_minimum_size = Vector2(150, 150)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var st := event as InputEventScreenTouch
		if st.pressed:
			_active = true
			_center = st.position
			_knob = st.position
		else:
			_release()
		queue_redraw()
	elif event is InputEventScreenDrag:
		var sd := event as InputEventScreenDrag
		if _active:
			_update_knob(sd.position)
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_active = true
				_center = mb.position
				_knob = mb.position
			else:
				_release()
			queue_redraw()
	elif event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if _active:
			_update_knob(mm.position)


func _update_knob(pos: Vector2) -> void:
	var off := pos - _center
	if off.length() > RADIUS:
		off = off.normalized() * RADIUS
	_knob = _center + off
	GameManager.joystick = off / RADIUS
	queue_redraw()


func _release() -> void:
	_active = false
	GameManager.joystick = Vector2.ZERO
	queue_redraw()


func _draw() -> void:
	var c := size * 0.5
	var base := _center if _active else c
	draw_circle(base, RADIUS + 6.0, Color(0.06, 0.08, 0.16, 0.55))
	draw_arc(base, RADIUS + 6.0, 0.0, TAU, 32, Color(0.0, 0.96, 1.0, 0.55), 2.0)
	draw_circle(base, RADIUS, Color(0.12, 0.16, 0.28, 0.55))
	var kp := _knob if _active else c
	draw_circle(kp, 22.0, Color(0.0, 0.96, 1.0, 0.75))
	draw_arc(kp, 22.0, 0.0, TAU, 20, Color(1.0, 1.0, 1.0, 0.7), 2.0)
