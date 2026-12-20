extends Node
## HTTP + WebSocket 网络层：自动重连（1/2/4/8/16/30 秒）、HTTP 轮询降级、请求连接池。

const DEV_API_BASE := "http://127.0.0.1:8000"
const HTTP_POOL_SIZE := 6

var base_url: String = ""
var ws_url: String = ""
var cookie: String = ""
var session_id: String = ""
var connection_state: String = "offline"   # online / reconnecting / polling / offline
var is_web: bool = false

var _http_pool: Array[HTTPRequest] = []
var _ws: WebSocketPeer = null
var _ws_wanted: bool = false
var _ws_down_since: int = 0
var _reconnect_at: float = 0.0
var _reconnect_delay: float = 1.0
var _heartbeat_at: float = 0.0
var _poll_at: float = 0.0
var _stats_at: float = 0.0
var _stats_polling: bool = false
var _polling: bool = false
var _rng_seed: int = 1


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	is_web = OS.has_feature("web")
	base_url = _detect_base_url()
	if base_url.ends_with("/"):
		base_url = base_url.substr(0, base_url.length() - 1)
	ws_url = base_url.replace("https://", "wss://").replace("http://", "ws://") + "/ws/world"
	for i in HTTP_POOL_SIZE:
		var h := HTTPRequest.new()
		h.name = "Http%d" % i
		h.use_threads = false
		add_child(h)
		_http_pool.append(h)


func _detect_base_url() -> String:
	if is_web and Engine.has_singleton("JavaScriptBridge"):
		var js: Object = Engine.get_singleton("JavaScriptBridge")
		var origin: Variant = js.call("eval", "window.location.origin", true)
		if origin is String and str(origin).begins_with("http"):
			return str(origin)
		return DEV_API_BASE
	var configured := str(ProjectSettings.get_setting("neon/api_base", ""))
	if configured != "":
		return configured
	return DEV_API_BASE


func _acquire_http() -> HTTPRequest:
	while true:
		for h in _http_pool:
			if not bool(h.get_meta("busy", false)):
				h.set_meta("busy", true)
				return h
		await get_tree().process_frame
	return _http_pool[0]


func _release_http(h: HTTPRequest) -> void:
	h.set_meta("busy", false)


func _headers() -> PackedStringArray:
	var arr := PackedStringArray()
	arr.append("Content-Type: application/json")
	arr.append("Accept: application/json")
	arr.append("X-Requested-With: neon-town")
	if not is_web and cookie != "":
		arr.append("Cookie: " + cookie)
	return arr


func _store_cookie_from_headers(headers: PackedStringArray) -> void:
	if is_web:
		return
	for h in headers:
		var line := str(h)
		var colon := line.find(":")
		if colon <= 0:
			continue
		var k := line.substr(0, colon).strip_edges().to_lower()
		if k != "set-cookie":
			continue
		var v := line.substr(colon + 1).strip_edges()
		var semi := v.find(";")
		if semi > 0:
			v = v.substr(0, semi)
		var idx := v.find("neon_session=")
		if idx >= 0:
			cookie = v.substr(idx)


func request(method: int, path: String, body: Variant = null, timeout: float = 32.0) -> Dictionary:
	var h: HTTPRequest = await _acquire_http()
	var url := base_url + path
	var data := ""
	if body != null:
		data = JSON.stringify(body)
	h.timeout = timeout
	var err := h.request(url, _headers(), method, data)
	if err != OK:
		_release_http(h)
		return {"success": false, "data": null, "error": {"code": "REQUEST_FAILED", "message": "请求发送失败"}}
	var result: Array = await h.request_completed
	_release_http(h)
	var res_code: int = int(result[0])
	var http_code: int = int(result[1])
	var resp_headers: PackedStringArray = result[2]
	var raw: PackedByteArray = result[3]
	if res_code != HTTPRequest.RESULT_SUCCESS:
		return {"success": false, "data": null, "error": {"code": "NETWORK_ERROR", "message": "无法连接服务器（%d）" % res_code}}
	_store_cookie_from_headers(resp_headers)
	var text := raw.get_string_from_utf8()
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Dictionary and parsed.has("success"):
		return parsed
	return {"success": false, "data": null, "error": {"code": "BAD_RESPONSE", "message": "服务器返回异常（HTTP %d）" % http_code}}


func api_get(path: String) -> Dictionary:
	return await request(HTTPClient.METHOD_GET, path)


func api_post(path: String, body: Variant = null, timeout: float = 32.0) -> Dictionary:
	return await request(HTTPClient.METHOD_POST, path, body if body != null else {}, timeout)


func api_delete(path: String) -> Dictionary:
	return await request(HTTPClient.METHOD_DELETE, path)


