extends Node
## 游戏全局状态：模式、玩家位置、设置、字体。

var mode: String = "title"          # title / play / observe
var player_scene: String = "town"
var player_pos: Vector2 = Vector2(784, 836)

# 冲刺耐力属于本地角色，进出房间时保留。与会话精力分开计算。
const STAMINA_MAX := 100.0
const RECOVERY_THRESHOLD := 30.0
const SPRINT_RANGE := 525.0
var stamina := STAMINA_MAX
var exhausted := false
var _rest_delay := 0.0

var player_energy: int = 80
var player_credit: int = 120
var player_nickname: String = "旅行者"
var dialogue_open: bool = false
var dialogue_partner := ""
var observer_follow: String = ""
var selected_npc: String = ""
var auto_tour: bool = false
var auto_tour_paused: bool = false
var low_performance: bool = false
var bgm_volume: float = 0.7
var sfx_volume: float = 0.8
var audio_ready: bool = false
var ai_status: String = "Demo Mode"
var joystick: Vector2 = Vector2.ZERO
var last_inspected_npc: String = "zero"

const SETTINGS_PATH := "user://settings.cfg"
const COL_BG := Color("101426")
const COL_PANEL := Color("171D34")
const COL_CYAN := Color("00F5FF")
const COL_PINK := Color("FF4FA3")
const COL_PURPLE := Color("A66CFF")
const COL_GREEN := Color("65F7AD")
const COL_YELLOW := Color("FFD166")
const COL_TEXT := Color("E4ECFF")
const COL_TEXT2 := Color("91A2C6")
const COL_DANGER := Color("FF647C")
const COL_ORANGE := Color("FFB86B")


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var font: Font = load("res://assets/fonts/zpix.ttf")
	if font != null:
		ThemeDB.fallback_font = font
	load_settings()


func set_mode(new_mode: String) -> void:
	if mode == new_mode:
		return
	mode = new_mode
	if mode != "observe":
		set_auto_tour(false, false)
	EventBus.mode_changed.emit(mode)


func update_stamina(delta: float, distance: float, sprinting: bool) -> void:
	if sprinting and distance > 0.001 and not exhausted:
		stamina = maxf(0.0, stamina - distance * STAMINA_MAX / SPRINT_RANGE)
		_rest_delay = 0.65
		if stamina <= 0.0:
			exhausted = true
			AudioManager.play_sfx("breath", 0.46)
	elif _rest_delay > 0.0:
		_rest_delay -= delta
	elif stamina < STAMINA_MAX:
		stamina = minf(STAMINA_MAX, stamina + delta * (14.0 if distance > 0.001 else 22.0))
		if stamina >= RECOVERY_THRESHOLD:
			exhausted = false


func set_dialogue_open(is_open: bool) -> void:
	if dialogue_open == is_open:
		return
	dialogue_open = is_open
	EventBus.dialogue_state_changed.emit(is_open)


func set_follow(npc_id: String) -> void:
	observer_follow = npc_id
	EventBus.follow_changed.emit(npc_id)


func select_npc(npc_id: String) -> void:
	selected_npc = npc_id
	last_inspected_npc = npc_id


func set_auto_tour(enabled: bool, paused: bool = false) -> void:
	auto_tour = enabled
	auto_tour_paused = paused if enabled else false
	EventBus.auto_tour_changed.emit(auto_tour, auto_tour_paused)


func set_low_performance(value: bool) -> void:
	low_performance = value
	save_settings()
	EventBus.settings_changed.emit()


func set_bgm_volume(value: float) -> void:
	bgm_volume = clampf(value, 0.0, 1.0)
	AudioManager.apply_volumes()
	save_settings()


func set_sfx_volume(value: float) -> void:
	sfx_volume = clampf(value, 0.0, 1.0)
	AudioManager.apply_volumes()
	save_settings()


func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "bgm_volume", bgm_volume)
	cfg.set_value("audio", "sfx_volume", sfx_volume)
	cfg.set_value("video", "low_performance", low_performance)
	cfg.save(SETTINGS_PATH)


func load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) == OK:
		bgm_volume = float(cfg.get_value("audio", "bgm_volume", 0.7))
		sfx_volume = float(cfg.get_value("audio", "sfx_volume", 0.8))
		low_performance = bool(cfg.get_value("video", "low_performance", false))
