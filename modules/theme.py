"""GalScope 视觉层：配色、全局样式、可复用的 HTML 组件。

这个文件只负责"长什么样"，不参与任何业务计算。
views.py 负责"页面怎么排"，recommender.py 负责"分数怎么算"。
"""

import base64
import math
from pathlib import Path

import streamlit as st


# 封面图片目录 + 缓存（避免每次刷新重复读文件、重复 base64）
BASE_DIR = Path(__file__).resolve().parent.parent
COVER_DIR = BASE_DIR / "assets" / "covers"
_cover_cache = {}


def _cover_src(game_id):
    """返回封面图的 data URI。

    优先级：真实封面 .jpg（VNDB 拉取） > 占位图 .png（本地生成） > None（渐变回退）。
    """
    if game_id not in _cover_cache:
        uri = None
        for ext, mime in (("jpg", "image/jpeg"), ("png", "image/png")):
            path = COVER_DIR / f"{game_id}.{ext}"
            if path.exists():
                uri = (
                    f"data:{mime};base64,"
                    + base64.b64encode(path.read_bytes()).decode("ascii")
                )
                break
        _cover_cache[game_id] = uri
    return _cover_cache[game_id]


def _cover_media(game):
    """封面内容：有图用 <img>，无图回退到「渐变 + 字形」。"""
    cover = game["cover"]
    glyph = f'<span class="cover-glyph">{cover["glyph"]}</span>'
    src = _cover_src(game["id"])
    image = f'<img class="cover-fill" src="{src}" alt="{game["title"]}"/>' if src else ""
    return glyph + image


# =========================
# 1. 设计变量
# =========================

LAVENDER = "#8E6BC8"
PINK = "#D77FA8"
CREAM = "#FFEFDD"
INK = "#33273F"