func ensure_session(nickname: String = "") -> bool:
	if session_id != "":
		return true
	var body := {}
	if nickname != "":
		body["nickname"] = nickname
	var res: Dictionary = await api_post("/api/v1/sessions", body)
	if not bool(res.get("success", false)):
		return false
	var d: Dictionary = res.get("data", {})
	session_id = str(d.get("session_id", ""))
	GameManager.player_nickname = str(d.get("nickname", "旅行者"))
	var player: Dictionary = d.get("player", {})
	GameManager.player_scene = str(player.get("scene_id", "town"))
	GameManager.player_pos = Vector2(float(player.get("x", 784.0)), float(player.get("y", 836.0)))
	GameManager.player_energy = int(player.get("energy", 80))
	GameManager.player_credit = int(player.get("credit", 120))
	EventBus.session_changed.emit()
	return true


func delete_session() -> bool:
	var res: Dictionary = await api_delete("/api/v1/sessions/current")
	session_id = ""
	cookie = ""
	return bool(res.get("success", false))


# ---------------------------------------------------------------------------
# WebSocket
# ---------------------------------------------------------------------------
func connect_world_ws() -> void:
	_ws_wanted = true
	_reconnect_delay = 1.0
	_open_ws()


func _open_ws() -> void:
	if _ws != null:
		return
	_ws = WebSocketPeer.new()
	_ws.inbound_buffer_size = 512 * 1024
	var err := _ws.connect_to_url(ws_url)
	if err != OK:
		_ws = null
		_schedule_reconnect()
		return
	_set_connection_state("reconnecting")


func _schedule_reconnect() -> void:
	_ws_down_since = Time.get_ticks_msec()
	_reconnect_at = Time.get_ticks_msec() / 1000.0 + _reconnect_delay
	_reconnect_delay = minf(_reconnect_delay * 2.0, 30.0)
	if _ws_down_since > 0 and not _polling:
		_polling = true
		_poll_at = Time.get_ticks_msec() / 1000.0 + 1.0


func _set_connection_state(state: String) -> void:
	if connection_state == state:
		return
	connection_state = state
	WorldState.ws_state = state
	EventBus.connection_changed.emit(state)


func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if _ws != null:
		_ws.poll()
		var st := _ws.get_ready_state()
		if st == WebSocketPeer.STATE_OPEN:
			if _reconnect_delay != 1.0 or _polling or _ws_down_since > 0:
				# 首次连接或重连成功：重新获取完整世界状态
				_reconnect_delay = 1.0
				_ws_down_since = 0
				_polling = false
				_set_connection_state("online")
				_send_ws({"type": "sync"})
				_heartbeat_at = now + 10.0
				_reload_world_after_reconnect()
			if _reconnect_delay == 1.0 and connection_state != "online":
				_set_connection_state("online")
			while _ws != null and _ws.get_available_packet_count() > 0:
				var pkt := _ws.get_packet()
				var text := pkt.get_string_from_utf8()
				var parsed: Variant = JSON.parse_string(text)
				if parsed is Dictionary:
					WorldState.apply_message(parsed)
			if now >= _heartbeat_at:
				_heartbeat_at = now + 12.0
				_send_ws({"type": "ping", "t": int(now)})
		elif st == WebSocketPeer.STATE_CLOSED:
			_ws = null
			if _ws_wanted:
				_schedule_reconnect()
	if _ws == null and _ws_wanted and now >= _reconnect_at:
		_open_ws()
	# HTTP 轮询降级
	if _polling and now >= _poll_at:
		_poll_at = now + 4.0
		_poll_world()
	if _stats_polling and now >= _stats_at:
		_stats_at = now + 5.0
		WorldState.refresh_stats()


func _send_ws(msg: Dictionary) -> void:
	if _ws != null and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_ws.send_text(JSON.stringify(msg))


func _reload_world_after_reconnect() -> void:
	var res: Dictionary = await api_get("/api/v1/world")
	if bool(res.get("success", false)):
		WorldState.apply_snapshot(res.get("data", {}))
	await WorldState.refresh_stats()


func _poll_world() -> void:
	var res: Dictionary = await api_get("/api/v1/world")
	if bool(res.get("success", false)):
		WorldState.apply_snapshot(res.get("data", {}))


func start_stats_poll() -> void:
	_stats_polling = true
	_stats_at = 0.0


func stop_all() -> void:
	_ws_wanted = false
	_stats_polling = false
	_polling = false
	if _ws != null:
		_ws.close()
		_ws = null
	_set_connection_state("offline")


func make_request_id() -> String:
	_rng_seed += 1
	var t := int(Time.get_unix_time_from_system() * 1000.0)
	return "%d-%d-%d" % [t, randi(), _rng_seed]
