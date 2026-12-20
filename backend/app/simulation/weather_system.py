"""天气系统：晴天 → 多云 → 小雨 → 大雨 的马尔可夫转移。"""
from __future__ import annotations

import random

WEATHER_TYPES = ["clear", "cloudy", "light_rain", "heavy_rain"]

# 当前天气 -> [(下一天气, 权重)]
TRANSITIONS: dict[str, list[tuple[str, int]]] = {
    "clear": [("clear", 45), ("cloudy", 40), ("light_rain", 15)],
    "cloudy": [("clear", 30), ("cloudy", 25), ("light_rain", 35), ("heavy_rain", 10)],
    "light_rain": [("cloudy", 35), ("light_rain", 35), ("heavy_rain", 20), ("clear", 10)],
    "heavy_rain": [("light_rain", 50), ("cloudy", 30), ("heavy_rain", 20)],
}

# 不同时段的天气倾向修正
NIGHT_RAIN_BIAS = {"clear": 0.7, "cloudy": 1.0, "light_rain": 1.3, "heavy_rain": 1.2}


class WeatherSystem:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def next_weather(self, current: str, hour: int, avoid: str | None = None) -> str:
        options = TRANSITIONS.get(current, TRANSITIONS["clear"])
        weights = []
        for w, wt in options:
            bias = NIGHT_RAIN_BIAS.get(w, 1.0) if (hour >= 20 or hour < 6) else 1.0
            if avoid and w == avoid:
                wt = max(1, wt // 4)
            weights.append(wt * bias)
        total = sum(weights)
        r = self.rng.uniform(0, total)
        acc = 0.0
        for (w, _), wt in zip(options, weights):
            acc += wt
            if r <= acc:
                return w
        return options[-1][0]

    def duration_minutes(self, weather: str) -> int:
        base = {"clear": 90, "cloudy": 60, "light_rain": 55, "heavy_rain": 35}[weather]
        return base + self.rng.randint(-10, 15)
