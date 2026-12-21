extends Node
## 音频管理：BGM / 环境音 / 音效。首次用户点击后初始化（符合浏览器自动播放策略）。

const BGM := {
	"bgm_town": "res://assets/audio/bgm/bgm_town.wav",
	"bgm_indoor": "res://assets/audio/bgm/bgm_indoor.wav",
	"bgm_cafe": "res://assets/audio/bgm/bgm_cafe.wav",
	"bgm_bar": "res://assets/audio/bgm/bgm_bar.wav",
}
const AMBIENT := {
	"ambient_street": "res://assets/audio/ambient/ambient_street.wav",
	"ambient_office": "res://assets/audio/ambient/ambient_office.wav",
	"ambient_cafe": "res://assets/audio/ambient/ambient_cafe.wav",
	"ambient_room": "res://assets/audio/ambient/ambient_room.wav",
	"ambient_bar": "res://assets/audio/ambient/ambient_bar.wav",
}
const SFX := {
	"click": "res://assets/audio/sfx/sfx_click.wav",
	"open": "res://assets/audio/sfx/sfx_open.wav",
	"close": "res://assets/audio/sfx/sfx_close.wav",
	"talk": "res://assets/audio/sfx/sfx_talk.wav",
	"coin": "res://assets/audio/sfx/sfx_coin.wav",
	"error": "res://assets/audio/sfx/sfx_error.wav",
	"breath": "res://assets/audio/sfx/sfx_breath.wav",
	"step": "res://assets/audio/sfx/sfx_step.wav",
}
const SCENE_AUDIO := {
	"town": ["bgm_town", "ambient_street"],
	"office": ["bgm_indoor", "ambient_office"],
	"cafe": ["bgm_cafe", "ambient_cafe"],
	"apartment": ["bgm_indoor", "ambient_room"],
	"bar": ["bgm_bar", "ambient_bar"],
}

var _bgm_player: AudioStreamPlayer
var _ambient_player: AudioStreamPlayer
var _sfx_players: Array[AudioStreamPlayer] = []
var _sfx_cache: Dictionary = {}
var _current_bgm: String = ""
var _current_ambient: String = ""
var _tween: Tween


func init_audio() -> void:
	if GameManager.audio_ready:
		return
	_bgm_player = AudioStreamPlayer.new()
	_bgm_player.name = "BgmPlayer"
	add_child(_bgm_player)
	_ambient_player = AudioStreamPlayer.new()
	_ambient_player.name = "AmbientPlayer"
	add_child(_ambient_player)
	for i in 4:
		var p := AudioStreamPlayer.new()
		p.name = "SfxPlayer%d" % i
		add_child(p)
		_sfx_players.append(p)
	GameManager.audio_ready = true
	apply_volumes()


func apply_volumes() -> void:
	if not GameManager.audio_ready:
		return
	if _bgm_player != null:
		_bgm_player.volume_db = linear_to_db(maxf(0.001, GameManager.bgm_volume * 0.55))
	if _ambient_player != null:
		_ambient_player.volume_db = linear_to_db(maxf(0.001, GameManager.sfx_volume * 0.5))


func _load_loop(path: String) -> AudioStream:
	var stream: AudioStream = load(path)
	if stream is AudioStreamWAV:
		var wav := stream as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	return stream


func play_scene(scene_id: String) -> void:
	if not GameManager.audio_ready:
		return
	var pair: Array = SCENE_AUDIO.get(scene_id, SCENE_AUDIO["town"])
	_play_bgm(pair[0])
	_play_ambient(pair[1])


func _play_bgm(track: String) -> void:
	if _current_bgm == track:
		return
	_current_bgm = track
	if _bgm_player == null or not BGM.has(track):
		return
	_bgm_player.stop()
	_bgm_player.stream = _load_loop(BGM[track])
	_bgm_player.volume_db = -40.0
	_bgm_player.play()
	if _tween != null:
		_tween.kill()
	_tween = create_tween()
	_tween.tween_property(_bgm_player, "volume_db", linear_to_db(maxf(0.001, GameManager.bgm_volume * 0.55)), 1.2)


func _play_ambient(track: String) -> void:
	if _current_ambient == track:
		return
	_current_ambient = track
	if _ambient_player == null or not AMBIENT.has(track):
		return
	_ambient_player.stop()
	_ambient_player.stream = _load_loop(AMBIENT[track])
	_ambient_player.volume_db = linear_to_db(maxf(0.001, GameManager.sfx_volume * 0.5))
	_ambient_player.play()


func play_sfx(name: String, volume: float = 1.0, pitch: float = 1.0) -> void:
	if not GameManager.audio_ready or not SFX.has(name):
		return
	if not _sfx_cache.has(name):
		_sfx_cache[name] = load(SFX[name])
	for p in _sfx_players:
		if not p.playing:
			p.stream = _sfx_cache[name]
			p.volume_db = linear_to_db(maxf(0.001, GameManager.sfx_volume * volume * 0.7))
			p.pitch_scale = pitch
			p.play()
			return
	var first := _sfx_players[0]
	first.stream = _sfx_cache[name]
	first.volume_db = linear_to_db(maxf(0.001, GameManager.sfx_volume * volume * 0.7))
	first.pitch_scale = pitch
	first.play()
