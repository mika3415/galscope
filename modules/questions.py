import json
from pathlib import Path


# 获取项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# 题库文件位置
QUESTION_FILE = BASE_DIR / "data" / "questions.json"


def load_questions():
    """读取题库文件"""

    with open(QUESTION_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data


def get_questions():
    """获取所有题目"""

    data = load_questions()
    return data["questions"]


def get_dimensions():
    """获取偏好维度"""

    data = load_questions()
    return data["dimensions"]