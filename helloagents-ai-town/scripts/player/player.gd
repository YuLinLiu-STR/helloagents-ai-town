extends CharacterBody2D
## 玩家角色：八方向移动、碰撞滑动、动画与摄像机跟随。

const WALK_SPEED := 100.0
const RUN_SPEED := 165.0
const SHEET_PATH := "res://assets/characters/player.png"

var world_scene: Node = null
var control_enabled: bool = true
var sprite: AnimatedSprite2D
var camera: Camera2D
var facing: String = "down"
var _step_timer: float = 0.0


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	sprite = AnimatedSprite2D.new()
	sprite.name = "AnimatedSprite2D"
	sprite.centered = true
	sprite.position = Vector2(0, -24)
	var sheet: Texture2D = load(SHEET_PATH)
	sprite.sprite_frames = SheetAnim.build_frames(sheet)
	sprite.animation = "idle_down"
	sprite.play()
	add_child(sprite)

	camera = Camera2D.new()
	camera.name = "PlayerCamera"
	camera.zoom = Vector2(2.0, 2.0)
	camera.offset = Vector2(0, -16)
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	camera.limit_smoothed = true
	add_child(camera)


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


func _physics_process(delta: float) -> void:
	var dir := Vector2.ZERO
	var can_move := control_enabled and GameManager.mode == "play" and not GameManager.dialogue_open
	if can_move:
		dir.x = Input.get_axis("move_left", "move_right") + GameManager.joystick.x
		dir.y = Input.get_axis("move_up", "move_down") + GameManager.joystick.y
		if dir.length() > 1.0:
			dir = dir.normalized()
	var running := Input.is_action_pressed("run") or GameManager.joystick.length() > 0.9
	var speed := RUN_SPEED if running else WALK_SPEED

	if dir.length() > 0.08 and world_scene != null:
		var motion := dir * speed * delta
		var nx: float = position.x + motion.x
		if world_scene.can_walk(Vector2(nx, position.y)):
			position.x = nx
		var ny: float = position.y + motion.y
		if world_scene.can_walk(Vector2(position.x, ny)):
			position.y = ny
		if absf(dir.x) > absf(dir.y):
			facing = "right" if dir.x > 0.0 else "left"
		else:
			facing = "down" if dir.y > 0.0 else "up"
		_play("walk")
		_step_timer -= delta
		if _step_timer <= 0.0:
			_step_timer = 0.32 if not running else 0.22
			AudioManager.play_sfx("step", 0.35, randf_range(0.9, 1.15))
	else:
		_play("idle")
	GameManager.player_pos = position
	GameManager.player_scene = world_scene.scene_id if world_scene != null else GameManager.player_scene


func _play(kind: String) -> void:
	var anim := "%s_%s" % [kind, facing]
	if sprite.animation != anim or not sprite.is_playing():
		sprite.play(anim)
