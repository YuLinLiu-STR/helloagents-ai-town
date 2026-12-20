"""按需从 Godot 导出模板包（.tpz，本质为 ZIP）中只提取 Web 模板。

利用 HTTP Range 请求读取 ZIP 中央目录，仅下载 web_*.zip 与 version.txt，
避免下载 1.2GB 的完整模板包。
"""
from __future__ import annotations

import os
import struct
import sys
import time
import zipfile
from pathlib import Path

import httpx

URL = "https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_export_templates.tpz"
OUT_DIR = Path(os.environ.get("APPDATA", Path.home())) / "Godot" / "export_templates" / "4.8.stable"


def get_size(client: httpx.Client) -> int:
    r = client.head(URL, follow_redirects=True)
    r.raise_for_status()
    return int(r.headers["content-length"])


def fetch_range(client: httpx.Client, start: int, end: int) -> bytes:
    for attempt in range(6):
        try:
            r = client.get(URL, headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}, follow_redirects=True, timeout=60)
            if r.status_code in (200, 206):
                return r.content
            print("range status", r.status_code, "attempt", attempt)
        except Exception as exc:
            print("range error", type(exc).__name__, "attempt", attempt)
    raise RuntimeError(f"failed to fetch range {start}-{end}")


def fetch_chunked(client: httpx.Client, start: int, end: int, chunk: int = 512 * 1024) -> bytes:
    """分块下载，单块失败自动重试，避免整段重来。"""
    parts = []
    pos = start
    while pos <= end:
        c_end = min(end, pos + chunk - 1)
        last_err = None
        for attempt in range(12):
            try:
                r = client.get(URL, headers={"Range": f"bytes={pos}-{c_end}", "Accept-Encoding": "identity"},
                               follow_redirects=True, timeout=40)
                if r.status_code in (200, 206) and len(r.content) == c_end - pos + 1:
                    parts.append(r.content)
                    break
                last_err = f"status={r.status_code} len={len(r.content)}"
            except Exception as exc:
                last_err = type(exc).__name__
            time.sleep(1.0)
        else:
            raise RuntimeError(f"chunk failed {pos}-{c_end}: {last_err}")
        pos = c_end + 1
        if (pos - start) % (2 * 1024 * 1024) < chunk:
            print(f"  ... {pos - start} bytes", flush=True)
    return b"".join(parts)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with httpx.Client(trust_env=False, follow_redirects=True, timeout=60) as client:
        size = get_size(client)
        print("tpz size:", size)
        tail = fetch_range(client, max(0, size - 256 * 1024), size - 1)
        # 解析 End of Central Directory
        eocd = tail.rfind(b"PK\x05\x06")
        if eocd < 0:
            print("EOCD not found")
            return 1
        _sig, disk, cd_disk, n_disk, n_total, cd_size, cd_offset, comment_len = struct.unpack_from("<IHHHHIIH", tail, eocd)
        print("entries:", n_total, "cd_size:", cd_size, "cd_offset:", cd_offset)
        # 读取中央目录（可能较大，若不在 tail 中则单独拉取）
        if cd_offset >= size - len(tail):
            cd = tail[cd_offset - (size - len(tail)): cd_offset - (size - len(tail)) + cd_size]
        else:
            cd = fetch_range(client, cd_offset, cd_offset + cd_size - 1)
        entries = []
        pos = 0
        while pos < len(cd) and cd[pos:pos + 4] == b"PK\x01\x02":
            (sig, ver_made, ver_need, flag, method, mtime, mdate, crc, comp_size, uncomp_size,
             name_len, extra_len, comment_len, disk_start, int_attr, ext_attr, local_offset) = struct.unpack_from("<IHHHHHHIIIHHHHHII", cd, pos)
            name = cd[pos + 46: pos + 46 + name_len].decode("utf-8", "replace")
            entries.append({"name": name, "method": method, "comp_size": comp_size, "uncomp_size": uncomp_size,
                            "local_offset": local_offset, "crc": crc})
            pos += 46 + name_len + extra_len + comment_len
        for e in entries:
            if e["name"].startswith("templates/"):
                print(f"  {e['name']}  {e['comp_size']/1e6:.1f}MB -> {e['uncomp_size']/1e6:.1f}MB")
        wanted = [e for e in entries if e["name"].startswith("templates/web_") or e["name"] == "templates/version.txt"]
        if not wanted:
            print("no web templates found in archive")
            return 1
        for e in wanted:
            fname = Path(e["name"]).name
            target = OUT_DIR / fname
            if target.exists() and target.stat().st_size == e["uncomp_size"]:
                print("skip existing", fname)
                continue
            # 读取本地文件头
            head = fetch_range(client, e["local_offset"], e["local_offset"] + 29 + 1024)
            if head[:4] != b"PK\x03\x04":
                print("bad local header for", fname)
                return 1
            n_len, x_len = struct.unpack_from("<HH", head, 26)
            data_start = e["local_offset"] + 30 + n_len + x_len
            data_end = data_start + e["comp_size"] - 1
            print(f"downloading {fname}: {e['comp_size']/1e6:.1f} MB compressed", flush=True)
            raw = fetch_chunked(client, data_start, data_end)
            if e["method"] == 0:
                data = raw
            elif e["method"] == 8:
                import zlib
                data = zlib.decompress(raw, -15)
            else:
                print("unsupported method", e["method"])
                return 1
            if len(data) != e["uncomp_size"]:
                print("size mismatch", fname, len(data), e["uncomp_size"])
                return 1
            target.write_bytes(data)
            print("saved", target, len(data))
            if fname.endswith(".zip"):
                # 校验 zip 完整性
                with zipfile.ZipFile(target) as z:
                    bad = z.testzip()
                    print("  zip ok" if bad is None else f"  zip bad: {bad}")
    print("done ->", OUT_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
