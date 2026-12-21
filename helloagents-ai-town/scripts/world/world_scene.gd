class_name WorldScene
extends Node2D
## 世界场景基类：负责背景、光照、天气、玩家、NPC 同步与交互检测。

const NPC_SCENE := preload("res://scenes/characters/npc.tscn")
const PLAYER_SCENE := preload("res://scenes/characters/player.tscn")
const LIGHT_TEX := preload("res://assets/effects/light_radial.png")
const RAIN_TEX := preload("res://assets/effects/rain_drop.png")

const INTERIOR_LIGHTS := {
	"office": [
		{"pos": Vector2(120, 46), "color": "#CFF8FF", "scale": 2.2, "energy": 0.42},
		{"pos": Vector2(360, 46), "color": "#CFF8FF", "scale": 2.2, "energy": 0.42},
		{"pos": Vector2(600, 46), "color": "#CFF8FF", "scale": 2.2, "energy": 0.42},
		{"pos": Vector2(840, 46), "color": "#CFF8FF", "scale": 2.2, "energy": 0.42},
		{"pos": Vector2(760, 190), "color": "#00F5FF", "scale": 2.2, "energy": 0.62},
		{"pos": Vector2(122, 300), "color": "#00F5FF", "scale": 0.9, "energy": 0.34},
		{"pos": Vector2(338, 300), "color": "#FF4FA3", "scale": 0.9, "energy": 0.34},
		{"pos": Vector2(554, 300), "color": "#FFD166", "scale": 0.9, "energy": 0.34},
		{"pos": Vector2(770, 300), "color": "#A66CFF", "scale": 0.9, "energy": 0.34},
		{"pos": Vector2(630, 500), "color": "#FFD166", "scale": 1.2, "energy": 0.4},
		{"pos": Vector2(480, 600), "color": "#65F7AD", "scale": 0.7, "energy": 0.3},
	],
	"cafe": [
		{"pos": Vector2(110, 58), "color": "#FFD166", "scale": 1.9, "energy": 0.62},
		{"pos": Vector2(250, 58), "color": "#FFD166", "scale": 1.9, "energy": 0.62},
		{"pos": Vector2(420, 58), "color": "#FFD166", "scale": 1.9, "energy": 0.6},
		{"pos": Vector2(580, 58), "color": "#FFD166", "scale": 1.9, "energy": 0.62},
		{"pos": Vector2(740, 58), "color": "#FFD166", "scale": 1.9, "energy": 0.62},
		{"pos": Vector2(740, 124), "color": "#FFD166", "scale": 1.0, "energy": 0.4},
		{"pos": Vector2(752, 470), "color": "#4DA8FF", "scale": 0.9, "energy": 0.32},
		{"pos": Vector2(192, 180), "color": "#FFD166", "scale": 1.3, "energy": 0.45},
	],
	"apartment": [
		{"pos": Vector2(198, 168), "color": "#FFD166", "scale": 1.6, "energy": 0.7},
		{"pos": Vector2(572, 96), "color": "#FFD166", "scale": 1.4, "energy": 0.58},
		{"pos": Vector2(320, 54), "color": "#6C8CFF", "scale": 1.8, "energy": 0.34},
		{"pos": Vector2(120, 300), "color": "#FFD166", "scale": 1.1, "energy": 0.36},
	],
	"bar": [
		{"pos": Vector2(560, 130), "color": "#FF4FA3", "scale": 1.8, "energy": 0.68},
		{"pos": Vector2(650, 130), "color": "#A66CFF", "scale": 1.8, "energy": 0.68},
		{"pos": Vector2(740, 130), "color": "#00F5FF", "scale": 1.8, "energy": 0.58},
		{"pos": Vector2(192, 178), "color": "#A66CFF", "scale": 1.6, "energy": 0.55},
		{"pos": Vector2(420, 376), "color": "#FFD166", "scale": 0.8, "energy": 0.42},
		{"pos": Vector2(620, 396), "color": "#FFD166", "scale": 0.8, "energy": 0.42},
	],
}