CSS = """
<style>
:root{
  --bg:#FFFAF6;
  --ink:#33273F;
  --muted:#7C6C8C;
  --line:rgba(214,192,232,.55);
  --lav:#A98BE0;
  --lav-deep:#8E6BC8;
  --pink:#F3A7C6;
  --pink-deep:#D77FA8;
  --cream:#FFEFDD;
  --gold:#D9B37C;
  --card:rgba(255,255,255,.74);
  --shadow:0 18px 40px rgba(126,92,160,.10);
  --font:"Microsoft YaHei UI","Microsoft YaHei","PingFang SC","Segoe UI",sans-serif;
  --serif:"Songti SC","SimSun",Georgia,serif;
}

/* ---------- 页面基底 ---------- */

html, body, [class*="css"]{
  font-family: var(--font);
  -webkit-font-smoothing: antialiased;
}

.stApp{
  background:
    radial-gradient(1100px 560px at 6% -8%, #F4E8FF 0%, rgba(244,232,255,0) 62%),
    radial-gradient(900px 520px at 104% -2%, #FFE4EF 0%, rgba(255,228,239,0) 58%),
    radial-gradient(900px 640px at 50% 108%, #FFF2E1 0%, rgba(255,242,225,0) 62%),
    var(--bg);
  background-attachment: fixed;
  color: var(--ink);
}

[data-testid="stHeader"]{ background:transparent; height:0; }
[data-testid="stToolbar"]{ display:none; }
#MainMenu, footer{ visibility:hidden; }

.block-container{
  max-width: 1080px;
  padding-top: 1.2rem;
  padding-bottom: 4rem;
}

h1, h2, h3, h4{
  font-family: var(--font);
  color: var(--ink);
  letter-spacing: .01em;
  font-weight: 600;
}

p, li, label, .stMarkdown{ color:#5C4C6E; }

/* ---------- 按钮 ---------- */

.stButton > button{
  border-radius: 999px;
  font-family: var(--font);
  font-weight: 600;
  font-size: 14px;
  padding: .5rem 1.15rem;
  transition: all .18s ease;
  min-height: 2.4rem;
}

[data-testid="stBaseButton-primary"],
button[kind="primary"]{
  background: linear-gradient(118deg,#8B64CE 0%,#C96E9C 58%,#D2915F 100%);
  color:#fff !important;
  border:none;
  box-shadow: 0 10px 22px rgba(150,105,190,.3);
}

[data-testid="stBaseButton-primary"]:hover,
button[kind="primary"]:hover{
  filter: brightness(1.05);
  transform: translateY(-1px);
  box-shadow: 0 14px 28px rgba(150,105,190,.34);
  color:#fff !important;
}

[data-testid="stBaseButton-secondary"],
button[kind="secondary"]{
  background: rgba(255,255,255,.78);
  color:#6A5880 !important;
  border:1px solid rgba(210,188,232,.95);
}

[data-testid="stBaseButton-secondary"]:hover,
button[kind="secondary"]:hover{
  background:#fff;
  border-color:#C6A9E6;
  color:#5A4677 !important;
  transform: translateY(-1px);
}

/* ---------- 单选卡片 ---------- */

/* Streamlit 1.67 会把 radio/checkbox 容器收缩成内容宽度，这里强制撑满 */
div[data-testid="stElementContainer"]{ width: 100% !important; }
div[data-testid="stRadio"]{ width: 100% !important; }
div[data-testid="stCheckbox"]{ width: 100% !important; }

div[data-testid="stRadio"] div[role="radiogroup"]{
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 9px;
}

div[data-testid="stRadio"] div[role="radiogroup"] label{
  display:flex;
  align-items:flex-start;
  gap: 11px;
  padding: 12px 15px;
  border-radius: 14px;
  border: 1px solid #EFE4F6;
  background: rgba(255,255,255,.62);
  cursor:pointer;
  transition: all .16s ease;
  width: 100%;
}

div[data-testid="stRadio"] div[role="radiogroup"] label:hover{
  border-color:#DCC8F0;
  background:#FCF8FF;
  transform: translateY(-1px);
}

div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked){
  border-color:#C9AEEA;
  background: linear-gradient(100deg,#F7EFFF 0%,#FDEFF6 100%);
  box-shadow: 0 8px 20px rgba(140,100,190,.12);
}

div[data-testid="stRadio"] div[role="radiogroup"] label p{
  font-size: 14.5px;
  line-height: 1.6;
  color:#4A3B5C;
  margin: 0;
}

div[data-testid="stRadio"] div[role="radiogroup"] label:has(input:checked) p{
  color:#5B3E86;
  font-weight: 600;
}

/* ---------- 多选卡片 ---------- */

div[data-testid="stCheckbox"] label{
  display:flex;
  align-items:center;
  gap: 10px;
  padding: 9px 13px;
  border-radius: 12px;
  border: 1px solid #F0E5F7;
  background: rgba(255,255,255,.55);
  transition: all .16s ease;
}

div[data-testid="stCheckbox"] label:hover{
  border-color:#DCC8F0;
  background:#FCF8FF;
}

div[data-testid="stCheckbox"] label:has(input:checked){
  border-color:#C9AEEA;
  background: linear-gradient(100deg,#F7EFFF 0%,#FDEFF6 100%);
}

div[data-testid="stCheckbox"] label p{
  font-size: 14px;
  color:#4A3B5C;
  margin:0;
}

/* ---------- 带边框容器 = 卡片 ---------- */

[data-testid="stVerticalBlockBorderWrapper"]{
  border-radius: 22px !important;
  border: 1px solid #EFE2F6 !important;
  background: rgba(255,255,255,.7) !important;
  box-shadow: 0 10px 28px rgba(126,92,160,.06);
  padding: 18px 20px !important;
  margin-bottom: 14px;
}

/* 首页 CTA 稍微叠在 Hero 下缘 */
.st-key-home_cta{ margin-top: -26px; position: relative; z-index: 5; }
.st-key-home_cta .stButton > button{ min-height: 2.6rem; }

/* ---------- 原生提示 ---------- */

[data-testid="stAlert"]{
  border-radius: 16px;
  border: 1px solid #E7D9F4;
  background: rgba(247,239,255,.85);
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span{
  color:#6B4E93;
}
[data-testid="stAlert"] [data-testid="stAlertIcon"] svg{
  fill:#8E6BC8;
}

/* ---------- 作品库筛选控件 ---------- */

[data-testid="stTextInput"] input{
  border-radius: 12px !important;
  border: 1px solid #EADCF2 !important;
  background: rgba(255,255,255,.72) !important;
  color: #4A3B5C !important;
}
[data-testid="stTextInput"] input:focus{
  border-color: #C9AEEA !important;
  box-shadow: 0 0 0 3px rgba(169,139,224,.14);
}

/* 分级分段控件：只改容器，不动按钮颜色（激活态交给主题色） */
.st-key-lib_rating .stButtonGroup{
  background: rgba(255,255,255,.72) !important;
  border: 1px solid #EADCF2 !important;
  border-radius: 12px !important;
  padding: 3px;
}
.st-key-lib_rating .stButtonGroup button{
  border-radius: 9px !important;
}

/* 题材 pills：只加间距 */
.st-key-lib_genres .stButtonGroup{
  gap: 8px;
}

/* =========================================================
   自定义组件
   ========================================================= */

/* 顶部品牌 */
.brand{
  display:flex;
  align-items:baseline;
  gap: 10px;
  padding-top: 2px;
}
.brand b{
  font-size: 21px;
  letter-spacing:.16em;
  color:#4B3564;
  font-weight: 700;
}
.brand b i{ font-style:normal; background:linear-gradient(100deg,#8E6BC8,#D77FA8); -webkit-background-clip:text; background-clip:text; color:transparent; }
.brand small{
  font-size: 11.5px;
  color:#9C8CAD;
  letter-spacing:.06em;
  border-left:1px solid #E4D6EF;
  padding-left:10px;
}

/* ---------- Hero ---------- */

.hero{
  position:relative;
  overflow:hidden;
  border-radius: 30px;
  padding: 48px 46px 54px;
  background: linear-gradient(118deg,#F8EDFF 0%,#FFEFF6 46%,#FFF6E8 100%);
  border:1px solid rgba(255,255,255,.9);
  box-shadow: 0 26px 60px rgba(130,95,170,.14);
  margin-bottom: 4px;
}

.hero .orb{ position:absolute; border-radius:50%; filter: blur(34px); pointer-events:none; }
.hero .o1{ width:300px; height:300px; background:#E3CCFF; opacity:.62; top:-110px; left:-70px; }
.hero .o2{ width:260px; height:260px; background:#FFCFE2; opacity:.55; right:-30px; top:-70px; }
.hero .o3{ width:360px; height:360px; background:#FFE4BE; opacity:.45; bottom:-200px; left:32%; }

.hero .petal{
  position:absolute; width:11px; height:11px;
  background: linear-gradient(135deg,#FFD2E4,#F6A6C7);
  border-radius: 62% 8% 62% 8%;
  opacity:.7;
  animation: drift 15s linear infinite;
}
@keyframes drift{
  0%{ transform: translate3d(0,-60px,0) rotate(0deg); }
  100%{ transform: translate3d(46px,520px,0) rotate(230deg); }
}

.hero-inner{ position:relative; z-index:2; display:flex; align-items:center; gap: 30px; }
.hero-copy{ max-width: 560px; }

.eyebrow{
  display:inline-flex; align-items:center; gap:8px;
  font-size: 11px; letter-spacing:.26em; color:#9A7FB8;
  text-transform: uppercase;
  margin-bottom: 18px;
}
.eyebrow::before{ content:""; width:26px; height:1px; background:#C7AEE2; }

.hero h1{
  font-size: clamp(30px, 4.1vw, 45px);
  line-height: 1.3;
  font-weight: 600;
  letter-spacing: .015em;
  color:#3B2B52;
  margin: 0 0 18px;
}
.hero h1 em{
  font-style: normal;
  background: linear-gradient(96deg,#8E6BC8 0%,#C8749F 52%,#C99358 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.hero .lede{
  font-size: 14.5px;
  line-height: 1.95;
  color:#6B5A80;
  max-width: 430px;
  margin-bottom: 22px;
}

.hero-pills{ display:flex; flex-wrap:wrap; gap:8px; }
.hero-pills span{
  font-size: 12px;
  color:#7A6694;
  background: rgba(255,255,255,.66);
  border:1px solid rgba(255,255,255,.95);
  border-radius: 999px;
  padding: 5px 12px;
}

/* Hero 右侧封面堆叠 */
.hero-art{
  position:absolute;
  right: 34px; top: 50%;
  transform: translateY(-50%);
  width: 330px; height: 300px;
  z-index:1;
}
.hcover{
  position:absolute;
  width: 148px; height: 208px;
  border-radius: 14px;
  background: linear-gradient(158deg, var(--c1), var(--c2));
  border:1px solid rgba(255,255,255,.26);
  box-shadow: 0 22px 44px rgba(48,32,72,.3);
  overflow:hidden;
}
.cover-glyph{
  position:absolute; inset:0;
  display:grid; place-items:center;
  font-family: var(--serif);
  font-size: 58px;
  color: var(--ac);
  opacity:.9;
  text-shadow: 0 3px 20px rgba(0,0,0,.25);
}

img.cover-fill{
  position:absolute; inset:0;
  width:100%; height:100%;
  object-fit:cover; display:block;
}
.hcover::after{
  content:""; position:absolute; inset:7px;
  border:1px solid rgba(255,255,255,.22);
  border-radius: 9px;
}
.hc1{ left: 0;    top: 52px; transform: rotate(-9deg); }
.hc2{ left: 66px; top: 26px; transform: rotate(5deg); }
.hc3{ left: 132px;top: 66px; transform: rotate(-2deg); }

/* ---------- 小标签 ---------- */

.kicker{
  font-size: 11px;
  letter-spacing: .24em;
  color:#A78BC0;
  text-transform: uppercase;
}

/* ---------- 区块标题 ---------- */

.sec{ margin: 54px 0 22px; }
.sec .kick{
  font-size: 11px; letter-spacing:.24em; color:#A78BC0;
  text-transform: uppercase; margin-bottom: 10px;
}
.sec h2{
  font-size: 25px;
  color:#3B2B52;
  margin: 0 0 8px;
  font-weight: 600;
}
.sec p{
  font-size: 13.5px;
  color:#83718F;
  margin:0;
  line-height:1.8;
}

/* ---------- 数字条 ---------- */

.stats{
  display:grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-top: 18px;
}
.stats > div{
  background: rgba(255,255,255,.66);
  border:1px solid #F1E7F7;
  border-radius: 18px;
  padding: 16px 18px;
  text-align:left;
}
.stats b{
  display:block;
  font-size: 24px;
  letter-spacing:.02em;
  background: linear-gradient(100deg,#8E6BC8,#C8749F);
  -webkit-background-clip:text; background-clip:text; color:transparent;
  margin-bottom: 4px;
}
.stats span{ font-size:12px; color:#8B7A99; letter-spacing:.04em; }

/* ---------- 流程卡 ---------- */

.flow{
  display:grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
}
.flow .f{
  position:relative;
  background: rgba(255,255,255,.7);
  border:1px solid #F1E7F7;
  border-radius: 20px;
  padding: 22px 22px 20px;
  box-shadow: 0 8px 24px rgba(126,92,160,.05);
}
.flow .f .n{
  font-family: var(--serif);
  font-size: 34px;
  line-height:1;
  color:#E4D3F4;
  margin-bottom: 12px;
  display:block;
}
.flow .f h3{ font-size:15.5px; margin:0 0 8px; color:#43305C; }
.flow .f p{ font-size:12.8px; line-height:1.85; color:#85738F; margin:0; }

/* ---------- 作品货架 ---------- */

.shelf-grid{
  display:grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}
.shelf{
  background: rgba(255,255,255,.66);
  border:1px solid #F1E7F7;
  border-radius: 20px;
  padding: 12px;
  transition: all .2s ease;
}
.shelf:hover{ transform: translateY(-3px); box-shadow: 0 16px 32px rgba(126,92,160,.12); }
.shelf-cover{
  position:relative;
  aspect-ratio: 3 / 4;
  border-radius: 13px;
  background: linear-gradient(158deg, var(--c1), var(--c2));
  overflow:hidden;
  margin-bottom: 12px;
}
.shelf-cover::after{
  content:""; position:absolute; inset:8px;
  border:1px solid rgba(255,255,255,.22);
  border-radius: 8px;
}
.shelf-cover .rating-badge{
  position:absolute; left:10px; top:10px;
  font-size: 10px; letter-spacing:.08em;
  color:#fff;
  border-radius: 999px;
  padding: 2px 8px;
  backdrop-filter: blur(4px);
}
.shelf-cover .rating-badge.rall{
  background: rgba(255,255,255,.18);
  border:1px solid rgba(255,255,255,.4);
}
.shelf-cover .rating-badge.r18{
  background: rgba(186,62,94,.62);
  border:1px solid rgba(255,255,255,.45);
}
.shelf-cover .match-badge{
  position:absolute; right:10px; top:10px;
  font-size: 10px; letter-spacing:.03em;
  color:#fff;
  background: linear-gradient(110deg,#8B64CE,#C96E9C);
  border-radius: 999px;
  padding: 2px 9px;
  backdrop-filter: blur(4px);
  box-shadow: 0 2px 8px rgba(0,0,0,.18);
}
.shelf h4{ font-size:14.5px; margin:0 0 3px; color:#3E2D55; }
.shelf .meta{ font-size:11.5px; color:#9B8BA8; margin:0 0 10px; }
.mini-tags{ display:flex; flex-wrap:wrap; gap:5px; }
.mini-tags span{
  font-size:10.5px;
  color:#7C639B;
  background:#F5EDFC;
  border-radius: 999px;
  padding: 2px 8px;
}

/* ---------- 作品卡详情（可展开） ---------- */

details.shelf{ cursor: pointer; }
details.shelf summary{
  list-style: none;
  display: block;
}
details.shelf summary::-webkit-details-marker{ display: none; }
details.shelf summary::marker{ display: none; }

.shelf-detail{
  padding-top: 11px;
  margin-top: 11px;
  border-top: 1px dashed #E8D9F2;
}
.shelf-detail .sdesc{ font-size: 12.3px; line-height: 1.85; color:#6F5D80; margin: 0 0 8px; }
.shelf-detail .dlabel{
  font-size: 10.5px; letter-spacing: .14em; color:#A78BC0;
  text-transform: uppercase; margin: 10px 0 6px;
}
.shelf-detail .dmeta{ font-size: 11.5px; color:#8B7A99; line-height: 1.9; margin-top: 6px; }
.shelf-detail .dmeta b{ color:#7C5FA8; }
.shelf-detail .tags span.core{
  background: linear-gradient(90deg,#F7EFFF,#FDEFF6);
  border-color:#D9C4EE;
  font-weight: 600;
}
.dims{ display:grid; gap: 5px; }
.dims .drow{ display:flex; align-items:center; gap: 8px; }
.dims .drow span{ width: 22px; font-size: 11px; color:#8B7A99; flex: 0 0 auto; }
.dims .dbar{ flex: 1; height: 6px; border-radius: 999px; background:#F4EDFA; overflow:hidden; }
.dims .dbar i{ display:block; height:100%; border-radius:999px; background: linear-gradient(90deg,#B69AE6,#E8A9C4); }
.dims .drow b{ width: 20px; text-align: right; font-size: 11px; color:#7C5FA8; flex: 0 0 auto; }

/* ---------- 标签 ---------- */

.tags{ display:flex; flex-wrap:wrap; gap:6px; }
.tags span{
  font-size: 12px;
  color:#785C9C;
  background:#F3EBFB;
  border:1px solid #EEE1F8;
  border-radius: 999px;
  padding: 4px 11px;
}
.tags span.warm{ color:#A76A4E; background:#FFF1E6; border-color:#F8E2CF; }
.tags span.rose{ color:#A8557C; background:#FDEDF3; border-color:#F8DCE7; }

/* ---------- 匹配原理 ---------- */

.split{ display:grid; grid-template-columns: 1.05fr .95fr; gap: 26px; align-items:center; }
.split ul{ margin:0; padding-left: 0; list-style:none; }
.split li{
  position:relative;
  padding-left: 20px;
  font-size: 13.2px;
  line-height: 1.95;
  color:#6F5D80;
}
.split li::before{
  content:""; position:absolute; left:2px; top:.85em;
  width:6px; height:6px; border-radius:50%;
  background: linear-gradient(120deg,#A98BE0,#F3A7C6);
}
.formula{
  background: rgba(255,255,255,.72);
  border:1px solid #F1E7F7;
  border-radius: 20px;
  padding: 22px 24px;
  box-shadow: 0 10px 28px rgba(126,92,160,.06);
}
.formula .frow{ margin-bottom: 14px; }
.formula .frow:last-child{ margin-bottom:0; }
.formula .flabel{
  display:flex; justify-content:space-between;
  font-size: 12px; color:#7F6E8E; margin-bottom:6px;
}
.formula .flabel b{ color:#6B4E93; font-weight:600; }
.formula .bar{ height:7px; border-radius:999px; background:#F3ECFA; overflow:hidden; }
.formula .bar i{
  display:block; height:100%;
  border-radius:999px;
  background: linear-gradient(90deg,#B69AE6,#E8A9C4);
}

/* ---------- 画像页 ---------- */

.profile{
  display:flex; gap: 26px; align-items:center;
  border-radius: 28px;
  padding: 34px 38px;
  background: linear-gradient(118deg,#F9F1FF 0%,#FFF0F7 55%,#FFF7EC 100%);
  border:1px solid rgba(255,255,255,.9);
  box-shadow: 0 22px 50px rgba(130,95,170,.12);
}
.profile .p-copy{ flex:1; }
.profile h2{
  font-size: 30px;
  margin: 6px 0 10px;
  background: linear-gradient(96deg,#7B57B4,#C8749F);
  -webkit-background-clip:text; background-clip:text; color:transparent;
}
.profile .p-tag{ font-size:13.5px; color:#6B5A80; line-height:1.9; margin:0 0 14px; max-width:430px; }
.profile .p-desc{ font-size:12.8px; color:#8B7A99; line-height:1.9; margin:14px 0 0; max-width:430px; }
.profile .p-chart{ width: 300px; flex: 0 0 auto; }

.score-line{ display:flex; gap:10px; flex-wrap:wrap; }
.score-line span{
  font-size:11.5px; color:#7A6694;
  background: rgba(255,255,255,.72);
  border:1px solid rgba(255,255,255,.95);
  border-radius: 999px; padding: 4px 11px;
}

/* ---------- 维度条 ---------- */

.meters{ display:grid; gap: 15px; }
.meter .mrow{
  display:flex; justify-content:space-between;
  font-size: 12.5px; color:#6F5D80; margin-bottom: 6px;
}
.meter .mrow b{
  font-size: 13px; color:#6B4E93; font-weight: 700;
}
.meter .bar{ height: 8px; border-radius: 999px; background: #F4EDFA; overflow:hidden; }
.meter .bar i{
  display:block; height:100%;
  border-radius: 999px;
  background: linear-gradient(90deg,#B69AE6 0%,#E8A9C4 100%);
  animation: grow .8s ease-out;
}
@keyframes grow{ from{ width: 0; } }

/* ---------- 推荐卡 ---------- */

.rec{
  position:relative;
  display:flex;
  gap: 18px;
  background: rgba(255,255,255,.76);
  border:1px solid #F0E4F7;
  border-radius: 22px;
  padding: 20px 22px;
  margin-bottom: 14px;
  box-shadow: 0 12px 30px rgba(126,92,160,.07);
  transition: all .2s ease;
}
.rec:hover{ transform: translateY(-2px); box-shadow: 0 18px 40px rgba(126,92,160,.12); }
.rec .rank{
  position:absolute; left:-1px; top:-1px;
  width: 34px; height: 34px;
  border-radius: 22px 0 18px 0;
  background: linear-gradient(120deg,#B69AE6,#E8A9C4);
  color:#fff; font-size: 12px; font-weight:700;
  display:grid; place-items:center;
  letter-spacing:.05em;
}
.rec-cover{
  position:relative;
  width: 100px; height: 150px;
  flex: 0 0 auto;
  border-radius: 12px;
  background: linear-gradient(158deg, var(--c1), var(--c2));
  overflow:hidden;
  box-shadow: 0 12px 26px rgba(48,32,72,.24);
}
.rec-cover::after{
  content:""; position:absolute; inset:6px;
  border:1px solid rgba(255,255,255,.22);
  border-radius: 8px;
}
.rec-body{ flex:1; min-width:0; }
.rec-head{ display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; margin-bottom:4px; }
.rec-head h3{ font-size: 17px; margin:0; color:#3B2B52; }
.rec-head .meta{ font-size: 11.5px; color:#9B8BA8; }
.rec-sum{ font-size: 12.8px; line-height:1.85; color:#7B6A8B; margin: 8px 0 10px; }
.reasons{ margin: 10px 0 0; padding-left: 0; list-style:none; }
.reasons li{
  position:relative; padding-left: 16px;
  font-size: 12.3px; line-height: 1.9; color:#6F5D80;
}
.reasons li::before{
  content:""; position:absolute; left:1px; top:.8em;
  width:5px; height:5px; border-radius:50%;
  background:#C9AEEA;
}
.caution{
  margin-top: 10px;
  font-size: 11.8px;
  color:#A76A4E;
  background:#FFF3E8;
  border:1px solid #F8E3CF;
  border-radius: 10px;
  padding: 6px 10px;
  display:inline-block;
}
.rec-score{
  flex: 0 0 auto;
  width: 78px;
  text-align:center;
  display:flex; flex-direction: column; align-items:center; justify-content:center;
}
.rec-score .ring{ position:relative; width: 62px; height: 62px; }
.rec-score .ring svg{ transform: rotate(-90deg); }
.rec-score .ring b{
  position:absolute; inset:0;
  display:grid; place-items:center;
  font-size: 19px; color:#6B4E93;
}
.rec-score small{ font-size:10.5px; color:#9B8BA8; letter-spacing:.1em; margin-top:4px; }

/* ---------- 步骤条 ---------- */

.steps{ margin: 6px 0 18px; }
.steps .row{ display:flex; gap:8px; flex-wrap:wrap; margin-bottom: 12px; }
.steps .chip{
  font-size: 11.5px;
  color:#9B8BA8;
  background: rgba(255,255,255,.6);
  border:1px solid #EFE3F6;
  border-radius: 999px;
  padding: 5px 12px;
}
.steps .chip.done{ color:#7C639B; background:#F5EDFC; border-color:#E9DAF7; }
.steps .chip.active{
  color:#fff;
  background: linear-gradient(110deg,#A98BE0,#E39EBE);
  border-color:transparent;
  box-shadow: 0 6px 16px rgba(160,120,200,.26);
}
.steps .pbar{ height:6px; border-radius:999px; background:#F3ECFA; overflow:hidden; }
.steps .pbar i{
  display:block; height:100%; border-radius:999px;
  background: linear-gradient(90deg,#B69AE6,#E8A9C4);
  transition: width .3s ease;
}
.steps .prow{
  display:flex; justify-content:space-between; align-items:baseline;
  font-size: 12px; color:#8B7A99; margin: 10px 2px 6px;
}
.steps .prow b{ color:#7C5FA8; font-weight:700; }

/* ---------- 题目 ---------- */

.qhead{ display:flex; align-items:center; gap:10px; margin-bottom: 12px; }
.qhead .num{
  width: 30px; height: 30px; flex:0 0 auto;
  border-radius: 10px;
  display:grid; place-items:center;
  font-size: 12px; font-weight: 700;
  color:#7C5FA8;
  background: linear-gradient(135deg,#F2E8FD,#FDEDF4);
  border:1px solid #EEE0F8;
}
.qhead .dim{
  font-size: 10.5px; letter-spacing:.12em;
  color:#A78BC0;
  border:1px solid #EEE0F8;
  border-radius: 999px;
  padding: 2px 9px;
}
.qtext{ font-size: 15px; color:#3E2D55; font-weight: 600; line-height:1.7; margin: 0 0 12px; }

.hint{ font-size: 11.5px; color:#A08CB4; margin-top: 8px; }
.hint b{ color:#8E6BC8; }

/* ---------- 空状态 / 页脚 ---------- */

.empty{
  text-align:center;
  padding: 70px 20px;
  background: rgba(255,255,255,.6);
  border:1px dashed #E6D8F2;
  border-radius: 24px;
}
.empty h3{ font-size: 18px; margin: 0 0 8px; color:#4B3564; }
.empty p{ font-size: 13px; color:#8B7A99; margin: 0 0 18px; }

.footer{
  margin-top: 64px;
  padding-top: 22px;
  border-top:1px solid #EFE3F6;
  display:flex; justify-content:space-between; gap:16px; flex-wrap:wrap;
  font-size: 11.5px;
  color:#A594B2;
  line-height:1.9;
}
.footer b{ color:#8E6BC8; letter-spacing:.14em; font-weight:700; }

.note{
  font-size: 11.5px;
  color:#9B8BA8;
  line-height: 1.9;
  background: rgba(255,255,255,.55);
  border:1px solid #F1E7F7;
  border-radius: 14px;
  padding: 12px 16px;
}
.note b{ color:#7C639B; }

/* ---------- 响应式 ---------- */

@media (max-width: 900px){
  .hero{ padding: 34px 26px 38px; }
  .hero-art{ display:none; }
  .profile{ flex-direction: column; padding: 26px; }
  .profile .p-chart{ width: 100%; }
  .split{ grid-template-columns: 1fr; }
  .flow, .shelf-grid, .stats{ grid-template-columns: 1fr 1fr; }
}

@media (max-width: 640px){
  .rec{ flex-wrap: wrap; }
  .rec-score{ width:100%; flex-direction:row; gap:8px; justify-content:flex-start; }
  .flow, .shelf-grid{ grid-template-columns: 1fr; }
}
</style>
"""


