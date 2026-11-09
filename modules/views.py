"""GalScope 页面层：首页、问卷、画像与推荐结果。

每个 render_xxx 函数负责画一个页面，业务逻辑调用 modules 里的其他模块。
"""

import streamlit as st

from modules import theme
from modules.recommender import (
    DIM_KEYS,
    DIM_SHORT,
    build_reasons,
    describe_persona,
    recommend,
)
from modules.scoring import calculate_scores


# 维度 → 问卷步骤标题用的短名
DIM_TITLE = {
    "plot": "叙事",
    "character": "角色",
    "emotion": "情感",
    "atmosphere": "世界与氛围",
    "pace": "节奏",
    "experience": "体验",
}

SINGLES_PER_STEP = 6

# 示例画像：首页"看一份示例"用，不必真的答完 20 题
DEMO_PROFILE = {
    "dims": {"plot": 88, "character": 72, "emotion": 85, "atmosphere": 78, "pace": 66, "experience": 58},
    "genres": ["科幻", "悬疑", "心理"],
    "avoids": ["恐怖"],
}


# =========================
# 通用小工具
# =========================


def go(page):
    """切换页面。"""
    st.session_state["page"] = page


def clear_answers(questions):
    """清空问卷的答案与控件状态。"""

    st.session_state["answers"] = {}

    for question in questions:
        st.session_state.pop(f"r::{question['id']}", None)
        for option in question["options"]:
            st.session_state.pop(f"c::{question['id']}::{option['id']}", None)


def build_steps(questions):
    """把题目切成若干步：单选题每 6 题一步，多选题放最后一步。"""

    singles = [q for q in questions if q["type"] == "single"]
    multiples = [q for q in questions if q["type"] == "multiple"]

    steps = []
    for start in range(0, len(singles), SINGLES_PER_STEP):
        chunk = singles[start:start + SINGLES_PER_STEP]
        dimensions = []
        for question in chunk:
            dimension = question.get("dimension")
            if dimension and dimension not in dimensions:
                dimensions.append(dimension)
        title = " · ".join(DIM_TITLE.get(d, d) for d in dimensions)
        steps.append({"title": title, "questions": chunk})

    if multiples:
        steps.append({"title": "题材与边界", "questions": multiples})

    return steps


def option_tags(questions, question_id):
    """把多选题选中的选项 id 转成 tag 名称。"""

    result = []
    selected = st.session_state.get("answers", {}).get(question_id, [])

    for question in questions:
        if question["id"] != question_id:
            continue
        for option in question["options"]:
            if option["id"] in selected and option.get("tag"):
                result.append(option["tag"])

    return result


# =========================
# 顶部导航
# =========================


def render_nav(page):
    col_brand, col_home, col_quiz, col_library, col_result = st.columns(
        [3.0, 1, 1, 1, 1], vertical_alignment="center"
    )

    with col_brand:
        st.html(
            '<div class="brand"><b>GAL<i>SCOPE</i></b>'
            "<small>你的 Galgame 口味雷达</small></div>"
        )

    for column, key, label in [
        (col_home, "home", "首页"),
        (col_quiz, "quiz", "问卷"),
        (col_library, "library", "作品库"),
        (col_result, "result", "我的画像"),
    ]:
        with column:
            if st.button(
                label,
                key=f"nav_{key}",
                type="primary" if page == key else "secondary",
                width="stretch",
            ):
                go(key)
                st.rerun()


# =========================
# 一、首页
# =========================


