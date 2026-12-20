extends Node
## 同步后端权威世界状态（只保存公共信息与当前会话的公开状态）。

var world: Dictionary = {}
var npcs: Dictionary = {}          # id -> 公共 NPC 状态字典
var stats: Dictionary = {}
var characters: Dictionary = {}    # id -> 角色资料（含 quick_replies）
var active_events: Array = []
var ai_status: String = "Demo Mode"
var ai_mode: String = "demo"
var revision: int = 0
var paused: bool = false
var ws_state: String = "offline"
var live_events: Array = []        # 实时公共事件记录 [{time, text}]

const NPC_ORDER := ["zero", "rain", "chen", "summer", "m07", "echo", "pixel"]


func reset() -> void:
	world = {}
	npcs = {}
	stats = {}
	active_events = []
	revision = 0
	live_events = []


func apply_snapshot(data: Dictionary) -> void:
	if data.has("world") and data["world"] is Dictionary:
		_apply_world(data["world"])
		if data.has("stats") and data["stats"] is Dictionary:
			stats = data["stats"]
	else:
		_apply_world(data)
	EventBus.world_snapshot.emit(data)
	EventBus.stats_updated.emit(stats)


func _apply_world(w: Dictionary) -> void:
	world = w
	revision = int(w.get("revision", revision))
	ai_status = str(w.get("ai_status", ai_status))
	ai_mode = str(w.get("ai_mode", ai_mode))
	paused = bool(w.get("paused", false))
	active_events = w.get("active_events", [])
	for n in w.get("npcs", []):
		if n is Dictionary and n.has("id"):
			npcs[str(n["id"])] = n


func apply_message(msg: Dictionary) -> void:
	var t: String = str(msg.get("type", ""))
	var data: Dictionary = msg.get("data", {}) if msg.get("data") is Dictionary else {}
	var rev: int = int(msg.get("revision", revision))
	match t:
		"world.snapshot":
			apply_snapshot(data)
		"world.time":
			if world.is_empty():
				return
			world["day"] = data.get("day", world.get("day", 1))
			world["hour"] = data.get("hour", world.get("hour", 0))
			world["minute"] = data.get("minute", world.get("minute", 0))
			world["period"] = data.get("period", world.get("period", "evening"))
			revision = maxi(revision, rev)
			EventBus.world_time.emit(data)
		"world.weather":
			if world.is_empty():
				return
			world["weather"] = data.get("weather", world.get("weather", "clear"))
			world["weather_label"] = data.get("weather_label", "")
			world["next_weather"] = data.get("next_weather", world.get("next_weather", "clear"))
			EventBus.world_weather.emit(data)
			EventBus.live_event.emit("天气转为 %s" % str(world.get("weather_label", "")))
		"npc.position":
			var changed := false
			for item in data.get("npcs", []):
				var nid: String = str(item.get("id", ""))
				if not npcs.has(nid):
					continue
				var n: Dictionary = npcs[nid]
				var new_scene: String = str(item.get("scene_id", n.get("scene_id", "town")))
				if new_scene != str(n.get("scene_id", "town")):
					n["scene_id"] = new_scene
					changed = true
					EventBus.npc_scene_changed.emit(nid, new_scene)
				n["position"] = {"x": item.get("x", 0.0), "y": item.get("y", 0.0)}
				n["facing"] = item.get("facing", n.get("facing", "down"))
				if item.has("action"):
					n["action"] = item.get("action", n.get("action", "idle"))
			revision = maxi(revision, rev)
			EventBus.npc_position.emit(data)
		"npc.action":
			var nid2: String = str(data.get("npc_id", ""))
			if not npcs.has(nid2):
				return
			var n2: Dictionary = npcs[nid2]
			var old_scene: String = str(n2.get("scene_id", "town"))
			var new_scene2: String = str(data.get("scene_id", old_scene))
			n2["action"] = data.get("action", n2.get("action", "idle"))
			n2["action_label"] = data.get("action_label", "")
			n2["target_id"] = data.get("target_id", n2.get("target_id", null))
			n2["emotion"] = data.get("emotion", n2.get("emotion", "neutral"))
			n2["scene_id"] = new_scene2
			if data.has("position") and data["position"] is Dictionary:
				n2["position"] = data["position"]
			revision = maxi(revision, rev)
			if new_scene2 != old_scene:
				EventBus.npc_scene_changed.emit(nid2, new_scene2)
			EventBus.npc_action.emit(data)
		"npc.emotion":
			var nid3: String = str(data.get("npc_id", ""))
			if npcs.has(nid3):
				npcs[nid3]["emotion"] = data.get("emotion", "neutral")
			EventBus.npc_emotion.emit(data)
		"npc.speech":
			revision = maxi(revision, rev)
			EventBus.npc_speech.emit(data)
			var speaker: String = str(data.get("name", ""))
			var text: String = str(data.get("text", ""))
			if speaker != "" and text != "":
				_add_live_event("%s：%s" % [speaker, text])
		"world.event_started":
			active_events = [data]
			revision = maxi(revision, rev)
			EventBus.event_started.emit(data)
			_add_live_event("【%s】%s" % [str(data.get("name", "事件")), str(data.get("announcement", ""))])
		"world.event_ended":
			active_events = []
			revision = maxi(revision, rev)
			EventBus.event_ended.emit(data)
			_add_live_event("事件结束：%s" % str(data.get("name", "")))
		"system.status":
			ai_status = str(data.get("ai_status", ai_status))
			ai_mode = str(data.get("ai_mode", ai_mode))
			paused = bool(data.get("paused", paused))
			EventBus.system_status.emit(data)
		"system.heartbeat":
			pass
		_:
			pass


