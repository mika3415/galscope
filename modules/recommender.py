"""GalScope 匹配层：口味画像 → 作品推荐。

说明（很重要）：
本模块目前是**规则化的内容匹配**，不是深度学习模型。
它的作用是把"用户六维偏好 + 题材兴趣 + 避雷项"和"作品六维特征 + 标签权重"
按可解释的方式算成一个匹配分，并生成人能够读懂的理由。
后续如果要引入深度学习，替换的是这里的打分函数，而不是界面。
"""

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
GAME_FILE = BASE_DIR / "data" / "games.json"

# 六个维度的键名，必须与 data/questions.json 的 dimensions 保持一致
DIM_KEYS = ["plot", "character", "emotion", "atmosphere", "pace", "experience"]

DIM_FULL = {
    "plot": "叙事偏好",
    "character": "角色偏好",
    "emotion": "情感偏好",
    "atmosphere": "世界与氛围偏好",
    "pace": "叙事节奏偏好",
    "experience": "交互体验偏好",
}

DIM_SHORT = {
    "plot": "叙事",
    "character": "角色",
    "emotion": "情感",
    "atmosphere": "氛围",
    "pace": "节奏",
    "experience": "体验",
}

# 匹配权重：越能决定"这部作品适不适合你"的维度，权重越高。
# 节奏与交互更多是"耐受度"，所以权重低一些。
DIM_WEIGHT = {
    "plot": 1.0,
    "character": 0.9,
    "emotion": 0.9,
    "atmosphere": 0.8,
    "pace": 0.55,
    "experience": 0.55,
}

# 维度 → 画像人设名
PERSONA = {
    "plot": "叙事侦探",
    "character": "角色共情",
    "emotion": "情感沉浸",
    "atmosphere": "氛围漫游",
    "pace": "长线慢热",
    "experience": "分支探索",
}

PERSONA_DESC = {
    "plot": "你会主动记住伏笔，享受信息差被回收的那一刻。比起「故事讲了什么」，你更在意「故事怎么讲」。",
    "character": "你记住的往往不是设定，而是某个人。人物的矛盾、成长和关系变化，是你投入下去的主要动力。",
    "emotion": "你愿意为一段故事付出真实的情绪。比起安全的圆满，你更能接受带有重量的结局。",
    "atmosphere": "你先被世界本身吸引：光影、季节、空气里的情绪。即使剧情平淡，只要氛围对了你也愿意待在里面。",
    "pace": "你不怕慢热和长文本，愿意用时间换铺垫。你会给作品足够的耐心，也期待它值得这份耐心。",
    "experience": "你享受「参与」：选择、分支、多结局、反复探索。被动阅读对你来说少了点乐趣。",
}


def load_games():
    """读取作品库。"""
    with open(GAME_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)
    return data["games"]


# =========================
# 1. 画像描述
# =========================


def describe_persona(dims):
    """根据六维分数生成一个人设名与一句描述。"""

    ranking = sorted(DIM_KEYS, key=lambda key: dims.get(key, 0), reverse=True)
    top1, top2 = ranking[0], ranking[1]
    v1, v2 = dims.get(top1, 0), dims.get(top2, 0)

    # 六维都很低 → 说明用户大量选择"没有固定偏好"
    if v1 < 55:
        return {
            "name": "均衡探索型",
            "tagline": "你的六个维度比较接近，没有特别偏执的取向。",
            "desc": "你更像一个开放型玩家：不会被单一类型绑住，更看重作品整体的完成度。",
            "top": ranking[:2],
        }

    if v2 < 62:
        name = f"{PERSONA[top1]}型"
    else:
        name = f"{PERSONA[top1]} × {PERSONA[top2]}型"

    return {
        "name": name,
        "tagline": f"你最看重{DIM_FULL[top1]}（{v1}），其次是{DIM_FULL[top2]}（{v2}）。",
        "desc": PERSONA_DESC[top1],
        "top": ranking[:2],
    }


# =========================
# 2. 打分
# =========================


def dimension_fit(user_dims, game_dims):
    """六维相似度：每个维度算 100 - 差值，再按权重平均。"""

    total, weight_sum = 0.0, 0.0
    details = []

    for key in DIM_KEYS:
        user_value = user_dims.get(key, 50)
        game_value = game_dims.get(key, 50)
        fit = 100 - abs(user_value - game_value)
        weight = DIM_WEIGHT[key]

        total += fit * weight
        weight_sum += weight

        details.append(
            {
                "key": key,
                "user": user_value,
                "game": game_value,
                "fit": fit,
            }
        )

    return total / weight_sum, details


def genre_fit(user_genres, game_tags):
    """题材匹配：用户勾选的题材里，作品覆盖到哪些。"""

    matched = [tag for tag in game_tags if tag["name"] in user_genres]

    if not matched:
        return 0.0, []

    # 最贴合的那个题材决定基础分，其余题材给少量加成
    best = max(tag["weight"] for tag in matched)
    extra = sum(tag["weight"] for tag in matched if tag["weight"] != best) * 0.25

    return min(100.0, best + extra), matched


def warning_hits(user_avoids, game_warnings):
    """避雷项命中：用户勾了"不想看"，作品又有该内容警告。"""
    return [item for item in game_warnings if item in user_avoids]


def recommend(profile, games, top_n=3):
    """
    profile 需要包含：
      dims   : {"plot": 88, ...}
      genres : ["科幻", "悬疑"]
      avoids : ["悲剧"]
    """

    results = []

    for game in games:
        dim_score, details = dimension_fit(profile["dims"], game["dims"])
        genre_score, matched = genre_fit(profile.get("genres", []), game.get("tags", []))

        # 没有勾选题材时，只用六维打分，避免被"题材 0 分"拉低
        if profile.get("genres"):
            base = 0.72 * dim_score + 0.28 * genre_score
        else:
            base = dim_score

        hits = warning_hits(profile.get("avoids", []), game.get("warnings", []))
        penalty = min(18, 6 * len(hits))

        score = max(0.0, min(100.0, base - penalty))

        results.append(
            {
                "game": game,
                "score": round(score),
                "dim_score": round(dim_score, 1),
                "genre_score": round(genre_score, 1),
                "matched": matched,
                "hits": hits,
                "details": details,
            }
        )

    results.sort(key=lambda item: (-item["score"], item["game"]["year"]))
    return results[:top_n]


# =========================
# 3. 推荐理由
# =========================


def build_reasons(item, profile):
    """把打分过程翻译成人话。

    原则：从「用户最看重的那一两个维度」出发，看作品是否也在同一个方向，
    而不是机械地挑「差距最小」的维度——那样容易挑中无关紧要的维度。
    """

    user_dims = profile["dims"]
    game_dims = item["game"]["dims"]
    reasons = []

    # 用户得分最高的两个维度，如果作品也偏同一方向，就作为理由
    top_keys = sorted(DIM_KEYS, key=lambda key: -user_dims.get(key, 0))[:2]

    for key in top_keys:
        user_value = user_dims.get(key, 50)
        game_value = game_dims.get(key, 50)

        if game_value >= 60 and abs(user_value - game_value) <= 15:
            reasons.append(
                f"在「{DIM_FULL[key]}」上与你同频（你 {user_value} / 作品 {game_value}）"
            )

    # 命中的题材
    if item["matched"]:
        names = "、".join(tag["name"] for tag in item["matched"])
        reasons.append(f"命中你选择的题材：{names}")

    # 兜底理由
    if not reasons:
        reasons.append("六维分布与你的整体偏好较为接近")

    return reasons
