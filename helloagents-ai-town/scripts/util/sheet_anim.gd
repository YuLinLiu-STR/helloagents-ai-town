class_name SheetAnim
## 把 10 列 × 4 行 的角色精灵表（32x48/帧）构建为 SpriteFrames。

const FRAME_W := 32
const FRAME_H := 48
const DIRS := ["down", "left", "right", "up"]
const IDLE_FRAMES := 4
const WALK_FRAMES := 6


static func build_frames(sheet: Texture2D) -> SpriteFrames:
	var sf := SpriteFrames.new()
	if sf.has_animation("default"):
		sf.remove_animation("default")
	for r in 4:
		var dir: String = DIRS[r]
		for kind in ["idle", "walk"]:
			var anim := "%s_%s" % [kind, dir]
			sf.add_animation(anim)
			sf.set_animation_speed(anim, 4.0 if kind == "idle" else 9.0)
			sf.set_animation_loop(anim, true)
			var start_col := 0 if kind == "idle" else IDLE_FRAMES
			var count := IDLE_FRAMES if kind == "idle" else WALK_FRAMES
			for i in count:
				var at := AtlasTexture.new()
				at.atlas = sheet
				at.region = Rect2((start_col + i) * FRAME_W, r * FRAME_H, FRAME_W, FRAME_H)
				sf.add_frame(anim, at)
	return sf
