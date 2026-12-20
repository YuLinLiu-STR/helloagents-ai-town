extends Node
## 自动镜头巡游：只展示真实世界状态，不伪造任何 NPC 活动。
## 流程：小镇全景 → 聚焦移动中的 NPC → 跟随进入建筑 → 观察工作 → 交流事件 → Agent 面板 → 社会关系 → 全景

enum Step { OVERVIEW, FOLLOW_MOVING, FOLLOW_INSIDE, WATCH_WORK, SOCIAL, INSPECTOR, RELATIONS }

const STEP_NAMES := ["小镇全景", "跟随居民", "进入建筑", "观察工作", "交流时刻", "Agent 面板", "社会关系"]
const STEP_DURATION := 9.0

var step: int = Step.OVERVIEW
var step_time: float = 0.0
var current_target: String = ""
var last_npc: String = ""
var _pending_follow: String = ""
var _connected: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	EventBus.auto_tour_changed.connect(_on_tour_changed)
	EventBus.scene_changed.connect(_on_scene_changed)


func _on_tour_changed(enabled: bool, paused: bool) -> void:
	if enabled:
		if step_time <= 0.0 or not paused:
			step = Step.OVERVIEW
			step_time = 0.0
			current_target = ""
			_enter_step()
	else:
		_pending_follow = ""
		current_target = ""
		var ws := SceneManager.current_scene
		if ws != null and is_instance_valid(ws) and ws.observer_cam != null:
			ws.observer_cam.set_follow(null, "")


func _on_scene_changed(_scene_id: String) -> void:
	if not GameManager.auto_tour or GameManager.auto_tour_paused:
		return
	await get_tree().process_frame
	_ensure_follow()


func _process(delta: float) -> void:
	if not GameManager.auto_tour or GameManager.mode != "observe" or GameManager.auto_tour_paused:
		return
	var ws := SceneManager.current_scene
	if ws == null or not is_instance_valid(ws) or ws.observer_cam == null:
		return
	step_time += delta
	# 跨场景跟随：NPC 进入建筑时切换场景继续跟随
	if current_target != "" and step in [Step.FOLLOW_MOVING, Step.FOLLOW_INSIDE, Step.WATCH_WORK, Step.SOCIAL]:
		var target_scene := WorldState.npc_scene(current_target)
		if target_scene != SceneManager.current_scene_id and not SceneManager.switching:
			_pending_follow = current_target
			SceneManager.change_scene(target_scene)
			return
		_ensure_follow()
	if step_time >= STEP_DURATION:
		_next_step()


func _ensure_follow() -> void:
	var ws := SceneManager.current_scene
	if ws == null or not is_instance_valid(ws) or ws.observer_cam == null:
		return
	if _pending_follow != "":
		if _pending_follow == current_target or current_target == "":
			current_target = _pending_follow
		_pending_follow = ""
	if current_target == "":
		return
	var node: Node2D = ws.get_npc_node(current_target)
	if node != null:
		ws.observer_cam.set_follow(node, current_target)


func _next_step() -> void:
	step = (step + 1) % 7
	step_time = 0.0
	_enter_step()


func _enter_step() -> void:
	var ws := SceneManager.current_scene
	if ws == null or not is_instance_valid(ws) or ws.observer_cam == null:
		return
	var cam = ws.observer_cam
	match step:
		Step.OVERVIEW:
			EventBus.close_all_panels.emit()
			current_target = ""
			cam.set_follow(null, "")
			var center: Vector2 = ws.scene_size * 0.5
			cam.focus_on(center, 0.85)
		Step.FOLLOW_MOVING:
			EventBus.close_all_panels.emit()
			var nid := _pick_npc(["move_to"], true)
			if nid == "":
				nid = _pick_npc([], true)
			_set_target(nid)
			cam.zoom_level = 1.7
			cam.zoom = Vector2(1.7, 1.7)
		Step.FOLLOW_INSIDE:
			if current_target == "":
				_set_target(_pick_npc([], true))
			cam.zoom_level = 1.9
			cam.zoom = Vector2(1.9, 1.9)
		Step.WATCH_WORK:
			var nid2 := _pick_npc(["work", "meeting", "play_music", "use_computer", "charge"], true)
			if nid2 == "":
				nid2 = _pick_npc([], true)
			_set_target(nid2)
			cam.zoom_level = 1.8
			cam.zoom = Vector2(1.8, 1.8)
		Step.SOCIAL:
			var nid3 := _pick_npc(["talk"], true)
			if nid3 == "":
				nid3 = _find_speaking_npc()
			if nid3 != "":
				_set_target(nid3)
			cam.zoom_level = 1.7
			cam.zoom = Vector2(1.7, 1.7)
		Step.INSPECTOR:
			var target := current_target if current_target != "" else GameManager.last_inspected_npc
			EventBus.inspect_npc.emit(target)
		Step.RELATIONS:
			EventBus.open_panel.emit("relations")


func _set_target(nid: String) -> void:
	if nid == "":
		return
	current_target = nid
	last_npc = nid
	GameManager.select_npc(nid)
	EventBus.npc_selected.emit(nid)
	var target_scene := WorldState.npc_scene(nid)
	if target_scene != SceneManager.current_scene_id and not SceneManager.switching:
		_pending_follow = nid
		SceneManager.change_scene(target_scene)
	else:
		_ensure_follow()


func _pick_npc(actions: Array, prefer_other: bool = true) -> String:
	var scene_id := SceneManager.current_scene_id
	var candidates: Array = []
	var others: Array = []
	for nid in WorldState.npcs_in_scene(scene_id):
		var n: Dictionary = WorldState.npcs[nid]
		var act := str(n.get("action", "idle"))
		if actions.is_empty() or act in actions:
			candidates.append(nid)
		if nid != last_npc:
			others.append(nid)
	if prefer_other:
		var filtered: Array = []
		for c in candidates:
			if c != last_npc:
				filtered.append(c)
		if not filtered.is_empty():
			candidates = filtered
	if not candidates.is_empty():
		return str(candidates[randi() % candidates.size()])
	if not others.is_empty():
		return str(others[randi() % others.size()])
	return ""


func _find_speaking_npc() -> String:
	for nid in WorldState.npcs_in_scene(SceneManager.current_scene_id):
		var n: Dictionary = WorldState.npcs[nid]
		if str(n.get("speech", "")) != "":
			return nid
	return ""