def inject():
    """把全局样式注入页面，每个页面只调用一次。"""
    st.markdown(CSS, unsafe_allow_html=True)


# =========================
# 2. 组件
# =========================


def hero(featured_games):
    """首页横幅：文字 + 右侧封面堆叠。"""

    stack = ""
    for index, game in enumerate(featured_games[:3]):
        cover = game["cover"]
        stack += (
            f'<div class="hcover hc{index + 1}" '
            f'style="--c1:{cover["from"]};--c2:{cover["to"]};--ac:{cover["accent"]}">'
            f'{_cover_media(game)}</div>'
        )

    petals = "".join(
        f'<span class="petal" style="left:{left}%;animation-delay:-{delay}s;'
        f'animation-duration:{duration}s"></span>'
        for left, delay, duration in [
            (12, 0, 15),
            (28, 4, 18),
            (46, 8, 14),
            (63, 2, 17),
            (78, 6, 16),
            (90, 10, 19),
        ]
    )

    return f"""
    <section class="hero">
      <div class="orb o1"></div>
      <div class="orb o2"></div>
      <div class="orb o3"></div>
      {petals}
      <div class="hero-inner">
        <div class="hero-copy">
          <div class="eyebrow">GalScope · 你的 Galgame 口味雷达</div>
          <h1>在几万部作品里<br><em>找到与你共鸣的那一部</em></h1>
          <p class="lede">
            20 道题，把你的口味拆成六个维度：叙事、角色、情感、氛围、节奏、体验。
            再和作品的多标签特征逐一比对，给出匹配度与推荐理由——而不是一句「猜你喜欢」。
          </p>
          <div class="hero-pills">
            <span>六维口味画像</span>
            <span>多标签匹配</span>
            <span>可解释的推荐理由</span>
          </div>
        </div>
        <div class="hero-art">{stack}</div>
      </div>
    </section>
    """


