import httpx

# ===== 1. 健康检查 =====
r = httpx.get('http://127.0.0.1:8000/api/health', timeout=10)
print('[1] GET /api/health')
print('   ', r.json())

# ===== 2. 驾驶舱汇总 =====
r = httpx.get('http://127.0.0.1:8000/api/dashboard/1', timeout=10)
print()
print('[2] GET /api/dashboard/1  (驾驶舱汇总)')
print('   ', r.json())

# ===== 3. 机构列表(前5)=====
r = httpx.get('http://127.0.0.1:8000/api/indicators/1?limit=5', timeout=10)
print()
print('[3] GET /api/indicators/1?limit=5  (机构列表前 5)')
data = r.json()
items = data if isinstance(data, list) else data.get('items', data.get('results', []))
for it in items[:5]:
    org_id = it.get('org_id')
    rank = it.get('rank')
    score = it.get('final_score')
    risk = it.get('risk_level')
    print(f'   {org_id:12} | 排名:{rank} | 分:{score} | 风险:{risk}')

# ===== 4. 政府版报告 =====
r = httpx.post('http://127.0.0.1:8000/api/reports/generate?session_id=1&report_type=gov', timeout=30)
print()
print('[4] POST /api/reports/generate?report_type=gov  (政府版报告)')
data = r.json()
print('    summary:')
for k, v in data['summary'].items():
    print(f'      {k:14}: {v}')
print('    markdown 前 300 字符(看是否含 HTML 表格):')
print('   ', data['markdown'][:300].replace('\n', ' | '))

# 检查是否含 HTML 表格而非管道符语法
has_table = '<table' in data['markdown']
has_pipe_table = '|---|' in data['markdown']
print(f'    含 <table> 标签: {has_table}    含管道符表格: {has_pipe_table}')

# ===== 5. 机构版报告 =====
r = httpx.post('http://127.0.0.1:8000/api/reports/generate?session_id=1&report_type=org&org_id=HOSP_0059', timeout=30)
print()
print('[5] POST /api/reports/generate?report_type=org&org_id=HOSP_0059  (机构版报告)')
data = r.json()
print('    markdown 前 500 字符:')
print('   ', data['markdown'][:500].replace('\n', ' | '))
print(f'    含 <table> 标签: {"<table" in data["markdown"]}')

# ===== 6. Agent 问答: 高风险机构 =====
r = httpx.post('http://127.0.0.1:8000/api/agent/ask_sync',
               json={'session_id': 1, 'question': '高风险机构'}, timeout=60)
print()
print('[6] POST /api/agent/ask_sync  (问: 高风险机构)')
data = r.json()
ans = data.get('answer', '')
print(f'    答案长度: {len(ans)} 字符')
print(f'    含 <table> 标签(模板路径): {"<table" in ans}')
print(f'    答案前 250 字符:')
print('   ', ans[:250].replace('\n', ' | '))
