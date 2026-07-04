# 糖策 Agent · 展示海报

竖幅长海报（80 × 200 cm），用于比赛展台/答辩场景。设计语言见 [`design_philosophy.md`](design_philosophy.md)（"秩序之光"）。

---

## 文件说明

| 文件 | 类型 | 说明 |
|------|------|------|
| `tangce_agent_poster.html` | 源文件 | 手写 HTML/CSS，唯一真理来源 |
| `export_poster.js` | 脚本 | Playwright 无头 Chromium 把 HTML 渲染成 PDF + PNG |
| `design_philosophy.md` | 说明 | 视觉语言与排版原则 |
| `tangce_agent_poster.pdf` | 产出物 | 印刷用高分辨率 PDF（80×200 cm） |
| `tangce_agent_poster.png` | 产出物 | 屏显 / 汇报用 PNG（1600 × 4000 px, 2× 高分屏） |
| `examples/gov_report_preview.html` | 参考 | 政府版考核报告的渲染示例（由 `/api/reports/generate` 生成 markdown → HTML） |

> `.pdf` / `.png` 是产出物，不入库；每次改 HTML 后重跑 `export_poster.js` 生成即可。

---

## 生成流程

```bash
# 1. 一次性安装 playwright（在项目根或任意位置）
npm install playwright
npx playwright install chromium

# 2. 修改 tangce_agent_poster.html

# 3. 渲染 PDF + PNG
node poster/export_poster.js
```

产出物会写回 `poster/tangce_agent_poster.pdf` 和 `.png`。

---

## 设计参数

- 画布：800 × 2000 px（对应印刷尺寸 80 × 200 cm）
- 导出 deviceScaleFactor: 2 → 最终 PNG 为 1600 × 4000 px
- 主色调：政务深蓝 `#0b2b52` / 健康绿 `#17a673` / 风险橙红 `#f59e0b` `#d64545`
- 字体：Noto Sans SC（回退 Microsoft YaHei / SimHei）