def section(kicker, title, lead=""):
    """带小标题编号的区块标题。"""

    lead_html = f"<p>{lead}</p>" if lead else ""
    return f"""
    <div class="sec">
      <div class="kick">{kicker}</div>
      <h2>{title}</h2>
      {lead_html}
    </div>
    """


def stats(items):
    """一行数字统计。items = [(数值, 说明), ...]"""

    cells = "".join(
        f"<div><b>{value}</b><span>{label}</span></div>" for value, label in items
    )
    return f'<div class="stats">{cells}</div>'


def flow_cards(items):
    """三步流程卡。items = [(标题, 说明), ...]"""

    cards = "".join(
        f'<div class="f"><span class="n">{index + 1:02d}</span>'
        f"<h3>{title}</h3><p>{desc}</p></div>"
        for index, (title, desc) in enumerate(items)
    )
    return f'<div class="flow">{cards}</div>'


_DIM_LABEL = {
    "plot": "叙事", "character": "角色", "emotion": "情感",
    "atmosphere": "氛围", "pace": "节奏", "experience": "体验",
}


def _detail_body(game):
    """作品卡展开后的完整信息。"""

    tags = "".join(
        f'<span class="{"core" if tag.get("core") else ""}">{tag["name"]}</span>'
        for tag in game["tags"]
    )
    dims = "".join(
        f'<div class="drow"><span>{_DIM_LABEL.get(k, k)}</span>'
        f'<div class="dbar"><i style="width:{max(0, min(100, v))}%"></i></div>'
        f'<b>{v}</b></div>'
        for k, v in game["dims"].items()
    )
    warnings = "、".join(game.get("warnings") or []) or "无"

    return f"""
    <div class="shelf-detail">
      <p class="sdesc">{game['summary']}</p>
      <div class="dlabel">全部标签</div>
      <div class="tags">{tags}</div>
      <div class="dlabel">六维特征</div>
      <div class="dims">{dims}</div>
      <div class="dmeta">分级：<b>{game['rating']}</b>　·　内容警告：{warnings}</div>
      <div class="dmeta">原名：{game['title_original']}　·　{game['developer']}　·　{game['year']}</div>
    </div>
    """