def render_home(questions, dimensions, games):
    st.html(theme.hero(games))

    with st.container(key="home_cta"):
        col_a, col_b, col_c = st.columns([1.15, 1.15, 2.4], vertical_alignment="center")
        with col_a:
            if st.button("开始 20 题测试", type="primary", width="stretch"):
                clear_answers(questions)
                st.session_state["step"] = 0
                go("quiz")
                st.rerun()
        with col_b:
            if st.button("看一份示例画像", width="stretch"):
                st.session_state["results"] = dict(DEMO_PROFILE["dims"])
                st.session_state["genres"] = list(DEMO_PROFILE["genres"])
                st.session_state["avoids"] = list(DEMO_PROFILE["avoids"])
                st.session_state["demo"] = True
                go("result")
                st.rerun()

    st.html(
        theme.stats(
            [
                ("20", "道偏好问题"),
                ("6", "个画像维度"),
                (str(len(games)), "部示例作品"),
                ("0", "部成人向作品"),
            ]
        )
    )

    st.html(
        theme.section(
            "01 · 流程",
            "三步，得到一份能解释的画像",
            "不做玄学推荐：每一个分数从哪里来，都可以在结果页看到。",
        )
    )
    st.html(
        theme.flow_cards(
            [
                ("回答问卷", "18 道单选覆盖六个维度，2 道多选补充题材兴趣与内容边界。"),
                ("生成画像", "同维度题目加权平均，得到 0–100 的六维坐标与人设标签。"),
                ("匹配作品", "六维相似度 + 题材命中 + 避雷扣分，输出分数与逐条理由。"),
            ]
        )
    )

    st.html(
        theme.section(
            "02 · 作品库",
            "先看一看库里的作品",
            "以下是示例条目，用于演示标签与六维特征的写法；正式收录会逐部核实版本与分级。",
        )
    )
    st.html(theme.shelf(games[:6]))

    st.html(
        theme.section(
            "03 · 匹配方式",
            "推荐分是算出来的，不是猜出来的",
            "三个部分相加，权重写在代码里，随时可调。",
        )
    )
    st.html(
        """
        <div class="split">
          <ul>
            <li><b>六维相似度</b>：每个维度算「100 − 你的分数与作品分数的差值」，再按权重平均。</li>
            <li><b>题材命中</b>：你勾选的题材中，作品覆盖到的高权重标签会额外加分。</li>
            <li><b>避雷扣分</b>：作品的内容警告命中你的避雷项时，每个扣 6 分，最多扣 18 分。</li>
            <li><b>推荐理由</b>：直接由上面三步的中间结果生成，不是事后补的文案。</li>
          </ul>
          <div class="formula">
            <div class="frow">
              <div class="flabel"><span>六维相似度</span><b>72%</b></div>
              <div class="bar"><i style="width:72%"></i></div>
            </div>
            <div class="frow">
              <div class="flabel"><span>题材命中</span><b>28%</b></div>
              <div class="bar"><i style="width:28%"></i></div>
            </div>
            <div class="frow">
              <div class="flabel"><span>避雷扣分</span><b>−6 / 项</b></div>
              <div class="bar"><i style="width:16%"></i></div>
            </div>
          </div>
        </div>
        """
    )

    st.html(theme.footer())


# =========================
# 一·五、作品库
# =========================


GENRES = ["校园", "悬疑", "奇幻", "科幻", "历史", "恋爱", "心理", "恐怖", "现实", "喜剧", "超现实"]


def render_library(games):
    st.html(
        theme.section(
            "作品库",
            "浏览全部作品",
            "按分级与题材筛选，题材标签可多选；也可以直接搜索作品名。",
        )
    )

    col_search, col_rating = st.columns([1.8, 1.2], vertical_alignment="bottom")

    with col_search:
        keyword = st.text_input(
            "搜索",
            placeholder="输入中文名或原名关键词…",
            label_visibility="collapsed",
            key="lib_search",
        )

    with col_rating:
        rating = st.segmented_control(
            "分级",
            ["全部", "全年龄", "18+"],
            default="全部",
            label_visibility="collapsed",
            key="lib_rating",
        )

    selected_genres = st.pills(
        "题材",
        GENRES,
        selection_mode="multi",
        label_visibility="collapsed",
        key="lib_genres",
    )

    keyword = (keyword or "").strip().lower()
    rating = rating or "全部"
    selected = set(selected_genres or [])

    has_profile = "results" in st.session_state

    sort_by_match = False
    if has_profile:
        sort_by_match = st.checkbox("按我的口味匹配度排序", key="lib_sort")
    else:
        st.html(
            '<div class="hint" style="margin:2px 0 12px">'
            "💡 完成问卷后，这里会显示每部作品与你的口味匹配度，并可按匹配度排序。</div>"
        )

    def match(game):
        if rating == "全年龄" and game["rating"] != "全年龄":
            return False
        if rating == "18+" and game["rating"] != "18+":
            return False

        if keyword:
            haystack = f"{game['title']} {game.get('title_original', '')}".lower()
            if keyword not in haystack:
                return False

        if selected:
            game_tags = {tag["name"] for tag in game["tags"]}
            if not (selected & game_tags):
                return False

        return True

    filtered = [game for game in games if match(game)]

    scores = None
    if has_profile:
        profile = {
            "dims": st.session_state["results"],
            "genres": st.session_state.get("genres", []),
            "avoids": st.session_state.get("avoids", []),
        }
        items = recommend(profile, filtered, top_n=len(filtered))
        scores = {item["game"]["id"]: item["score"] for item in items}
        if sort_by_match:
            filtered = sorted(filtered, key=lambda g: -scores.get(g["id"], 0))

    st.html(
        '<div class="hint" style="margin:6px 0 16px">'
        f"显示 <b>{len(filtered)}</b> / {len(games)} 部作品</div>"
    )

    if filtered:
        st.html(theme.shelf(filtered, tag_count=6, expandable=True, scores=scores))
    else:
        st.html(
            '<div class="empty"><h3>没有匹配的作品</h3>'
            "<p>换个关键词，或清除上方的题材筛选试试。</p></div>"
        )

    st.html(theme.footer())