const OBJECT_TEXTS := {
	"coffee": "咖啡机发出温暖的嗡鸣，空气里都是咖啡香。",
	"work": "屏幕上滚动着代码与数据，工位还留着余温。",
	"computer": "终端上显示着 NEON TECH 的内部任务列表。",
	"inspect": "你仔细看了看，记下了上面的信息。",
	"discuss": "白板上写满了流程图和待办事项。",
	"drink": "饮水机咕噜响了一声，水是凉的。",
	"eat": "桌上有刚出炉的点心香气。",
	"meeting": "全息投影在桌面上缓缓旋转，会议记录还在更新。",
	"music": "舞台上的合成器还亮着待机的灯。",
	"rest": "这里看起来很舒服，适合歇一会儿。",
	"sleep": "床铺整整齐齐的。",
	"read": "桌上摊开着一本关于人工智能的书。",
	"cat": "猫窝里有一根会发光的逗猫棒。",
}

var scene_id: String = "town"
var spawn_spot: String = ""
var data: Dictionary = {}
var scene_size: Vector2 = Vector2(2048, 1536)
var indoor: bool = false

var bg: Sprite2D
var glow_sprite: Sprite2D
var canvas_mod: CanvasModulate
var lights_root: Node2D
var weather_root: Node2D
var rain: CPUParticles2D
var ysort: Node2D
var player: Node2D
var observer_cam: Camera2D
var npc_nodes: Dictionary = {}

var walk_rects: Array = []
var blockers: Array = []
var current_hint: Dictionary = {}
var _lights: Array = []
var _light_base: Array = []
var _tint: Color = Color(1, 1, 1)
var _glow: float = 0.6
var _light_mult: float = 1.0
var _hint_timer: float = 0.0
var _step_timer: float = 0.0
var _speech_connections_done: bool = false


func configure(p_scene_id: String, p_spawn_spot: String = "") -> void:
	scene_id = p_scene_id
	spawn_spot = p_spawn_spot


func _ready() -> void:
	data = SceneManager.scene_data(scene_id)
	indoor = bool(data.get("indoor", false))
	var sz: Array = data.get("size", [1280, 720])
	scene_size = Vector2(float(sz[0]), float(sz[1]))
	for r in data.get("walk", []):
		walk_rects.append(Rect2(float(r[0]), float(r[1]), float(r[2]) - float(r[0]), float(r[3]) - float(r[1])))
	for b in data.get("blockers", []):
		blockers.append(Rect2(float(b[0]), float(b[1]), float(b[2]) - float(b[0]), float(b[3]) - float(b[1])))

	_build_background()
	_build_lights()
	_build_weather()

	ysort = Node2D.new()
	ysort.name = "YSort"
	ysort.y_sort_enabled = true
	add_child(ysort)

	_spawn_player()
	observer_cam = Camera2D.new()
	observer_cam.set_script(load("res://scripts/camera/observer_camera.gd"))
	add_child(observer_cam)
	observer_cam.setup(self, scene_size)

	# 初始同步：先生成场景内 NPC
	for nid in WorldState.npcs_in_scene(scene_id):
		_spawn_npc(nid)

	_connect_signals()
	_apply_mode()
	_apply_low_performance()
	# 立即刷新一次环境
	var env := _compute_environment()
	_tint = env["tint"]
	_glow = env["glow"]
	_light_mult = env["light_mult"]
	_apply_environment(1.0)


func _connect_signals() -> void:
	EventBus.npc_position.connect(_on_npc_position)
	EventBus.npc_action.connect(_on_npc_action)
	EventBus.npc_emotion.connect(_on_npc_emotion)
	EventBus.npc_speech.connect(_on_npc_speech)
	EventBus.npc_scene_changed.connect(_on_npc_scene_changed)
	EventBus.mode_changed.connect(_on_mode_changed)
	EventBus.settings_changed.connect(_apply_low_performance)
	EventBus.dialogue_state_changed.connect(_on_dialogue_state)
	EventBus.world_weather.connect(func(_d): _refresh_env_now())
	EventBus.event_started.connect(func(_d): _refresh_env_now())
	EventBus.event_ended.connect(func(_d): _refresh_env_now())


