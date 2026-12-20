"""地点注册表与导航图（由 tools/art/layout.py 生成的数据驱动）。"""
from __future__ import annotations

import heapq
import math
from functools import lru_cache
from pathlib import Path

import yaml

from app.config import get_settings


class LocationGraph:
    def __init__(self, data: dict):
        self.tile_size: int = data.get("tile_size", 32)
        self.scenes: dict = data["scenes"]
        self._adj: dict[str, dict[str, list[tuple[str, float]]]] = {}
        self._spot_scene: dict[str, str] = {}
        self._spot_pos: dict[str, tuple[float, float]] = {}
        for sid, sc in self.scenes.items():
            adj: dict[str, list[tuple[str, float]]] = {k: [] for k in sc["nodes"]}
            for a, b, w in sc["edges"]:
                adj.setdefault(a, []).append((b, float(w)))
                adj.setdefault(b, []).append((a, float(w)))
            self._adj[sid] = adj
            for spot_id, spot in sc["spots"].items():
                self._spot_scene[spot_id] = sid
                self._spot_pos[spot_id] = (float(spot["pos"][0]), float(spot["pos"][1]))

    # ---- 查询 ----
    def scene(self, scene_id: str) -> dict:
        return self.scenes[scene_id]

    def spot(self, spot_id: str) -> dict | None:
        sid = self._spot_scene.get(spot_id)
        if not sid:
            return None
        return self.scenes[sid]["spots"][spot_id]

    def spot_scene(self, spot_id: str) -> str | None:
        return self._spot_scene.get(spot_id)

    def spot_pos(self, spot_id: str) -> tuple[float, float] | None:
        return self._spot_pos.get(spot_id)

    def spots_with_tag(self, scene_id: str, tags: list[str] | set[str]) -> list[str]:
        out = []
        for spot_id, spot in self.scenes[scene_id]["spots"].items():
            if set(tags) & set(spot.get("tags", [])):
                out.append(spot_id)
        return out

    def door(self, scene_id: str, door_id: str) -> dict | None:
        for d in self.scenes[scene_id].get("doors", []):
            if d["id"] == door_id:
                return d
        return None

    def exit_door(self, scene_id: str) -> dict | None:
        for d in self.scenes[scene_id].get("doors", []):
            if d.get("target_scene"):
                return d
        return None

    def spawn(self, scene_id: str) -> tuple[float, float]:
        sp = self.scenes[scene_id]["spawn"]
        return float(sp[0]), float(sp[1])

    # ---- 寻路 ----
    def _nearest_nodes(self, scene_id: str, x: float, y: float, k: int = 3) -> list[tuple[str, float]]:
        nodes = self.scenes[scene_id]["nodes"]
        best: list[tuple[float, str]] = []
        for nid, (nx, ny) in nodes.items():
            if not nid.startswith("n"):
                continue
            d = (nx - x) ** 2 + (ny - y) ** 2
            if len(best) < k:
                best.append((d, nid))
                best.sort()
            elif d < best[-1][0]:
                best[-1] = (d, nid)
                best.sort()
        return [(nid, math.sqrt(d)) for d, nid in best]

    def find_path(self, scene_id: str, start: tuple[float, float], target_spot_id: str) -> list[tuple[float, float]] | None:
        """返回从 start 到 target_spot 的像素路径（含起点与终点），无路径返回 None。"""
        sc = self.scenes.get(scene_id)
        if not sc:
            return None
        if target_spot_id not in sc["spots"]:
            return None
        tx, ty = sc["spots"][target_spot_id]["pos"]
        target = (float(tx), float(ty))
        sx, sy = float(start[0]), float(start[1])
        if math.hypot(tx - sx, ty - sy) < 6:
            return [target]

        adj = self._adj[scene_id]
        nodes = sc["nodes"]
        dist: dict[str, float] = {}
        prev: dict[str, str] = {}
        pq: list[tuple[float, str]] = []

        for nid, d in self._nearest_nodes(scene_id, sx, sy, k=4):
            if nid in adj:
                if d < dist.get(nid, 1e18):
                    dist[nid] = d
                    heapq.heappush(pq, (d, nid))

        found = False
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist.get(u, 1e18):
                continue
            if u == target_spot_id:
                found = True
                break
            for v, w in adj.get(u, []):
                nd = d + w
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))

        if not found:
            return None
        # 回溯节点序列（不含起点虚拟边）
        chain: list[str] = []
        cur = target_spot_id
        while cur in prev:
            chain.append(cur)
            cur = prev[cur]
        chain.append(cur)
        chain.reverse()
        # chain[0] 是最近图节点（或 target 本身）；起点坐标单独放在最前
        points: list[tuple[float, float]] = [(sx, sy)]
        for nid in chain:
            if nid == target_spot_id:
                points.append(target)
            else:
                nx, ny = nodes[nid]
                points.append((float(nx), float(ny)))
        # 去掉相邻重复点
        cleaned: list[tuple[float, float]] = []
        for p in points:
            if not cleaned or math.hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1.0:
                cleaned.append(p)
        if len(cleaned) == 1:
            cleaned.append(target)
        return cleaned

    def path_length(self, points: list[tuple[float, float]]) -> float:
        return sum(math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1]) for i in range(len(points) - 1))


@lru_cache(maxsize=1)
def get_location_graph() -> LocationGraph:
    path = Path(get_settings().data_dir) / "locations" / "locations.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return LocationGraph(data)