def shelf(games, tag_count=3, expandable=False, scores=None):
    """作品货架：封面 + 标题 + 题材；expandable=True 时点击卡片展开详情；scores 传入匹配度。"""

    cards = ""
    for game in games:
        cover = game["cover"]
        tags = "".join(
            f"<span>{tag['name']}</span>" for tag in game["tags"][:tag_count]
        )
        match_badge = ""
        if scores and game["id"] in scores:
            match_badge = f'<span class="match-badge">匹配 {scores[game["id"]]}%</span>'
        inner = f"""
          <div class="shelf-cover" style="--c1:{cover['from']};--c2:{cover['to']};--ac:{cover['accent']}">
            {_cover_media(game)}
            <span class="rating-badge {'r18' if game['rating'] == '18+' else 'rall'}">{game['rating']}</span>
            {match_badge}
          </div>
          <h4>{game['title']}</h4>
          <p class="meta">{game['year']} · {game['form']}</p>
          <div class="mini-tags">{tags}</div>
        """

        if expandable:
            cards += f'<details class="shelf"><summary>{inner}</summary>{_detail_body(game)}</details>'
        else:
            cards += f'<div class="shelf">{inner}</div>'

    return f'<div class="shelf-grid">{cards}</div>'


def tag_list(names, tone=""):
    """标签串。tone 可取 warm / rose。"""

    if not names:
        return '<div class="tags"><span>未选择</span></div>'

    return (
        '<div class="tags">'
        + "".join(f'<span class="{tone}">{name}</span>' for name in names)
        + "</div>"
    )