func _build_background() -> void:
	bg = Sprite2D.new()
	bg.name = "Background"
	bg.texture = UIKit.texture("res://" + str(data.get("image", "assets/tilesets/town_bg.png")))
	bg.centered = false
	bg.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(bg)

	var glow_path := "res://assets/tilesets/%s_glow.png" % scene_id
	if ResourceLoader.exists(glow_path):
		glow_sprite = Sprite2D.new()
		glow_sprite.name = "Glow"
		glow_sprite.texture = load(glow_path)
		glow_sprite.centered = false
		glow_sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		var mat := CanvasItemMaterial.new()
		mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		glow_sprite.material = mat
		add_child(glow_sprite)

	canvas_mod = CanvasModulate.new()
	canvas_mod.name = "DayNightModulate"
	canvas_mod.color = _tint
	add_child(canvas_mod)


func _build_lights() -> void:
	lights_root = Node2D.new()
	lights_root.name = "Lights"
	add_child(lights_root)
	var defs: Array = []
	if indoor:
		defs = INTERIOR_LIGHTS.get(scene_id, [])
	else:
		for l in SceneManager.layout.get("lights", []):
			var p: Array = l.get("pos", [0, 0])
			defs.append({"pos": Vector2(float(p[0]), float(p[1])), "color": str(l.get("color", "#FFD166")),
				"scale": float(l.get("scale", 1.6)) * 1.85, "energy": 0.5})
	for d in defs:
		var light := PointLight2D.new()
		light.texture = LIGHT_TEX
		light.position = d["pos"]
		light.color = Color(str(d["color"]))
		light.texture_scale = float(d["scale"])
		light.energy = float(d["energy"])
		light.blend_mode = Light2D.BLEND_MODE_ADD
		light.height = 0.5
		lights_root.add_child(light)
		_lights.append(light)
		_light_base.append(float(d["energy"]))


func _build_weather() -> void:
	weather_root = Node2D.new()
	weather_root.name = "Weather"
	add_child(weather_root)
	if indoor:
		return
	rain = CPUParticles2D.new()
	rain.name = "Rain"
	rain.texture = RAIN_TEX
	rain.amount = 160
	rain.lifetime = 0.75
	rain.preprocess = 0.6
	rain.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	rain.emission_rect_extents = Vector2(420, 12)
	rain.direction = Vector2(0.12, 1.0)
	rain.spread = 4.0
	rain.gravity = Vector2(20, 260)
	rain.initial_velocity_min = 420.0
	rain.initial_velocity_max = 540.0
	rain.scale_amount_min = 0.8
	rain.scale_amount_max = 1.3
	rain.color = Color(0.72, 0.86, 1.0, 0.55)
	rain.emitting = false
	rain.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	weather_root.add_child(rain)


func _spawn_player() -> void:
	player = PLAYER_SCENE.instantiate()
	player.world_scene = self
	ysort.add_child(player)
	var pos := scene_size * 0.5
	if GameManager.player_scene == scene_id and GameManager.player_pos != Vector2.ZERO:
		pos = GameManager.player_pos
	elif spawn_spot != "":
		var sp := SceneManager.spot_pos(scene_id, spawn_spot)
		if sp != Vector2.ZERO:
			pos = sp
	else:
		var s: Array = data.get("spawn", [pos.x, pos.y])
		pos = Vector2(float(s[0]), float(s[1]))
	# 若存档位置不在可行走区域内，回退到场景出生点
	if not can_walk(pos):
		var s2: Array = data.get("spawn", [pos.x, pos.y])
		pos = Vector2(float(s2[0]), float(s2[1]))
	player.position = pos
	player.setup(self)
	GameManager.player_scene = scene_id
	GameManager.player_pos = pos


