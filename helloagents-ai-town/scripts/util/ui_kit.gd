class_name UIKit
## 统一 UI 构建工具：赛博朋克像素风配色与控件工厂。

const C_BG := Color("101426")
const C_PANEL := Color("171D34")
const C_PANEL_LIGHT := Color("1E2844")
const C_BORDER := Color("2E3C60")
const C_CYAN := Color("00F5FF")
const C_PINK := Color("FF4FA3")
const C_PURPLE := Color("A66CFF")
const C_GREEN := Color("65F7AD")
const C_YELLOW := Color("FFD166")
const C_ORANGE := Color("FFB86B")
const C_TEXT := Color("E4ECFF")
const C_TEXT2 := Color("91A2C6")
const C_DANGER := Color("FF647C")

const EMOTION_LABELS := {
	"neutral": "平静", "happy": "开心", "sad": "难过", "angry": "生气", "tired": "疲惫", "excited": "兴奋",
	"calm": "从容", "curious": "好奇", "focused": "专注", "confident": "自信", "relaxed": "放松",
	"sleepy": "困倦", "stressed": "压力大", "hungry": "饿了", "confused": "困惑", "aloof": "高冷",
	"grateful": "感激", "worried": "担心", "shy": "害羞", "busy": "忙碌",
}

const ACTION_LABELS := {
	"idle": "发呆", "walk": "散步", "move_to": "移动中", "work": "工作", "sit": "坐着", "eat": "用餐",
	"drink_coffee": "喝咖啡", "rest": "休息", "talk": "交谈", "read": "阅读", "use_computer": "使用电脑",
	"play_music": "演奏音乐", "observe": "观察", "sleep": "睡觉", "wake_up": "起床", "free_time": "自由活动",
	"charge": "充电", "meeting": "开会", "attend_meeting": "参加会议", "repair_coffee": "修理咖啡机",
	"inspect_server": "检查服务器", "turn_on_emergency_light": "打开应急灯", "find_charging_station": "寻找充电站",
	"find_shelter": "寻找避雨处", "observe_rain": "看雨", "watch_show": "看演出", "search_cat": "寻找 Pixel",
	"hide": "躲起来", "promote_coffee": "推荐新品", "inspect_robot": "检查机器人", "barista": "制作咖啡",
}

const WEATHER_LABELS := {"clear": "晴", "cloudy": "多云", "light_rain": "小雨", "heavy_rain": "大雨"}
const SCENE_LABELS := {
	"town": "霓虹小镇 · 主街", "office": "NEON TECH 科技公司", "cafe": "猫咪咖啡厅",
	"apartment": "玩家公寓 302", "bar": "MOON 地下酒吧",
}


static func hex(c: String) -> Color:
	return Color(c)


static func emotion_label(e: String) -> String:
	return str(EMOTION_LABELS.get(e, e))


static func action_label(a: String) -> String:
	return str(ACTION_LABELS.get(a, a))


static func weather_label(w: String) -> String:
	return str(WEATHER_LABELS.get(w, w))


static func scene_label(s: String) -> String:
	return str(SCENE_LABELS.get(s, s))


static func stylebox(bg: Color, border: Color = Color(0, 0, 0, 0), radius: int = 8, border_w: int = 2, pad: int = 10) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(border_w)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = pad
	sb.content_margin_right = pad
	sb.content_margin_top = pad
	sb.content_margin_bottom = pad
	sb.anti_aliasing = false
	return sb


static func panel(bg: Color = C_PANEL, border: Color = C_BORDER, radius: int = 10, pad: int = 12, alpha: float = 0.96) -> PanelContainer:
	var p := PanelContainer.new()
	var c := bg
	c.a = alpha
	var sb := stylebox(c, border, radius, 2, pad)
	sb.shadow_color = Color(0.0, 0.0, 0.0, 0.35)
	sb.shadow_size = 6
	sb.shadow_offset = Vector2(0, 3)
	p.add_theme_stylebox_override("panel", sb)
	return p


static func label(text: String, size: int = 16, color: Color = C_TEXT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


static func wrapped_label(text: String, size: int = 16, color: Color = C_TEXT, width: float = 300.0) -> Label:
	var l := label(text, size, color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(width, 0)
	return l


static func button(text: String, accent: Color = C_CYAN, size: int = 16, pad_h: int = 14, pad_v: int = 7) -> Button:
	var b := Button.new()
	b.text = text
	b.focus_mode = Control.FOCUS_NONE
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.add_theme_font_size_override("font_size", size)
	b.add_theme_color_override("font_color", accent.lightened(0.25))
	b.add_theme_color_override("font_hover_color", Color.WHITE)
	b.add_theme_color_override("font_pressed_color", accent)
	b.add_theme_color_override("font_disabled_color", C_TEXT2.darkened(0.3))
	var normal := stylebox(Color(accent.r * 0.16, accent.g * 0.16, accent.b * 0.16, 0.92), accent.darkened(0.35), 6, 2, 0)
	normal.content_margin_left = pad_h
	normal.content_margin_right = pad_h
	normal.content_margin_top = pad_v
	normal.content_margin_bottom = pad_v
	var hover := normal.duplicate() as StyleBoxFlat
	hover.bg_color = Color(accent.r * 0.26, accent.g * 0.26, accent.b * 0.26, 0.98)
	hover.border_color = accent
	var pressed := normal.duplicate() as StyleBoxFlat
	pressed.bg_color = Color(accent.r * 0.36, accent.g * 0.36, accent.b * 0.36, 1.0)
	pressed.border_color = accent.lightened(0.3)
	var disabled := normal.duplicate() as StyleBoxFlat
	disabled.bg_color = Color(0.12, 0.14, 0.22, 0.7)
	disabled.border_color = C_BORDER
	b.add_theme_stylebox_override("normal", normal)
	b.add_theme_stylebox_override("hover", hover)
	b.add_theme_stylebox_override("pressed", pressed)
	b.add_theme_stylebox_override("disabled", disabled)
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	return b


static func bar(value: float, max_value: float, color: Color, width: float = 160.0, height: float = 10.0) -> ProgressBar:
	var pb := ProgressBar.new()
	pb.min_value = 0.0
	pb.max_value = max_value
	pb.value = clampf(value, 0.0, max_value)
	pb.show_percentage = false
	pb.custom_minimum_size = Vector2(width, height)
	pb.add_theme_stylebox_override("background", stylebox(Color("0C1224"), Color(0, 0, 0, 0), 3, 0, 0))
	var fill := stylebox(color, Color(0, 0, 0, 0), 3, 0, 0)
	pb.add_theme_stylebox_override("fill", fill)
	return pb


static func sep(color: Color = C_BORDER) -> ColorRect:
	var r := ColorRect.new()
	r.color = color
	r.custom_minimum_size = Vector2(1, 1)
	return r


static func full_rect(c: Control) -> void:
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.offset_left = 0
	c.offset_top = 0
	c.offset_right = 0
	c.offset_bottom = 0


static func texture(path: String) -> Texture2D:
	if ResourceLoader.exists(path):
		return load(path) as Texture2D
	return null


static func format_time(hour: int, minute: int) -> String:
	return "%02d:%02d" % [hour, minute]


static func day_label(day: int) -> String:
	return "DAY %02d" % day