def _svg_image(svg, width, height, alt=""):
    """把 SVG 转成 base64 图片。

    Streamlit 的 HTML 清理器会删掉 <svg> 标签，但允许 <img> 使用 data URI，
    所以图表统一走这条路，既保留矢量清晰度，也不会被过滤。
    """

    encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return (
        f'<img src="data:image/svg+xml;base64,{encoded}" '
        f'width="{width}" height="{height}" alt="{alt}" '
        f'style="display:block;margin:0 auto;max-width:100%"/>'
    )


def radar(scores, labels, size=300):
    """六维雷达图，不依赖 matplotlib / plotly。"""

    keys = list(labels.keys())
    count = len(keys)
    cx, cy, radius = 180, 168, 106

    def point(index, value_ratio):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        return (
            cx + radius * value_ratio * math.cos(angle),
            cy + radius * value_ratio * math.sin(angle),
        )

    # 背景网格（4 圈）
    rings = ""
    for level in (0.25, 0.5, 0.75, 1.0):
        points = " ".join(
            f"{point(i, level)[0]:.1f},{point(i, level)[1]:.1f}" for i in range(count)
        )
        rings += (
            f'<polygon points="{points}" fill="none" stroke="#EADCF5" '
            f'stroke-width="1"/>'
        )

    # 轴线
    axes = "".join(
        f'<line x1="{cx}" y1="{cy}" x2="{point(i, 1)[0]:.1f}" '
        f'y2="{point(i, 1)[1]:.1f}" stroke="#EFE3F8"/>'
        for i in range(count)
    )

    # 数值多边形
    values = [max(0, min(100, scores.get(key, 0))) for key in keys]
    value_points = " ".join(
        f"{point(i, value / 100)[0]:.1f},{point(i, value / 100)[1]:.1f}"
        for i, value in enumerate(values)
    )
    dots = "".join(
        f'<circle cx="{point(i, value / 100)[0]:.1f}" '
        f'cy="{point(i, value / 100)[1]:.1f}" r="3.4" fill="#8E6BC8" '
        f'stroke="#fff" stroke-width="1.6"/>'
        for i, value in enumerate(values)
    )

    # 文字标签
    texts = ""
    for index, key in enumerate(keys):
        angle = -math.pi / 2 + 2 * math.pi * index / count
        x, y = point(index, 1.22)
        horizontal = math.cos(angle)
        anchor = "middle"
        if horizontal > 0.35:
            anchor = "start"
        elif horizontal < -0.35:
            anchor = "end"

        texts += (
            f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="11.5" '
            f'fill="#8B7A99" font-family="Microsoft YaHei, sans-serif">'
            f"{labels[key]}</text>"
            f'<text x="{x:.1f}" y="{y + 15:.1f}" text-anchor="{anchor}" font-size="10.5" '
            f'font-weight="700" fill="#7C5FA8" '
            f'font-family="Microsoft YaHei, sans-serif">{values[index]}</text>'
        )

    svg = f"""
    <svg viewBox="0 0 360 350" width="{size}" height="{size * 350 / 360}"
         xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="radarFill" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#B69AE6" stop-opacity="0.42"/>
          <stop offset="100%" stop-color="#F3A7C6" stop-opacity="0.34"/>
        </linearGradient>
      </defs>
      {rings}
      {axes}
      <polygon points="{value_points}" fill="url(#radarFill)"
               stroke="#9A79DA" stroke-width="1.6" stroke-linejoin="round"/>
      {dots}
      {texts}
    </svg>
    """

    return _svg_image(svg, size, round(size * 350 / 360), alt="六维偏好雷达图")


