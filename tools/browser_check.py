"""用真实 Chrome（无头 + SwiftShader WebGL）加载 Web 导出产物并模拟点击，验证浏览器端可运行。

用法： python tools/browser_check.py [输出目录] [URL]
依赖： websockets（后端 requirements 已包含）
"""
from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import websockets

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
PORT = 9333


class CDP:
    def __init__(self, ws):
        self.ws = ws
        self.counter = 0
        self.pending: dict[int, asyncio.Future] = {}
        self.events: list[dict] = []
        self.logs: list[tuple] = []
        self.reader = asyncio.create_task(self._read())

    async def _read(self):
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                if "id" in msg and msg["id"] in self.pending:
                    fut = self.pending.pop(msg["id"])
                    if not fut.done():
                        fut.set_result(msg)
                else:
                    self.events.append(msg)
                    self._collect(msg)
        except Exception:
            pass

    def _collect(self, msg: dict):
        m = msg.get("method", "")
        p = msg.get("params", {})
        if m == "Runtime.consoleAPICalled":
            text = " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", []))
            self.logs.append(("console", p.get("type", ""), text[:300]))
        elif m == "Log.entryAdded":
            e = p.get("entry", {})
            self.logs.append(("log", e.get("level", ""), str(e.get("text", ""))[:300]))
        elif m == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            self.logs.append(("exception", d.get("text", ""), str(d.get("exception", {}).get("description", ""))[:300]))

    async def send(self, method: str, params: dict | None = None, timeout: float = 30.0) -> dict:
        self.counter += 1
        cid = self.counter
        fut = asyncio.get_event_loop().create_future()
        self.pending[cid] = fut
        await self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        return await asyncio.wait_for(fut, timeout)

    async def eval(self, expr: str):
        r = await self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        return r.get("result", {}).get("result", {}).get("value")

    async def screenshot(self, path: Path):
        r = await self.send("Page.captureScreenshot", {"format": "png"})
        data = r.get("result", {}).get("data")
        if data:
            path.write_bytes(base64.b64decode(data))
            print(f"[browser] screenshot saved: {path}", flush=True)

    async def click(self, x: int, y: int):
        for t in ("mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", {"type": t, "x": x, "y": y, "button": "left", "clickCount": 1})

    async def key(self, key: str, code: str, key_code: int):
        await self.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": code, "windowsVirtualKeyCode": key_code, "nativeVirtualKeyCode": key_code})
        await asyncio.sleep(0.1)
        await self.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": code, "windowsVirtualKeyCode": key_code, "nativeVirtualKeyCode": key_code})


async def main():
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "D:/tools/godot/web_shots")
    url = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:8000/"
    out_dir.mkdir(parents=True, exist_ok=True)
    chrome = next((c for c in CHROME_CANDIDATES if os.path.exists(c)), None)
    if chrome is None:
        print("[browser] Chrome/Edge not found")
        sys.exit(2)
    profile = tempfile.mkdtemp(prefix="neon_chrome_")
    args = [
        chrome, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
        "--window-size=1280,720", "--force-device-scale-factor=1", "--hide-scrollbars", "--mute-audio",
        "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
        "--autoplay-policy=no-user-gesture-required", "--no-first-run", "--no-default-browser-check",
        "about:blank",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    report = {"ok": False, "url": url, "logs": [], "checks": {}}
    try:
        ws_url = None
        for _ in range(80):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=2) as r:
                    targets = json.loads(r.read().decode("utf-8"))
                pages = [t for t in targets if t.get("type") == "page"]
                if pages:
                    ws_url = pages[0]["webSocketDebuggerUrl"]
                    break
            except Exception:
                pass
            await asyncio.sleep(0.4)
        if ws_url is None:
            raise RuntimeError("Chrome DevTools endpoint not available")
        async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
            cdp = CDP(ws)
            await cdp.send("Page.enable")
            await cdp.send("Runtime.enable")
            await cdp.send("Log.enable")
            await cdp.send("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False})
            t0 = time.time()
            await cdp.send("Page.navigate", {"url": url})
            # 等待 canvas 出现
            canvas_ok = False
            for _ in range(90):
                await asyncio.sleep(0.5)
                try:
                    has = await cdp.eval("(() => { const c = document.querySelector('canvas'); return c ? [c.width, c.height, window.innerWidth, window.innerHeight] : null; })()")
                except Exception:
                    has = None
                if has:
                    canvas_ok = True
                    report["checks"]["canvas"] = has
                    break
            report["checks"]["canvas_found"] = canvas_ok
            print("[browser] canvas:", report["checks"].get("canvas"), "after", round(time.time() - t0, 1), "s", flush=True)
            # 等待资源加载完成（标题界面出现 PLAY 按钮）
            await asyncio.sleep(14.0)
            await cdp.screenshot(out_dir / "web_01_title.png")
            info = await cdp.eval("(() => ({title: document.title, canvas: !!document.querySelector('canvas'), status: document.getElementById('status') ? document.getElementById('status').textContent : null}))()")
            report["checks"]["title_info"] = info
            print("[browser] title info:", info, flush=True)
            # 点击 PLAY（1280x720 下按钮中心约 640, 397）
            await cdp.click(640, 397)
            await asyncio.sleep(18.0)
            await cdp.screenshot(out_dir / "web_02_after_play.png")
            # 键盘移动：按住 D + W 一小段
            await cdp.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "d", "code": "KeyD", "windowsVirtualKeyCode": 68, "nativeVirtualKeyCode": 68})
            await asyncio.sleep(1.6)
            await cdp.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "d", "code": "KeyD", "windowsVirtualKeyCode": 68, "nativeVirtualKeyCode": 68})
            await asyncio.sleep(0.6)
            await cdp.screenshot(out_dir / "web_03_after_walk.png")
            # 按 P 打开手机
            await cdp.key("p", "KeyP", 80)
            await asyncio.sleep(5.0)
            await cdp.screenshot(out_dir / "web_04_phone_messages.png")
            # 手机内切换：好友 / 新闻
            await cdp.click(760, 105)
            await asyncio.sleep(3.5)
            await cdp.screenshot(out_dir / "web_05_phone_friends.png")
            await cdp.click(640, 151)
            await asyncio.sleep(3.5)
            await cdp.screenshot(out_dir / "web_06_phone_news.png")
            # 关闭手机，打开关系面板（R）
            await cdp.key("Escape", "Escape", 27)
            await asyncio.sleep(1.0)
            await cdp.key("r", "KeyR", 82)
            await asyncio.sleep(5.0)
            await cdp.screenshot(out_dir / "web_07_relationships.png")
            await cdp.key("Escape", "Escape", 27)
            await asyncio.sleep(1.0)
            # 事件面板（F4）
            await cdp.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "F4", "code": "F4", "windowsVirtualKeyCode": 115, "nativeVirtualKeyCode": 115})
            await cdp.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "F4", "code": "F4", "windowsVirtualKeyCode": 115, "nativeVirtualKeyCode": 115})
            await asyncio.sleep(9.0)
            await cdp.screenshot(out_dir / "web_08_events.png")
            report["logs"] = cdp.logs[:80]
            report["ok"] = bool(canvas_ok)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)
    Path(out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("[browser] done ok=", report["ok"], "logs=", len(report["logs"]), flush=True)
    for l in report["logs"][:20]:
        print("   ", l)
    sys.exit(0 if report["ok"] else 1)


if __name__ == "__main__":
    asyncio.run(main())