# =========================
# 二、问卷
# =========================


def _question_header(question, dimensions):
    number = question["id"].replace("Q", "")
    dimension = dimensions.get(question.get("dimension", ""), "")
    chip = f'<span class="dim">{dimension}</span>' if dimension else ""
    return f'<div class="qhead"><span class="num">{number}</span>{chip}</div>'


def _render_single(question):
    """渲染一道单选题，返回选中的选项 id（未选返回 None）。"""

    key = f"r::{question['id']}"
    saved = st.session_state["answers"].get(question["id"])

    default_index = None
    if key not in st.session_state and saved:
        for index, option in enumerate(question["options"]):
            if option["id"] == saved:
                default_index = index
                break

    st.radio(
        question["question"],
        question["options"],
        index=default_index,
        format_func=lambda option: option["text"],
        key=key,
        label_visibility="collapsed",
    )

    selected = st.session_state.get(key)
    return selected["id"] if selected else None


def _render_multiple(question):
    """渲染一道多选题，返回选中的选项 id 列表。"""

    saved = st.session_state["answers"].get(question["id"], [])
    columns = st.columns(2)

    for index, option in enumerate(question["options"]):
        key = f"c::{question['id']}::{option['id']}"

        if key not in st.session_state and option["id"] in saved:
            st.session_state[key] = True

        with columns[index % 2]:
            st.checkbox(option["text"], key=key)

    return [
        option["id"]
        for option in question["options"]
        if st.session_state.get(f"c::{question['id']}::{option['id']}")
    ]


def _validate(step_questions, answers):
    """检查当前这一步有没有漏答或超选。"""

    problems = []

    for question in step_questions:
        question_id = question["id"]
        value = answers.get(question_id)

        if question["type"] == "single" and not value:
            problems.append(f"{question_id} 还没有选择")

        if question["type"] == "multiple":
            selected = value or []
            max_choices = question.get("max_choices", 99)

            if len(selected) > max_choices:
                problems.append(
                    f"{question_id} 最多选择 {max_choices} 项（当前 {len(selected)} 项）"
                )

            if question_id == "Q20" and "G" in selected and len(selected) > 1:
                problems.append(
                    "Q20 中「没有特别需要避开的内容」不能与其他选项同时选择"
                )

    return problems


def render_quiz(questions, dimensions, games):
    steps = build_steps(questions)
    total = len(steps)
    step = st.session_state.get("step", 0)
    step = max(0, min(step, total - 1))

    st.html(theme.steps_bar(step + 1, total, [item["title"] for item in steps]))

    message = st.empty()
    current_answers = {}

    for question in steps[step]["questions"]:
        with st.container(border=True):
            st.html(_question_header(question, dimensions))
            st.html(f'<p class="qtext">{question["question"]}</p>')

            if question["type"] == "single":
                current_answers[question["id"]] = _render_single(question)
            else:
                current_answers[question["id"]] = _render_multiple(question)
                max_choices = question.get("max_choices", 99)
                chosen = len(current_answers[question["id"]])
                st.html(
                    f'<div class="hint">最多选择 <b>{max_choices}</b> 项，'
                    f"当前已选 <b>{chosen}</b> 项</div>"
                )

    # 先把这一步的答案写回 session_state，再判断能不能前进
    st.session_state["answers"].update(current_answers)

    col_back, col_spacer, col_next = st.columns([1, 2, 1])

    with col_back:
        if step > 0 and st.button("上一步", width="stretch"):
            st.session_state["step"] = step - 1
            st.rerun()

    is_last = step == total - 1

    with col_next:
        label = "生成我的画像" if is_last else "下一步"
        if st.button(label, type="primary", width="stretch"):
            problems = _validate(steps[step]["questions"], st.session_state["answers"])

            if problems:
                message.error("请先处理：" + "；".join(problems))
            elif is_last:
                _finish(questions, dimensions)
            else:
                st.session_state["step"] = step + 1
                st.rerun()

    st.html(
        '<p class="hint" style="text-align:center;margin-top:18px">'
        "答案会自动保留，可以随时回到上一步修改。</p>"
    )


