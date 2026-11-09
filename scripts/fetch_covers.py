"""从 VNDB 拉取作品真实封面，存到 assets/covers/{id}.jpg。

- 封面图版权归原发行方所有，仅用于本地课程演示，请勿公开分发。
- 匹配策略：在搜索结果里优先挑「标题/别名」真正对应的那一条，
  而不是盲目取第一条（避免同厂商作品误匹配）。
- 运行：python scripts/fetch_covers.py
"""

import json
import time
import urllib.request
from pathlib import Path

from PIL import Image

BASE = Path(__file__).resolve().parent.parent
GAME_FILE = BASE / "data" / "games.json"
OUT_DIR = BASE / "assets" / "covers"

API = "https://api.vndb.org/kana/vn"
UA = "GalScope-demo/0.1 (course project, local only)"
MAX_DIM = 480

# 个别标题在 VNDB 里用原名搜不到或容易误匹配，手动指定搜索词
MANUAL = {
    "9nine": "9-nine- Kokonotsu Kokonoka Kokonoiro",
    "white_album2": "WHITE ALBUM2",
    "428": "428 封鎖された渋谷で",
    "nukige_shima": "抜きゲーみたいな島",
}


def _norm(text):
    # "".join(split()) 会把所有 Unicode 空白（含全角空格）去掉
    return (
        "".join((text or "").split())
        .replace("～", "")
        .replace("〜", "")
        .replace("ー", "")
        .replace("・", "")
        .replace("_", "")
        .lower()
    )


def vndb_search(term):
    body = json.dumps(
        {
            "filters": ["search", "=", term],
            "fields": "title,alttitle,image.url",
            "results": 8,
        }
    ).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode())


def pick_best(results, term):
    """在结果里挑标题/别名最贴合的那条，返回 image url 或 None。"""
    best = None
    best_score = -1
    term_n = _norm(term)

    for result in results:
        title = result.get("title") or ""
        alt = result.get("alttitle") or ""
        score = 0
        if _norm(title) == term_n:
            score += 3
        if _norm(title) in term_n or term_n in _norm(title):
            score += 2
        if _norm(alt) == term_n:
            score += 3
        if _norm(alt) in term_n or term_n in _norm(alt):
            score += 2

        url = (result.get("image") or {}).get("url")
        if url and score > best_score:
            best_score = score
            best = (result, url)

    return best


def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    path.write_bytes(data)

    # 压到合理尺寸，控制页面体积
    image = Image.open(path)
    w, h = image.size
    if max(w, h) > MAX_DIM:
        scale = MAX_DIM / max(w, h)
        image = image.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
        image.save(path, "JPEG", quality=86, optimize=True)
    return len(data)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    games = json.load(open(GAME_FILE, encoding="utf-8"))["games"]

    ok = 0
    failed = []

    for game in games:
        game_id = game["id"]
        term = MANUAL.get(game_id, game["title_original"])
        try:
            data = vndb_search(term)
            picked = pick_best(data.get("results") or [], term)

            if not picked:
                failed.append((game_id, "无匹配封面"))
                print(f"skip {game_id}  <- {term}")
                continue

            result, url = picked
            size = download(url, OUT_DIR / f"{game_id}.jpg")
            ok += 1
            print(f"ok   {game_id}  <- {result.get('title')}  ({size // 1024}KB)")

        except Exception as exc:
            failed.append((game_id, f"{type(exc).__name__}"))
            print(f"fail {game_id}  <- {term}")

        time.sleep(0.4)

    print(f"\n成功 {ok} / {len(games)}")
    if failed:
        print("失败/跳过：")
        for game_id, why in failed:
            print(f"  - {game_id}: {why}")


if __name__ == "__main__":
    main()
