import httpx

r = httpx.post('http://127.0.0.1:8000/api/reports/generate?session_id=1&report_type=gov', timeout=30)
md = r.json()['markdown']
html = f"""<!DOCTYPE html>
<html lang=zh><head><meta charset=utf-8><title>政府版报告</title>
<style>
body{{font-family:-apple-system,Segoe UI,Microsoft YaHei,sans-serif;max-width:1100px;margin:24px auto;padding:0 24px;color:#1f2937;line-height:1.7;background:#fafbfc}}
h1{{color:#0f172a;border-bottom:2px solid #e5e7eb;padding-bottom:8px}}
h2{{color:#1e40af;margin-top:32px;font-size:20px}}
blockquote{{border-left:4px solid #93c5fd;background:#eff6ff;padding:8px 16px;margin:12px 0;color:#475569;border-radius:4px}}
table{{margin:12px 0 24px 0}}
ul{{padding-left:24px}}
li{{margin:4px 0}}
</style></head><body>
{chr(10).join('# ' + md.split('\\n# ', 1)[1].splitlines()[0:0] + md.split('\\n# ', 1)[1] if False else md.splitlines())}
</body></html>"""

# 简单把 #/## 标题转 h1/h2
import re
body = md
body = re.sub(r'(?m)^# (.+)$', r'<h1>\1</h1>', body)
body = re.sub(r'(?m)^## (.+)$', r'<h2>\1</h2>', body)
body = re.sub(r'(?m)^> (.+)$', r'<blockquote>\1</blockquote>', body)
# 列表项
body = re.sub(r'(?m)^- (.+)$', r'<li>\1</li>', body)
body = body.replace('<li>', '<ul><li>', 1)
body = body.replace('</li>\n<li>', '</li><li>')
# 但简单替换容易错,所以只处理标题和引用,其他保留原样(含 HTML 表格)

html = f"""<!DOCTYPE html>
<html lang=zh><head><meta charset=utf-8><title>政府版报告</title>
<style>
body{{font-family:-apple-system,Segoe UI,Microsoft YaHei,sans-serif;max-width:1100px;margin:24px auto;padding:0 24px;color:#1f2937;line-height:1.7;background:#fafbfc}}
h1{{color:#0f172a;border-bottom:2px solid #e5e7eb;padding-bottom:8px}}
h2{{color:#1e40af;margin-top:32px;font-size:20px}}
blockquote{{border-left:4px solid #93c5fd;background:#eff6ff;padding:8px 16px;margin:12px 0;color:#475569;border-radius:4px}}
table{{margin:12px 0 24px 0}}
ul{{padding-left:24px}}
li{{margin:4px 0}}
p{{margin:8px 0}}
</style></head><body>
{body}
</body></html>"""

with open('e:/coding-1/糖策agent/gov_report_preview.html', 'w', encoding='utf-8') as f:
    f.write(html)
print('预览文件大小:', len(html), 'bytes')