# ---------------------------------------------------------------------------
# 可行走区域判定（墙体 / 家具碰撞）
# ---------------------------------------------------------------------------
func can_walk(pos: Vector2) -> bool:
	var inside := false
	for r in walk_rects:
		if pos.x >= r.position.x + 2.0 and pos.x <= r.end.x - 2.0 and pos.y >= r.position.y + 2.0 and pos.y <= r.end.y - 2.0:
			inside = true
			break
	if not inside:
		return false
	var rad := Vector2(8, 5)
	for b in blockers:
		if (pos.x > b.position.x - rad.x and pos.x < b.end.x + rad.x
				and pos.y > b.position.y - rad.y and pos.y < b.end.y + rad.y):
			return false
	return true


# 静态障碍分轴滑动。人物只在脚下占位，头发、肩膀可以前后遮挡。
func move_player(origin: Vector2, motion: Vector2, sprint: bool) -> Vector2:
	var dest := origin
	if can_walk(dest + Vector2(motion.x, 0)):
		dest.x += motion.x
	if can_walk(dest + Vector2(0, motion.y)):
		dest.y += motion.y
	if dest == origin:
		return origin
	for npc in npc_nodes.values():
		var radius: Vector2 = npc.contact_radius()
		var rel := (dest - Vector2(npc.position)) / radius
		if rel.length_squared() >= 1.0:
			continue
		var prev := (origin - Vector2(npc.position)) / radius
		if rel.length_squared() >= prev.length_squared():
			continue  # 服务器校正造成重叠时仍可退开
		npc.react_to_bump(sprint)
		var edge: Vector2 = npc.position + rel.normalized() * radius
		if prev.length_squared() < 0.999 or not can_walk(edge):
			return origin
		dest = edge
	return dest


# ---------------------------------------------------------------------------
# NPC 管理
# ---------------------------------------------------------------------------
# 同一个地点可有多位居民。按生成顺序预留站位，只调整表现层。
const STANDING_OFFSETS := [
	Vector2.ZERO, Vector2(32, 0), Vector2(-32, 0), Vector2(0, 24),
	Vector2(32, 24), Vector2(-32, 24), Vector2(0, -24),
	Vector2(32, -24), Vector2(-32, -24),
]


func _arrange_residents() -> void:
	var reserved: Array[Vector2] = []
	for npc in npc_nodes.values():
		var anchor: Vector2 = npc.server_pos
		npc.standing_offset = Vector2.ZERO
		for shift in STANDING_OFFSETS:
			var candidate: Vector2 = anchor + shift
			if shift != Vector2.ZERO and not can_walk(candidate):
				continue
			var free_space := true
			for spot in reserved:
				if absf(candidate.x - spot.x) < 23.0 and absf(candidate.y - spot.y) < 17.0:
					free_space = false
					break
			if free_space:
				npc.standing_offset = shift
				break
		reserved.append(anchor + Vector2(npc.standing_offset))


func _spawn_npc(nid: String) -> void:
	if npc_nodes.has(nid):
		return
	if not WorldState.npcs.has(nid):
		return
	var nd: Dictionary = WorldState.npcs[nid]
	if str(nd.get("scene_id", "town")) != scene_id:
		return
	var inst := NPC_SCENE.instantiate()
	ysort.add_child(inst)
	inst.world_scene = self
	inst.setup(nid, WorldState.characters.get(nid, {}), nd)
	npc_nodes[nid] = inst
	_arrange_residents()
	inst.position += inst.standing_offset
	inst.clicked.connect(_on_npc_clicked)
	if GameManager.mode == "observe" and GameManager.observer_follow == nid and observer_cam != null:
		observer_cam.set_follow(inst, nid)


func _on_npc_clicked(nid: String, double_click: bool) -> void:
	if GameManager.mode != "observe":
		return
	GameManager.select_npc(nid)
	EventBus.npc_selected.emit(nid)
	if double_click:
		EventBus.inspect_npc.emit(nid)


func get_npc_node(nid: String) -> Node2D:
	return npc_nodes.get(nid, null)


func _on_npc_position(payload: Dictionary) -> void:
	for item in payload.get("npcs", []):
		var nid := str(item.get("id", ""))
		var item_scene := str(item.get("scene_id", "town"))
		if item_scene == scene_id:
			if not npc_nodes.has(nid):
				_spawn_npc(nid)
			if npc_nodes.has(nid):
				npc_nodes[nid].set_server_position(Vector2(float(item.get("x", 0.0)), float(item.get("y", 0.0))), str(item.get("facing", "down")))
		elif npc_nodes.has(nid):
			_remove_npc(nid)
	_arrange_residents()


