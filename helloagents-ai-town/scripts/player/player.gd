extends CharacterBody2D
## 玩家角色：八方向移动、碰撞滑动、动画与摄像机跟随。

const WALK_SPEED := 36.0
const RUN_SPEED := 84.0
const TIRED_SPEED := 26.0
const SHEET_PATH := "res://assets/characters/player.png"

var world_scene: Node = null
var control_enabled: bool = true
var sprite: AnimatedSprite2D
var camera: Camera2D
var facing: String = "down"
var _stride := 0.0
var _breath_time := 0.0
var _pant: Label
var _camera_tween: Tween


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite = AnimatedSprite2D.new()
	sprite.name = "AnimatedSprite2D"
	sprite.centered = true
	sprite.position = Vector2(0, -24)
	var sheet: Texture2D = load(SHEET_PATH)
	sprite.sprite_frames = SheetAnim.build_frames(sheet)
	_load_gaits(load("res://assets/characters/player_motion.png"))
	sprite.animation = "idle_down"
	sprite.play()
	add_child(sprite)

	_pant = UIKit.label("呼… 呼…", 11, GameManager.COL_TEXT)
	_pant.add_theme_color_override("font_outline_color", GameManager.COL_BG)
	_pant.add_theme_constant_override("outline_size", 4)
	_pant.z_index = 3
	_pant.visible = false
	add_child(_pant)

	camera = Camera2D.new()
	camera.name = "PlayerCamera"
	camera.zoom = Vector2(2.0, 2.0)
	camera.offset = Vector2(0, -16)
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	camera.limit_smoothed = true
	add_child(camera)


func _load_gaits(sheet: Texture2D) -> void:
	var frames := sprite.sprite_frames
	for row in SheetAnim.DIRS.size():
		for gait in ["walk", "run"]:
			var anim := "%s_%s" % [gait, SheetAnim.DIRS[row]]
			if frames.has_animation(anim):
				frames.remove_animation(anim)
			frames.add_animation(anim)
			frames.set_animation_speed(anim, 12.0)
			for i in 8:
				var at := AtlasTexture.new()
				at.atlas = sheet
				var col := i + (8 if gait == "run" else 0)
				at.region = Rect2(col * SheetAnim.FRAME_W, row * SheetAnim.FRAME_H, SheetAnim.FRAME_W, SheetAnim.FRAME_H)
				frames.add_frame(anim, at)


func setup(p_world: Node) -> void:
	world_scene = p_world
	if p_world != null:
		var sz: Vector2 = p_world.scene_size
		camera.limit_left = 0
		camera.limit_top = 0
		camera.limit_right = int(sz.x)
		camera.limit_bottom = int(sz.y)
		camera.reset_smoothing()


func set_control_enabled(enabled: bool) -> void:
	control_enabled = enabled
	if not enabled:
		_play("idle")


func accepts_input() -> bool:
	if not control_enabled or GameManager.mode != "play" or GameManager.dialogue_open or SceneManager.switching:
		return false
	var main := get_tree().current_scene
	return main == null or not main.has_method("any_panel_open") or not main.call("any_panel_open")


func look_at_actor(dir: Vector2) -> void:
	if absf(dir.x) > absf(dir.y):
		facing = "right" if dir.x > 0 else "left"
	elif not dir.is_zero_approx():
		facing = "down" if dir.y > 0 else "up"


func frame_dialogue(partner: Node2D) -> void:
	if _camera_tween != null:
		_camera_tween.kill()
	_camera_tween = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	var offset_y := -16.0
	if partner != null:
		# 镜头在室内边缘会受地图边界限制，按实际可见中心计算构图。
		var half_h := get_viewport_rect().size.y / (2.0 * camera.zoom.y)
		var center_y := clampf(position.y, half_h, maxf(half_h, camera.limit_bottom - half_h))
		var focus_y := (position.y + partner.position.y) * 0.5
		offset_y = focus_y - center_y + 82.0
	_camera_tween.tween_property(camera, "offset:y", offset_y, 0.28)


func _physics_process(delta: float) -> void:
	var dir := Vector2.ZERO
	if accepts_input():
		dir.x = Input.get_axis("move_left", "move_right") + GameManager.joystick.x
		dir.y = Input.get_axis("move_up", "move_down") + GameManager.joystick.y
		dir = dir.limit_length()
	var sprint := not GameManager.exhausted and (Input.is_action_pressed("run") or GameManager.joystick.length() > 0.9)
	var speed := RUN_SPEED if sprint else (TIRED_SPEED if GameManager.exhausted else WALK_SPEED)
	var before := position
	if dir.length() > 0.08 and world_scene != null:
		look_at_actor(dir)
		if velocity.dot(dir) < 0.0:
			velocity = Vector2.ZERO
		velocity = velocity.move_toward(dir * speed, 780.0 * delta)
		position = world_scene.move_player(position, velocity * delta, sprint)
	else:
		velocity = Vector2.ZERO

	# 动画和脚步声都跟随实际位移，撞墙后收步。
	var distance := before.distance_to(position)
	if GameManager.mode == "play" and not SceneManager.switching:
		GameManager.update_stamina(delta, distance, sprint)
	if distance > 0.001:
		var stride_length := 15.0 if sprint else 12.0
		# 每步四帧，按路程选帧。转向和切换跑走时保留落脚相位。
		sprite.speed_scale = 0.0
		_play("run" if sprint else "walk")
		var previous_foot := int(_stride)
		_stride = fmod(_stride + distance / stride_length, 2.0)
		sprite.frame = int(_stride * 4.0)
		if int(_stride) != previous_foot:
			AudioManager.play_sfx("step", 0.40 if sprint else 0.29, randf_range(0.94, 1.06))
	else:
		_stride = 0.0
		sprite.speed_scale = 1.0
		_play("idle")
	_update_breath(delta)
	GameManager.player_pos = position
	if world_scene != null:
		GameManager.player_scene = world_scene.scene_id


func _update_breath(delta: float) -> void:
	_pant.visible = GameManager.exhausted and GameManager.mode == "play" and not GameManager.dialogue_open
	if not _pant.visible:
		sprite.position.y = -24.0
		_breath_time = 0.0
		return
	_breath_time += delta
	var phase := sin(_breath_time * 9.8)
	sprite.position.y = -24.0 + roundf(phase * 1.4)
	_pant.position = Vector2(-_pant.size.x * 0.5, -65.0 + roundf(phase * 2.0))
	_pant.modulate.a = 0.8 + phase * 0.2


func _play(kind: String) -> void:
	var anim := "%s_%s" % [kind, facing]
	sprite.flip_h = kind == "idle" and facing == "left"
	if sprite.flip_h:
		anim = "idle_right"
	if sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)