def meters(scores, labels):
    """横向维度条。"""

    rows = ""
    for key, label in labels.items():
        value = max(0, min(100, scores.get(key, 0)))
        rows += f"""
        <div class="meter">
          <div class="mrow"><span>{label}</span><b>{value}</b></div>
          <div class="bar"><i style="width:{value}%"></i></div>
        </div>
        """

    return f'<div class="meters">{rows}</div>'


def steps_bar(current, total, titles):
    """问卷步骤条。current 从 1 开始。"""

    chips = ""
    for index, title in enumerate(titles, start=1):
        state = "active" if index == current else ("done" if index < current else "")
        chips += f'<span class="chip {state}">{index} · {title}</span>'

    percent = round((current - 1) / total * 100)
    return f"""
    <div class="steps">
      <div class="row">{chips}</div>
      <div class="prow"><span>第 {current} / {total} 步</span><b>已完成 {percent}%</b></div>
      <div class="pbar"><i style="width:{percent}%"></i></div>
    </div>
    """


def score_ring(score):
    """推荐卡右侧的环形分数。"""

    svg = f"""
    <svg width="62" height="62" viewBox="0 0 62 62" xmlns="http://www.w3.org/2000/svg">
      <circle cx="31" cy="31" r="26" fill="none" stroke="#F1E7F9" stroke-width="6"/>
      <circle cx="31" cy="31" r="26" fill="none" stroke="#A98BE0" stroke-width="6"
              stroke-linecap="round" pathLength="100"
              stroke-dasharray="{score} 100" transform="rotate(-90 31 31)"/>
    </svg>
    """

    return f"""
    <div class="rec-score">
      <div class="ring">
        {_svg_image(svg, 62, 62, alt="匹配度")}
        <b>{score}</b>
      </div>
      <small>匹配度</small>
    </div>
    """