func _add_live_event(text: String) -> void:
	var w := world
	var t := ""
	if not w.is_empty():
		t = "%02d:%02d" % [int(w.get("hour", 0)), int(w.get("minute", 0))]
	live_events.append({"time": t, "text": text})
	if live_events.size() > 40:
		live_events = live_events.slice(live_events.size() - 40, live_events.size())


func npc_name(npc_id: String) -> String:
	if characters.has(npc_id):
		return str(characters[npc_id].get("name", npc_id))
	if npcs.has(npc_id):
		return str(npcs[npc_id].get("name", npc_id))
	return npc_id


func npc_color(npc_id: String) -> Color:
	if characters.has(npc_id):
		return Color(str(characters[npc_id].get("theme_color", "#00F5FF")))
	return Color("00F5FF")


func npc_scene(npc_id: String) -> String:
	if npcs.has(npc_id):
		return str(npcs[npc_id].get("scene_id", "town"))
	return "town"


func npc_pos(npc_id: String) -> Vector2:
	if npcs.has(npc_id) and npcs[npc_id].get("position") is Dictionary:
		var p: Dictionary = npcs[npc_id]["position"]
		return Vector2(float(p.get("x", 0.0)), float(p.get("y", 0.0)))
	return Vector2.ZERO


func npcs_in_scene(scene_id: String) -> Array:
	var out: Array = []
	for cid in NPC_ORDER:
		if npcs.has(cid) and str(npcs[cid].get("scene_id", "town")) == scene_id:
			out.append(cid)
	return out


func load_characters() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/npcs")
	if not bool(res.get("success", false)):
		return
	var data: Dictionary = res.get("data", {})
	for item in data.get("npcs", []):
		var prof: Dictionary = item.get("profile", {})
		if prof.has("id"):
			characters[str(prof["id"])] = prof
			if item.has("state"):
				var st: Dictionary = item["state"]
				var nid: String = str(prof["id"])
				if not npcs.has(nid):
					npcs[nid] = {
						"id": nid, "name": prof.get("name", nid), "scene_id": st.get("scene_id", "town"),
						"position": st.get("position", {"x": 0.0, "y": 0.0}), "action": st.get("action", "idle"),
						"action_label": st.get("action_label", ""), "target_id": st.get("target_id", null),
						"emotion": st.get("emotion", "neutral"), "facing": "down", "speech": "",
					}
	# 额外获取 quick_replies（详情接口）
	for cid in characters.keys():
		var detail: Dictionary = await NetworkManager.api_get("/api/v1/npcs/%s" % cid)
		if bool(detail.get("success", false)):
			var d: Dictionary = detail.get("data", {})
			characters[cid]["quick_replies"] = d.get("quick_replies", [])
	EventBus.npc_list_updated.emit()


func refresh_world() -> bool:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/world")
	if not bool(res.get("success", false)):
		return false
	apply_snapshot(res.get("data", {}))
	await refresh_stats()
	await load_recent_events()
	return true


func load_recent_events() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/world/events")
	if not bool(res.get("success", false)):
		return
	var d: Dictionary = res.get("data", {})
	var seeded: Array = []
	var rows: Array = d.get("events", [])
	for i in range(rows.size() - 1, -1, -1):
		var ev: Dictionary = rows[i]
		seeded.append({"time": "%s-%s" % [str(ev.get("start_time", "")), str(ev.get("end_time", ""))],
			"text": "【%s】%s" % [str(ev.get("name", "")), str(ev.get("announcement", ""))]})
	if seeded.size() > 6:
		seeded = seeded.slice(seeded.size() - 6, seeded.size())
	live_events = seeded + live_events
	if live_events.size() > 40:
		live_events = live_events.slice(live_events.size() - 40, live_events.size())


func refresh_stats() -> void:
	var res: Dictionary = await NetworkManager.api_get("/api/v1/world/stats")
	if bool(res.get("success", false)):
		stats = res.get("data", {})
		EventBus.stats_updated.emit(stats)
