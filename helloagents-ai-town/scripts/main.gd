extends Node
## 主控制器：启动页 → 游戏世界 + UI，负责面板调度与全局快捷键。

@onready var world_layer: Node2D = $WorldLayer
@onready var ui_layer: CanvasLayer = $UILayer

var title_screen: Control
var hud: Control
var dialogue_ui: Control
var inspector: Control
var observer_ui: Control
var phone_ui: Control
var relationship_ui: Control
var events_ui: Control
var settings_ui: Control
var auto_tour: Node
var _game_started: bool = false
var _starting: bool = false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	title_screen = load("res://scenes/boot.tscn").instantiate()
	ui_layer.add_child(title_screen)
	title_screen.action_selected.connect(_on_title_action)

	hud = load("res://scenes/ui/hud.tscn").instantiate()
	ui_layer.add_child(hud)
	hud.visible = false
	dialogue_ui = load("res://scenes/ui/dialogue_ui.tscn").instantiate()
	ui_layer.add_child(dialogue_ui)
	inspector = load("res://scenes/ui/agent_inspector.tscn").instantiate()
	ui_layer.add_child(inspector)
	observer_ui = load("res://scenes/ui/observer_ui.tscn").instantiate()
	ui_layer.add_child(observer_ui)
	observer_ui.visible = false
	phone_ui = load("res://scenes/ui/phone_ui.tscn").instantiate()
	ui_layer.add_child(phone_ui)
	relationship_ui = load("res://scenes/ui/relationship_ui.tscn").instantiate()
	ui_layer.add_child(relationship_ui)
	events_ui = load("res://scenes/ui/events_ui.tscn").instantiate()
	ui_layer.add_child(events_ui)
	settings_ui = load("res://scenes/ui/settings_ui.tscn").instantiate()
	ui_layer.add_child(settings_ui)

	auto_tour = load("res://scripts/camera/auto_tour.gd").new()
	auto_tour.name = "AutoTour"
	add_child(auto_tour)

	EventBus.inspect_npc.connect(_on_inspect_npc)
	EventBus.open_panel.connect(_on_open_panel)
	EventBus.dialogue_requested.connect(_on_dialogue_requested)
	EventBus.mode_changed.connect(_on_mode_changed)
	EventBus.close_all_panels.connect(close_panels)

	# 开发验收用自动截图：godot --path helloagents-ai-town -- --autoshot=<目录>
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--autoshot="):
			var dir := arg.substr("--autoshot=".length())
			var pilot: Node = load("res://scripts/autopilot.gd").new()
			pilot.name = "AutoPilot"
			add_child(pilot)
			pilot.call("start", self, dir)


func _on_title_action(action: String) -> void:
	if action == "play" or action == "observe":
		_start_game(action)


func _start_game(mode: String) -> void:
	if _game_started or _starting:
		return
	_starting = true
	title_screen.set_busy(true)
	var ok: bool = await NetworkManager.ensure_session()
	if not ok:
		title_screen.show_error("无法连接小镇服务器，请检查网络后重试")
		title_screen.set_busy(false)
		_starting = false
		return
	await WorldState.load_characters()
	var got: bool = await WorldState.refresh_world()
	if not got:
		title_screen.show_error("读取世界状态失败，请稍后重试")
		title_screen.set_busy(false)
		_starting = false
		return
	await title_screen.play_transition()
	GameManager.set_mode(mode)
	hud.visible = true
	await SceneManager.change_scene("town", "", true)
	AudioManager.play_scene("town")
	NetworkManager.connect_world_ws()
	NetworkManager.start_stats_poll()
	_game_started = true
	_starting = false
	if is_instance_valid(title_screen):
		title_screen.queue_free()


func _on_mode_changed(mode: String) -> void:
	if observer_ui != null:
		observer_ui.visible = (mode == "observe")
	if mode != "observe":
		close_panels()


func close_panels(except: String = "") -> void:
	if dialogue_ui != null and except != "dialogue":
		dialogue_ui.close()
	if phone_ui != null and except != "phone":
		phone_ui.close()
	if relationship_ui != null and except != "relations":
		relationship_ui.close()
	if events_ui != null and except != "events":
		events_ui.close()
	if inspector != null and except != "inspector":
		inspector.close()
	if settings_ui != null and except != "settings":
		settings_ui.close()


func any_panel_open() -> bool:
	return dialogue_ui.visible or phone_ui.visible or relationship_ui.visible or events_ui.visible or inspector.visible or settings_ui.visible


func _on_inspect_npc(npc_id: String) -> void:
	if npc_id == "":
		npc_id = GameManager.selected_npc if GameManager.selected_npc != "" else "zero"
	GameManager.last_inspected_npc = npc_id
	close_panels("inspector")
	inspector.open(npc_id)


func _on_open_panel(panel: String) -> void:
	match panel:
		"phone":
			var was_open := phone_ui.visible
			close_panels("phone")
			if was_open:
				phone_ui.close()
			else:
				phone_ui.open()
		"map":
			close_panels("phone")
			phone_ui.open("map")
		"relations":
			var was := relationship_ui.visible
			close_panels("relations")
			if not was:
				relationship_ui.open()
		"events":
			var was_e := events_ui.visible
			close_panels("events")
			if not was_e:
				events_ui.open()
		"settings":
			var was_s := settings_ui.visible
			close_panels("settings")
			if not was_s:
				settings_ui.open()
		"observer_select":
			pass


func _on_dialogue_requested(npc_id: String) -> void:
	close_panels("dialogue")
	dialogue_ui.open(npc_id)


func _unhandled_input(event: InputEvent) -> void:
	if not _game_started:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var key := event as InputEventKey
		if dialogue_ui.visible:
			return
		match key.keycode:
			KEY_ESCAPE:
				if any_panel_open():
					close_panels()
				else:
					_on_open_panel("settings")
				get_viewport().set_input_as_handled()
			KEY_P:
				_on_open_panel("phone")
				get_viewport().set_input_as_handled()
			KEY_M:
				_on_open_panel("map")
				get_viewport().set_input_as_handled()
			KEY_R:
				_on_open_panel("relations")
				get_viewport().set_input_as_handled()
			KEY_F3:
				_on_inspect_npc(GameManager.selected_npc if GameManager.selected_npc != "" else GameManager.last_inspected_npc)
				get_viewport().set_input_as_handled()
			KEY_F4:
				_on_open_panel("events")
				get_viewport().set_input_as_handled()