func _remove_npc(nid: String) -> void:
	if npc_nodes.has(nid):
		var n: Node = npc_nodes[nid]
		npc_nodes.erase(nid)
		_arrange_residents()
		if is_instance_valid(n):
			n.queue_free()


func _on_npc_scene_changed(nid: String, new_scene: String) -> void:
	if new_scene == scene_id:
		_spawn_npc(nid)
	else:
		_remove_npc(nid)


func _on_npc_action(payload: Dictionary) -> void:
	var nid := str(payload.get("npc_id", ""))
	var p_scene := str(payload.get("scene_id", scene_id))
	if p_scene == scene_id:
		if not npc_nodes.has(nid):
			_spawn_npc(nid)
		if npc_nodes.has(nid):
			npc_nodes[nid].apply_action(payload)
			if payload.has("position"):
				_arrange_residents()
	else:
		_remove_npc(nid)


func _on_npc_emotion(payload: Dictionary) -> void:
	var nid := str(payload.get("npc_id", ""))
	if npc_nodes.has(nid):
		npc_nodes[nid].set_emotion(str(payload.get("emotion", "neutral")))


func _on_npc_speech(payload: Dictionary) -> void:
	var nid := str(payload.get("npc_id", ""))
	if npc_nodes.has(nid):
		var dur := float(payload.get("duration_ms", 3200)) / 1000.0
		npc_nodes[nid].show_speech(str(payload.get("text", "")), dur)


# ---------------------------------------------------------------------------
# 模式 / 设置
# ---------------------------------------------------------------------------
func _on_mode_changed(_mode: String) -> void:
	_apply_mode()


func _on_dialogue_state(open: bool) -> void:
	var partner := get_npc_node(GameManager.dialogue_partner)
	var near := open and GameManager.mode == "play" and partner != null and player.position.distance_to(partner.position) < 60.0
	if near:
		player.look_at_actor(partner.position - player.position)
		partner.face_player()
	player.frame_dialogue(partner if near else null)
	_update_interaction(true)


func _apply_mode() -> void:
	if player == null or observer_cam == null:
		return
	if GameManager.mode == "observe":
		player.set_control_enabled(false)
		observer_cam.set_active(true)
		if GameManager.observer_follow != "":
			var fnode: Node2D = get_npc_node(GameManager.observer_follow)
			if fnode != null:
				observer_cam.set_follow(fnode, GameManager.observer_follow)
	else:
		observer_cam.set_active(false)
		player.set_control_enabled(true)
		player.camera.make_current()


func _apply_low_performance() -> void:
	var lp := GameManager.low_performance
	if lights_root != null:
		lights_root.visible = not lp
	if glow_sprite != null:
		glow_sprite.visible = not lp
	if rain != null and lp:
		rain.visible = false


func _refresh_env_now() -> void:
	var env := _compute_environment()
	_tint = env["tint"]
	_glow = env["glow"]
	_light_mult = env["light_mult"]
	_apply_environment(1.0)


