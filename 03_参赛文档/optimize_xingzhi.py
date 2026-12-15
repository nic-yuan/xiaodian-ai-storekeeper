# -*- coding: utf-8 -*-
"""对已填好的申报书做优化：外文全称、编号、案例实施效果、附录表述"""
import sys
import docx
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

PATH = sys.argv[1]
doc = docx.Document(PATH)

def set_run(run, text, size=10.5, bold=False):
    run.text = text
    run.font.size = Pt(size)
    run.bold = bold
    run.font.name = "仿宋_GB2312"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        from docx.oxml import OxmlElement
        rFonts = OxmlElement('w:rFonts'); rPr.append(rFonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia'):
        rFonts.set(qn(a), "仿宋_GB2312")

def first_replace_after(start_marker, token, replacement):
    started = False
    for p in doc.paragraphs:
        if not started:
            if p.text.strip().startswith(start_marker):
                started = True
            continue
        for r in p.runs:
            if token in r.text:
                r.text = r.text.replace(token, replacement, 1)
                return True
    return False

# ---- 1. 外文名词首次出现补全称（从「背景及意义」开始） ----
first_replace_after("背景及意义", "AI", "人工智能（AI）")
first_replace_after("背景及意义", "WebApp", "网页应用（WebApp）")
first_replace_after("背景及意义", "API", "应用程序接口（API）")
first_replace_after("背景及意义", "MCP（Model Context Protocol）", "模型上下文协议（MCP，Model Context Protocol）")
first_replace_after("背景及意义", "SaaS", "软件即服务（SaaS）")
first_replace_after("背景及意义", "POS", "销售终端（POS）")

# ---- 2. 二级条目标号改为中文序号（避免与模板自动编号重复） ----
CN = ["一","二","三","四","五","六","七","八","九","十","十一","十二"]
import re
changed = 0
for p in doc.paragraphs:
    if p.style.name != "Normal":
        continue
    if not p.runs:
        continue
    if not all(r.bold for r in p.runs):
        continue
    text = p.text.strip()
    m = re.match(r"^(\d{1,2})\.\s*(.+)$", text)
    if m:
        n = int(m.group(1))
        if 1 <= n <= len(CN):
            new_text = f"（{CN[n-1]}）{m.group(2)}"
            # 清空并重写为单 run，保持加粗与字体
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            run = p.add_run(new_text)
            set_run(run, new_text, size=10.5, bold=True)
            changed += 1

# ---- 3. 应用情况：强化「案例实施效果」 ----
for p in doc.paragraphs:
    if "应用成效（试点目标口径）" in p.text:
        for r in p.runs:
            r.text = r.text.replace("应用成效（试点目标口径）", "案例实施效果与试点目标")
        break

# 在试点口径段落之后插入案例验证段落
anchor = None
for p in doc.paragraphs:
    if p.text.strip().startswith("以「1 个品牌、10 家社区小店、4 周」为试点口径"):
        anchor = p
        break
if anchor is not None:
    new_p = doc.add_paragraph()
    new_p.paragraph_format.line_spacing = 1.5
    new_p.paragraph_format.first_line_indent = Pt(21)
    new_p.paragraph_format.space_after = Pt(2)
    txt = ("案例验证：以门店测试数据为输入（含过期商品、冷链记录缺失、临期混放、缺货、投诉未闭环等 7 类问题），"
           "系统在 2 分钟内输出九节诊断报告，识别缺陷 11 项（P0 1 条、P1 4 条、P2 6 条），生成 9 项整改与 7 项复查，"
           "其中过期商品按红线判定、限 24 小时整改；对全合规门店则输出绿灯、八维均 100 分、无高风险项。"
           "上述为测试验证数据，非真实门店案例，真实试点后将替换为前后对比数据。")
    run = new_p.add_run(txt)
    set_run(run, txt, size=10.5, bold=False)
    anchor._p.addnext(new_p._p)

# ---- 4. 附录：明确「评测报告」 ----
for p in doc.paragraphs:
    if "测试验收记录" in p.text and "评测报告" not in p.text:
        for r in p.runs:
            if "测试验收记录" in r.text:
                r.text = r.text.replace("测试验收记录", "测试验收记录（评测报告）")
                break
        break

# ---- 5. 精简一处宣传化表述 ----
for p in doc.paragraphs:
    if "这是能被海量小店真正用起来的前提" in p.text:
        for r in p.runs:
            r.text = r.text.replace("相较硬件方案，成本与落地门槛下降一个量级，这是能被海量小店真正用起来的前提。",
                                    "相较硬件方案，成本与落地门槛明显下降，更适合在社区小店规模化推广。")
        break

doc.save(PATH)
print("OPTIMIZED, numbering changed:", changed)
