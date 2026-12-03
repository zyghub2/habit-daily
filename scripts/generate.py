"""每日习惯 App 的联网推荐生成脚本。

由 GitHub Actions 每天运行：调用 Claude API（带 web_search 工具）搜索最近的
人物访谈 / 热点，提炼 1–2 个可每日打卡的习惯，覆盖写入 daily.json。
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from zoneinfo import ZoneInfo

import anthropic

MODEL = os.environ.get("HABIT_MODEL", "claude-sonnet-5-5")
CATS = ["健康", "运动", "饮食", "睡眠作息", "心理", "社交", "学习", "理财", "效率", "生活", "兴趣创作", "数字健康"]
TODAY = dt.datetime.now(ZoneInfo("Asia/Tokyo")).date().isoformat()
FORCE = os.environ.get("FORCE") == "1"


def recent_names(n=7):
    """最近 n 期 daily.json 里出现过的习惯名（用于去重）。"""
    names = []
    try:
        revs = subprocess.run(["git", "log", f"-{n}", "--format=%H", "--", "daily.json"],
                              capture_output=True, text=True, check=True).stdout.split()
        for r in revs:
            raw = subprocess.run(["git", "show", f"{r}:daily.json"], capture_output=True, text=True).stdout
            try:
                names += [i["name"] for i in json.loads(raw).get("items", [])]
            except Exception:
                pass
    except Exception:
        pass
    return sorted(set(names))


def main():
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY 未设置，跳过。")
        return 0
    try:
        with open("daily.json", encoding="utf-8") as f:
            cur = json.load(f)
        if cur.get("date") == TODAY and not FORCE:
            print(f"{TODAY} 已生成，跳过。")
            return 0
    except Exception:
        pass

    avoid = recent_names()
    prompt = f"""今天是 {TODAY}（东京时间）。请为一个习惯打卡 App 生成今天的联网推荐。

1. 用 web_search 搜索过去 1–3 天内的内容（中、日、英文都可以）：
   - 知名人士（企业家、运动员、作家、学者等）在访谈或文章里提到的日常习惯
   - 当下的热点话题（健康、科技、社会话题等）
   人物和热点两类都要覆盖，只选来源可靠、有具体链接的内容。
2. 从中提炼 1–2 个具体、可每天打卡的习惯，习惯名不超过 10 个字。
3. 不要和最近几期重复：{"、".join(avoid) or "（无）"}
4. 全部用中文、用自己的话转述，不要照抄原文。
5. cat 只能从这些里选：{"、".join(CATS)}

最后只输出 JSON，放在 <json></json> 标签里，格式：
{{"date":"{TODAY}","items":[{{"name":"习惯名","cat":"分类","desc":"一句话说明怎么做","why":"人物：… 或 热点：…（一两句说明出处和为什么）","source":"媒体名","url":"https://...","tag":"人物访谈 或 热点话题"}}]}}"""

    client = anthropic.Anthropic()
    resp = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        tools=[{"type": "web_search_20260318", "name": "web_search", "max_uses": 8}],
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    m = re.search(r"<json>(.*?)</json>", text, re.S)
    if not m:
        print("模型输出里没有 <json>：\n", text)
        return 1
    data = json.loads(m.group(1))

    items = []
    for it in data.get("items", [])[:2]:
        if not all(it.get(k) for k in ("name", "cat", "desc", "why", "url")):
            continue
        if not str(it["url"]).startswith("http"):
            continue
        if it["cat"] not in CATS:
            it["cat"] = "生活"
        it["name"] = it["name"][:12]
        items.append(it)
    if not items:
        print("没有合格的条目：\n", json.dumps(data, ensure_ascii=False, indent=2))
        return 1

    out = {"date": TODAY, "items": items}
    with open("daily.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
