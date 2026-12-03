# habit-daily

「每日习惯」App 的联网推荐数据源。App 每天读取：

```
https://raw.githubusercontent.com/zyghub2/habit-daily/main/daily.json
```

## 怎么生成

`.github/workflows/daily.yml` 每天 06:47 JST 运行 `scripts/generate.py`：
调用 Claude API（`web_search` 工具）搜索最近 1–3 天的人物访谈 / 热点 → 提炼 1–2 个习惯 → 覆盖写 `daily.json` → commit & push。

- 需要仓库 Secret：`ANTHROPIC_API_KEY`（Settings → Secrets and variables → Actions）。未设置时脚本直接跳过、不报错。
- 模型默认 `claude-sonnet-5-5`，可用环境变量 `HABIT_MODEL` 覆盖。
- 当天已经生成过就跳过；手动运行（Actions → daily-recommendation → Run workflow）时勾选 `force` 可强制重新生成。
- 费用：web search 每 1000 次 $10（每天最多 8 次）+ token 费用。
- 去重：读取最近 7 期 `daily.json` 的习惯名，提示模型避开。

## daily.json 格式

```json
{
  "date": "YYYY-MM-DD",
  "items": [
    {
      "name": "习惯名（≤10字）",
      "cat": "健康|运动|饮食|睡眠作息|心理|社交|学习|理财|效率|生活|兴趣创作|数字健康",
      "desc": "一句话说明怎么做",
      "why": "人物：… / 热点：…",
      "source": "媒体名",
      "url": "https://...",
      "tag": "人物访谈 | 热点话题"
    }
  ]
}
```

改格式时要同步改 App 端 `src/index.html` 里的 `feedCard` / `renderFeed`，以及 `CAT2GROUP`（cat → App 分类的映射）。