def _finish(questions, dimensions):
    """问卷完成：计算六维分，保存结果，跳到画像页。"""

    results = calculate_scores(questions, st.session_state["answers"])

    # 兜底：如果某个维度一道有效的分都没有（全选"无所谓"），补 50 分
    for key in dimensions:
        results.setdefault(key, 50)

    st.session_state["results"] = results
    st.session_state["genres"] = option_tags(questions, "Q19")
    st.session_state["avoids"] = option_tags(questions, "Q20")
    st.session_state["demo"] = False
    st.session_state["page"] = "result"
    st.rerun()


# =========================
# 三、画像与推荐
# =========================


def render_result(questions, dimensions, games):
    results = st.session_state.get("results")

    if not results:
        st.html(
            """
            <div class="empty">
              <h3>还没有你的画像</h3>
              <p>先完成 20 道题，或者直接看一份示例画像。</p>
            </div>
            """
        )
        col_a, col_b, col_c = st.columns([1, 1.2, 1])
        with col_b:
            if st.button("去做问卷", type="primary", width="stretch"):
                st.session_state["step"] = 0
                go("quiz")
                st.rerun()
        return

    if st.session_state.get("demo"):
        st.html(
            '<div class="note" style="margin-bottom:18px;border-color:#E7D9F4;'
            'background:rgba(247,239,255,.85)">'
            "🌸 这是一份<b>示例画像</b>，用于展示结果页的样子。"
            "完成问卷后会替换成你自己的数据。</div>"
        )

    persona = describe_persona(results)
    genres = st.session_state.get("genres", [])
    avoids = st.session_state.get("avoids", [])

    profile = {"dims": results, "genres": genres, "avoids": avoids}
    recommendations = recommend(profile, games, top_n=6)

    # ---------- 画像卡 ----------
    pills = "".join(
        f"<span>{DIM_SHORT[key]} {results.get(key, 50)}</span>" for key in DIM_KEYS
    )
    chart = theme.radar(
        results, {key: DIM_SHORT[key] for key in DIM_KEYS}, size=290
    )

    st.html(
        f"""
        <div class="profile">
          <div class="p-copy">
            <div class="kicker">你的口味画像</div>
            <h2>{persona['name']}</h2>
            <p class="p-tag">{persona['tagline']}</p>
            <div class="score-line">{pills}</div>
            <p class="p-desc">{persona['desc']}</p>
          </div>
          <div class="p-chart">{chart}</div>
        </div>
        """
    )

    # ---------- 维度条 + 题材 ----------
    col_left, col_right = st.columns([1.15, 1], gap="large")

    with col_left:
        st.html('<div class="kicker" style="margin:6px 0 14px">六维分布</div>')
        st.html(theme.meters(results, dimensions))

    with col_right:
        st.html(
            '<div class="kicker" style="margin:6px 0 14px">题材兴趣</div>'
            + theme.tag_list(genres)
        )
        st.html(
            '<div class="kicker" style="margin:20px 0 14px">希望提前提醒的内容</div>'
            + theme.tag_list(avoids, tone="warm")
        )
        st.html(
            '<div class="note" style="margin-top:20px">'
            "<b>分数怎么来的：</b>同一维度的题目取平均，"
            "所以某个维度低，只代表你现在更不偏好这类作品，"
            "不代表作品不好。</div>"
        )

    # ---------- 推荐 ----------
    st.html(
        theme.section(
            "为你挑选",
            "这些作品最接近你的口味",
            "匹配度综合了六维相似度、题材命中与避雷扣分。",
        )
    )

    show_more = st.session_state.get("show_more", False)
    visible = recommendations if show_more else recommendations[:3]

    for rank, item in enumerate(visible, start=1):
        st.html(theme.rec_card(rank, item, build_reasons(item, profile)))

    if len(recommendations) > 3:
        col_more = st.columns([1, 1.2, 1])[1]
        with col_more:
            if st.button(
                "收起推荐" if show_more else "显示更多推荐",
                width="stretch",
            ):
                st.session_state["show_more"] = not show_more
                st.rerun()

    # ---------- 操作 ----------
    st.html('<div style="height:8px"></div>')
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        if st.button("调整答案", width="stretch"):
            st.session_state["step"] = 0
            go("quiz")
            st.rerun()

    with col_b:
        if st.button("重新测试", width="stretch"):
            clear_answers(questions)
            st.session_state.pop("results", None)
            st.session_state["step"] = 0
            go("quiz")
            st.rerun()

    with col_c:
        if st.button("返回首页", width="stretch"):
            go("home")
            st.rerun()

    st.html(
        '<div class="note" style="margin-top:22px">'
        "<b>关于模型：</b>当前版本是规则化的内容匹配（六维相似度 + 标签权重），"
        "还没有训练深度学习模型。后续会在有了真实问卷与点击数据之后，"
        "再尝试用文本向量或排序模型替换这里的打分函数。</div>"
    )
    st.html(theme.footer())