# ---------------------------------------------------------------------------
# 昼夜 / 天气光照
# ---------------------------------------------------------------------------
func _compute_environment() -> Dictionary:
	var w: Dictionary = WorldState.world
	if w.is_empty():
		return {"tint": Color(1, 1, 1), "glow": 0.6, "light_mult": 1.0}
	var hour := float(w.get("hour", 18)) + float(w.get("minute", 0)) / 60.0
	var weather := str(w.get("weather", "clear"))
	var tint := Color(1, 1, 1)
	var glow := 0.5
	if indoor:
		if hour >= 6.0 and hour < 18.0:
			tint = Color(0.97, 0.96, 1.0); glow = 0.25
		elif hour < 20.0:
			tint = Color(0.88, 0.84, 0.97); glow = 0.5
		else:
			tint = Color(0.76, 0.76, 0.92); glow = 0.74
	else:
		if hour >= 5.0 and hour < 7.0:
			tint = Color(0.80, 0.84, 1.0); glow = 0.55
		elif hour < 16.0:
			tint = Color(1.0, 1.0, 1.0); glow = 0.16
		elif hour < 18.0:
			tint = Color(1.0, 0.86, 0.74); glow = 0.44
		elif hour < 20.0:
			tint = Color(0.68, 0.60, 0.92); glow = 0.66
		else:
			tint = Color(0.44, 0.48, 0.82); glow = 0.95
		match weather:
			"cloudy":
				tint = tint * Color(0.92, 0.93, 0.98)
			"light_rain":
				tint = tint * Color(0.84, 0.88, 0.97); glow = minf(1.0, glow + 0.12)
			"heavy_rain":
				tint = tint * Color(0.72, 0.78, 0.93); glow = minf(1.0, glow + 0.2)
	var light_mult := 1.0
	var glow_mult := 1.0
	for ev in WorldState.active_events:
		if not (ev is Dictionary):
			continue
		var fx: Dictionary = ev.get("effects", {}) if ev.get("effects") is Dictionary else {}
		if fx.has("lighting_multiplier"):
			light_mult *= float(fx["lighting_multiplier"])
		if bool(fx.get("disable_neon", false)):
			glow_mult *= 0.12
	var out := tint * light_mult
	out.a = 1.0
	return {"tint": out, "glow": clampf(glow * glow_mult, 0.0, 1.0), "light_mult": light_mult}


func _apply_environment(weight: float) -> void:
	if canvas_mod != null:
		canvas_mod.color = canvas_mod.color.lerp(_tint, weight)
	var glow_visible := _glow > 0.02 and not GameManager.low_performance
	if glow_sprite != null:
		glow_sprite.visible = glow_visible
		glow_sprite.modulate = Color(1, 1, 1, clampf(_glow * 0.92, 0.0, 1.0))
	if lights_root != null and not GameManager.low_performance:
		var glow_norm := clampf(_glow / 0.9, 0.0, 1.0)
		var energy_factor := _light_mult * (0.35 + 0.75 * glow_norm)
		for i in _lights.size():
			_lights[i].energy = _light_base[i] * energy_factor


func _rain_intensity() -> float:
	if indoor:
		return 0.0
	var weather := str(WorldState.world.get("weather", "clear"))
	if weather == "light_rain":
		return 0.55
	if weather == "heavy_rain":
		return 1.0
	return 0.0


# ---------------------------------------------------------------------------
# 每帧更新
# ---------------------------------------------------------------------------
func _process(delta: float) -> void:
	var env := _compute_environment()
	_tint = env["tint"]
	_glow = env["glow"]
	_light_mult = env["light_mult"]
	_apply_environment(clampf(delta * 1.8, 0.0, 1.0))

	# 雨滴跟随摄像机
	if rain != null:
		var intensity := _rain_intensity()
		rain.emitting = intensity > 0.05 and not GameManager.low_performance
		rain.visible = not GameManager.low_performance
		if intensity > 0.05:
			rain.amount = int(140 + 180 * intensity)
			rain.position = _camera_center() - Vector2(440, 300)
			rain.speed_scale = 0.85 + 0.35 * intensity

	# 交互提示（每 0.1 秒）
	_hint_timer -= delta
	if _hint_timer <= 0.0:
		_hint_timer = 0.1
		_update_interaction(false)


func _camera_center() -> Vector2:
	if GameManager.mode == "observe" and observer_cam != null:
		return observer_cam.get_screen_center_position()
	if player != null and player.camera != null:
		return player.camera.get_screen_center_position()
	return scene_size * 0.5


func _update_interaction(force_emit: bool) -> void:
	var hint := {}
	if GameManager.mode == "play" and not GameManager.dialogue_open and player != null:
		hint = _find_interaction()
	var changed := false
	if hint.is_empty() != current_hint.is_empty():
		changed = true
	elif not hint.is_empty():
		if hint.get("type") != current_hint.get("type") or hint.get("id") != current_hint.get("id") or hint.get("hint") != current_hint.get("hint"):
			changed = true
	current_hint = hint
	if changed or force_emit:
		EventBus.interaction_changed.emit(hint)