def rec_card(rank, item, reasons):
    """一张推荐卡。item 来自 recommender.recommend()。"""

    game = item["game"]
    cover = game["cover"]
    tags = "".join(f"<span>{tag['name']}</span>" for tag in game["tags"][:4])
    reasons_html = "".join(f"<li>{reason}</li>" for reason in reasons)
    caution = ""
    if item["hits"]:
        caution = (
            f'<div class="caution">包含你希望避开的：{"、".join(item["hits"])}'
            f"（已相应扣分）</div>"
        )

    return f"""
    <article class="rec">
      <div class="rank">{rank:02d}</div>
      <div class="rec-cover" style="--c1:{cover['from']};--c2:{cover['to']};--ac:{cover['accent']}">
        {_cover_media(game)}
      </div>
      <div class="rec-body">
        <div class="rec-head">
          <h3>{game['title']}</h3>
          <span class="meta">{game['year']} · {game['form']} · {game['rating']}</span>
        </div>
        <p class="rec-sum">{game['summary']}</p>
        <div class="tags">{tags}</div>
        <ul class="reasons">{reasons_html}</ul>
        {caution}
      </div>
      {score_ring(item['score'])}
    </article>
    """


def footer():
    return """
    <div class="footer">
      <div><b>GALSCOPE</b><br>Galgame 玩家偏好分析与推荐系统 · 课程项目</div>
      <div>作品数据为示例，正式收录前会逐部核实版本与年龄分级<br>
      当前推荐为规则化内容匹配，不含成人向作品</div>
    </div>
    """
