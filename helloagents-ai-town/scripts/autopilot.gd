extends Node
## 自动截图脚本（仅用于开发验收）：
## 运行：godot --path helloagents-ai-town -- --autoshot=<输出目录>
## 真实操作游戏流程并保存运行截图，用于测试报告。

var out_dir: String = ""
var main: Node = null
var _log: Array = []


func start(main_node: Node, dir: String) -> void:
	main = main_node
	out_dir = dir
	DirAccess.make_dir_recursive_absolute(out_dir)
	_run()


func _shot(name: String) -> void:
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img: Image = get_viewport().get_texture().get_image()
	if img == null:
		print("[autoshot] null image for ", name)
		return
	var path := "%s/%s.png" % [out_dir, name]
	img.save_png(path)
	print("[autoshot] saved ", path)


func _wait(sec: float) -> void:
	await get_tree().create_timer(sec, true, false, true).timeout


func _run() -> void:
	await _wait(5.0)
	await _shot("01_title")
	# 进入 PLAY 模式
	main.call("_on_title_action", "play")
	var waited := 0.0
	while not bool(main.get("_game_started")) and waited < 20.0:
		await _wait(0.25)
		waited += 0.25
	if not bool(main.get("_game_started")):
		print("[autoshot] game did not start")
		get_tree().quit(1)
		return
	await _wait(2.2)
	await _shot("02_town_play")
	# 真实按键移动
	Input.action_press("move_right")
	await _wait(0.9)
	Input.action_release("move_right")
	Input.action_press("move_up")
	await _wait(0.5)
	Input.action_release("move_up")
	await _wait(0.4)
	await _shot("03_town_walk")
	# 对话
	EventBus.dialogue_requested.emit("zero")
	await _wait(1.4)
	await _shot("04_dialogue_open")
	var dlg: Node = main.get("dialogue_ui")
	dlg.call("_send", "你今天过得怎么样？")
	await _wait(3.0)
	await _shot("05_dialogue_reply")
	dlg.call("_send", "我叫小星，我最喜欢喝拿铁。")
	await _wait(2.8)
	await _shot("06_dialogue_memory")
	dlg.call("close")
	await _wait(0.6)
	# Agent 观察器
	main.call("_on_inspect_npc", "zero")
	await _wait(1.6)
	await _shot("07_inspector_status")
	var insp: Node = main.get("inspector")
	insp.call("_on_tab", "memory")
	await _wait(0.5)
	await _shot("08_inspector_memory")
	insp.call("_on_tab", "schedule")
	await _wait(0.4)
	await _shot("09_inspector_schedule")
	insp.call("_on_tab", "actions")
	await _wait(0.4)
	await _shot("10_inspector_actions")
	insp.call("close")
	await _wait(0.4)
	# 社会关系
	EventBus.open_panel.emit("relations")
	await _wait(1.4)
	await _shot("11_relationships")
	EventBus.close_all_panels.emit()
	await _wait(0.4)
	# 手机
	EventBus.open_panel.emit("phone")
	await _wait(1.4)
	await _shot("12_phone_messages")
	var phone: Node = main.get("phone_ui")
	phone.call("_on_app", "news")
	await _wait(1.0)
	await _shot("13_phone_news")
	phone.call("_on_app", "tasks")
	await _wait(0.8)
	await _shot("14_phone_tasks")
	phone.call("_on_app", "map")
	await _wait(0.8)
	await _shot("15_phone_map")
	phone.call("close")
	await _wait(0.4)
	# 事件与设置
	EventBus.open_panel.emit("events")
	await _wait(1.0)
	await _shot("16_events")
	EventBus.close_all_panels.emit()
	await _wait(0.3)
	EventBus.open_panel.emit("settings")
	await _wait(0.6)
	await _shot("17_settings")
	EventBus.close_all_panels.emit()
	await _wait(0.4)
	# 观察模式
	GameManager.set_mode("observe")
	await _wait(2.0)
	await _shot("18_observe_overview")
	GameManager.select_npc("zero")
	GameManager.set_follow("zero")
	EventBus.npc_selected.emit("zero")
	await _wait(2.2)
	await _shot("19_observe_follow")
	main.call("_on_inspect_npc", "rain")
	await _wait(1.5)
	await _shot("20_observe_inspector")
	EventBus.close_all_panels.emit()
	await _wait(0.4)
	GameManager.set_follow("")
	# 室内场景
	for sid in ["cafe", "office", "bar", "apartment"]:
		GameManager.set_mode("play")
		await SceneManager.change_scene(sid, "")
		await _wait(1.6)
		await _shot("21_scene_" + sid)
	# 回到小镇并退出
	GameManager.set_mode("play")
	await SceneManager.change_scene("town", "")
	await _wait(1.0)
	print("[autoshot] done")
	get_tree().quit(0)
