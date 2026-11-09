"""GalScope — Galgame 玩家偏好分析与推荐系统。

这个文件只做三件事：
1. 配置页面与全局样式
2. 顶部导航
3. 根据 session_state 里的 page 决定画哪个页面

具体页面在 modules/views.py，样式在 modules/theme.py，
问卷数据在 data/questions.json，计分在 modules/scoring.py，
匹配逻辑在 modules/recommender.py。
"""

import streamlit as st

from modules import theme, views
from modules.questions import get_dimensions, get_questions
from modules.recommender import load_games


# =========================
# 1. 页面基础配置
# =========================

st.set_page_config(
    page_title="GalScope · 你的 Galgame 口味雷达",
    page_icon="🌸",
    layout="centered",
    initial_sidebar_state="collapsed",
)

theme.inject()


# =========================
# 2. 状态初始化
# =========================

st.session_state.setdefault("page", "home")
st.session_state.setdefault("answers", {})
st.session_state.setdefault("step", 0)

page = st.session_state["page"]


# =========================
# 3. 加载数据
# =========================

questions = get_questions()
dimensions = get_dimensions()
games = load_games()


# =========================
# 4. 导航 + 页面分发
# =========================

views.render_nav(page)

if page == "quiz":
    views.render_quiz(questions, dimensions, games)
elif page == "result":
    views.render_result(questions, dimensions, games)
elif page == "library":
    views.render_library(games)
else:
    views.render_home(questions, dimensions, games)