func _find_interaction() -> Dictionary:
	var ppos: Vector2 = player.position
	# 1) NPC
	var best_npc := ""
	var best_d := INF
	var forward: Vector2 = {"up": Vector2.UP, "left": Vector2.LEFT, "right": Vector2.RIGHT, "down": Vector2.DOWN}[player.facing]
	for nid in npc_nodes.keys():
		var node: Node2D = npc_nodes[nid]
		if node == null or not is_instance_valid(node):
			continue
		var d: float = ppos.distance_to(node.position)
		if d >= 58.0:
			continue
		var score := d - forward.dot(ppos.direction_to(node.position)) * 15.0
		if score < best_d:
			best_d = score
			best_npc = nid
	# 2) 门
	for door in data.get("doors", []):
		var dp: Array = door.get("pos", [0, 0])
		var dpos := Vector2(float(dp[0]), float(dp[1]))
		var entry := dpos + Vector2(0, 14)
		var distance := ppos.distance_to(entry)
		# 居民在门旁时，朝向门口也可以进出。
		var score := distance - forward.dot(ppos.direction_to(entry)) * 15.0
		if distance < 52.0 and score < best_d:
			var available := bool(door.get("available", false))
			var dname := str(door.get("name", ""))
			if available:
				var verb := "" if dname.begins_with("离开") else "进入 "
				return {"type": "door", "id": str(door.get("id", "")), "name": dname,
					"hint": "[E] %s%s" % [verb, dname], "available": true,
					"target_scene": str(door.get("target_scene", "")), "target_spot": str(door.get("target_spot", ""))}
			return {"type": "door", "id": str(door.get("id", "")), "name": dname,
				"hint": "[E] 查看 %s" % dname, "available": false}
	if best_npc != "":
		var nm := WorldState.npc_name(best_npc)
		return {"type": "npc", "id": best_npc, "name": nm, "hint": "[E] 与 %s 交谈" % nm}
	# 3) 可交互物体（室内 spot）
	if indoor:
		var best_obj := {}
		var best_od := 44.0
		for sp in data.get("spots", []):
			var tags: Array = sp.get("tags", [])
			var obj_tag := ""
			for t in tags:
				if OBJECT_TEXTS.has(str(t)):
					obj_tag = str(t)
					break
			if obj_tag == "":
				continue
			var pos_arr: Array = sp.get("pos", [0, 0])
			var spos := Vector2(float(pos_arr[0]), float(pos_arr[1]))
			var d2: float = ppos.distance_to(spos)
			if d2 < best_od:
				best_od = d2
				best_obj = {"type": "object", "id": str(sp.get("id", "")), "name": str(sp.get("name", "")),
					"hint": "[E] 查看 %s" % str(sp.get("name", "")), "text": str(OBJECT_TEXTS.get(obj_tag, ""))}
		if not best_obj.is_empty():
			return best_obj
	return {}


func _unhandled_input(event: InputEvent) -> void:
	if GameManager.mode != "play" or GameManager.dialogue_open:
		return
	if event.is_action_pressed("interact"):
		_do_interact()
		get_viewport().set_input_as_handled()


func _do_interact() -> void:
	if player == null or not player.accepts_input():
		return
	_update_interaction(false)
	if current_hint.is_empty():
		return
	var hint := current_hint
	match str(hint.get("type", "")):
		"npc":
			EventBus.dialogue_requested.emit(str(hint.get("id", "")))
		"door":
			if bool(hint.get("available", false)):
				AudioManager.play_sfx("open")
				GameManager.player_pos = player.position
				SceneManager.change_scene(str(hint.get("target_scene", "")), str(hint.get("target_spot", "")))
			else:
				AudioManager.play_sfx("error")
				EventBus.toast.emit("该区域暂未开放")
		"object":
			AudioManager.play_sfx("click")
			EventBus.toast.emit(str(hint.get("text", "")))


func save_player_position() -> void:
	if player != null:
		GameManager.player_scene = scene_id
		GameManager.player_pos = player.position
