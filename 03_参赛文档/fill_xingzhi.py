# -*- coding: utf-8 -*-
"""填写第三届兴智杯项目申报模板并导出"""
import sys, copy
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SRC = sys.argv[1]
OUT = sys.argv[2]
IMG = sys.argv[3]

doc = docx.Document(SRC)

# ---------- 基础工具 ----------
def style_run(run, size=10.5, bold=False, name="仿宋_GB2312", color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = OxmlElement('w:rFonts')
        rPr.append(rFonts)
    for a in ('w:ascii', 'w:hAnsi', 'w:eastAsia'):
        rFonts.set(qn(a), name)

def clear_cell(cell):
    for p in cell.paragraphs:
        for r in list(p.runs):
            r._element.getparent().remove(r._element)

def set_cell(cell, text, size=10.5, bold=False):
    clear_cell(cell)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    style_run(run, size=size, bold=bold)

def cell_replace(cell, old, new):
    done = False
    for p in cell.paragraphs:
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                done = True
    if not done and old in cell.text:
        txt = cell.text.replace(old, new)
        set_cell(cell, txt, size=10.5)

# ---------- 1. 封面信息表（表 0） ----------
t0 = doc.tables[0]
set_cell(t0.cell(0, 1), "小店 AI 店长")
set_cell(t0.cell(1, 1), "生态协同（专项赛）")
set_cell(t0.cell(2, 1), "一人公司（OPC）AI 创新创业")
set_cell(t0.cell(3, 1), "个人参赛")
set_cell(t0.cell(4, 1), "2026 年 11 月 05 日")

# ---------- 2. 核心技术勾选（表 1） ----------
tech_targets = ["自然语言处理", "多模态", "知识图谱", "深度学习"]
t1 = doc.tables[1]
seen = set()
for row in t1.rows:
    for cell in row.cells:
        tc_id = id(cell._tc)
        if tc_id in seen:
            continue
        seen.add(tc_id)
        txt = cell.text.strip()
        for label in tech_targets:
            if label in txt and "□" in txt:
                cell_replace(cell, "□" + label, "☑" + label)
                break

# ---------- 3. 应用发展阶段（表 2） ----------
t2 = doc.tables[2]
for row in t2.rows:
    for cell in row.cells:
        if "方案验证阶段" in cell.text and "□" in cell.text:
            cell_replace(cell, "□方案验证阶段", "☑方案验证阶段")

# ---------- 4. 内容注入工具 ----------
body = doc.element.body

def is_heading(p):
    pPr = p._p.find(qn('w:pPr'))
    if pPr is None:
        return False
    ps = pPr.find(qn('w:pStyle'))
    if ps is None:
        return False
    return ps.get(qn('w:val')) in ('1', '2')

def find_heading(text):
    for p in doc.paragraphs:
        if p.text.strip().startswith(text) and is_heading(p):
            return p
    raise ValueError("heading not found: " + text)

def remove_following_until_heading(heading):
    el = heading._p
    nxt = el.getnext()
    removed = []
    while nxt is not None:
        tag = nxt.tag.split('}')[-1]
        if tag == 'p':
            pPr = nxt.find(qn('w:pPr'))
            style = None
            if pPr is not None:
                ps = pPr.find(qn('w:pStyle'))
                if ps is not None:
                    style = ps.get(qn('w:val'))
            if style in ('1', '2'):
                break
        elif tag == 'tbl':
            break
        removed.append(nxt)
        nxt = nxt.getnext()
    for r in removed:
        r.getparent().remove(r)

def new_para(text, size=10.5, bold=False, indent=True, align=None, space_after=2):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    if indent:
        pf.first_line_indent = Pt(21)
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    style_run(r, size=size, bold=bold)
    return p

def new_bullet(text, size=10.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(1)
    pf.left_indent = Pt(21)
    pf.first_line_indent = Pt(-0)
    r = p.add_run("• " + text)
    style_run(r, size=size)
    return p

def new_table(rows, widths=None, header=True, size=9):
    n_r, n_c = len(rows), len(rows[0])
    tb = doc.add_table(rows=n_r, cols=n_c)
    tb.style = 'Table Grid'
    tb.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = tb.cell(i, j)
            clear_cell(cell)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(str(val))
            style_run(r, size=size, bold=(header and i == 0))
            if header and i == 0:
                tcPr = cell._tc.get_or_add_tcPr()
                shd = OxmlElement('w:shd')
                shd.set(qn('w:fill'), 'EDF2F8')
                tcPr.append(shd)
    if widths:
        total = sum(widths)
        limit = 14.4
        if total > limit:
            widths = [w * limit / total for w in widths]
        for j, w in enumerate(widths):
            for row in tb.rows:
                row.cells[j].width = Cm(w)
    return tb

def new_image(path, width_cm=14.0, caption=None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run()
    run.add_picture(path, width=Cm(width_cm))
    out = [p]
    if caption:
        cp = doc.add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_after = Pt(6)
        cr = cp.add_run(caption)
        style_run(cr, size=9, color=RGBColor(0x6B, 0x7C, 0x90))
        out.append(cp)
    return out

def insert_after(heading, items):
    """items: list of ('p'|'b'|'t'|'img', payload) ；按顺序插到标题后"""
    elements = []
    for kind, payload in items:
        if kind == 'p':
            elements.append(new_para(payload)._p)
        elif kind == 'b':
            elements.append(new_para(payload, bold=True, indent=False)._p)
        elif kind == 'bullet':
            elements.append(new_bullet(payload)._p)
        elif kind == 't':
            tbl = new_table(*payload)
            elements.append(tbl._tbl)
        elif kind == 'img':
            path, cap = payload
            for pp in new_image(path, 14.0, cap):
                elements.append(pp._p)
    anchor = heading._p
    for el in reversed(elements):
        anchor.addnext(el)

# ---------- 5. 各章节内容 ----------
h = find_heading("项目名称（与官网提交材料保持一致）")
remove_following_until_heading(h)
insert_after(h, [('p', "小店 AI 店长")])

h = find_heading("应用行业及场景")
remove_following_until_heading(h)
insert_after(h, [('p', "零售 / 社区零售。面向社区小店（夫妻店）的经营者、连锁便利店与社区生鲜门店，以及连锁品牌的加盟管理总部；核心场景为门店经营风险诊断与门店陈列巡检。")])

# ---- 背景及意义 ----
h = find_heading("背景及意义")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 一人公司正在成为 AI 时代的重要创业形态"),
 ('p', "大模型与各类 AI 工具的平民化，使过去需要整支团队完成的创意验证、产品开发与运营，如今单人即可推进。技术门槛下降催生了「一人公司」（One Person Company，OPC）这一新形态。但单人创业者仍面临全流程效率、资源整合与市场验证的系统性挑战，如何用 AI 释放个人全链路能力，是本次赛题的核心命题。"),
 ('b', "2. 社区小店数量庞大，但长期缺少「经营诊断」能力"),
 ('p', "社区小店是零售体系的毛细血管，承担着居民日常消费与便民服务。但小店普遍面临三个结构性短板：不会看——不知道货架、效期、价签、冷链哪里出了问题；不会算——订货凭感觉，缺货与积压并存；不会卖——促销与活动靠经验。与此同时，连锁与加盟总部面临人工巡店成本高、频次低、标准层层衰减、加盟店执行走样却看不见的管控难题。"),
 ('b', "3. 供给侧存在明显缺口"),
 ('p', "现有方案各对一半：合规检查表有依据、可追责，但只查「违不违法」，不解决经营问题；经营咨询与督导有方法，却依赖个人经验、结论不可复现、难以规模化；通用 AI 看图与问答速度快，但只描述现象，不判定、不分级、不闭环。市场缺少的不是「会聊天的 AI」，而是「有依据、可复现、能闭环」的门店诊断能力。"),
 ('b', "4. 为什么是现在"),
 ('p', "大模型的长文本理解、知识库检索与多模态识别能力已足以支撑复杂业务规则；智能体平台让单人即可完成从需求分析、提示词与知识库工程、测试验证到发布运营的全流程。把内控审计的方法论固化为 AI 能力，第一次具备了工程可行性。"),
 ('b', "5. 项目意义"),
 ('p', "本项目以「内控思路为骨架、法规监管为标尺、零售实操为内核」，把审计的七步诊断链移植到门店场景，用一部手机、说几句话即可产出可交付、可追责、可复查的《门店经营风险诊断报告》。对小店，它是零门槛的「AI 店长」；对总部，它是低成本、标准化的巡店与整改抓手；对行业，它探索了一条「专业知识 + AI 工程 + 一人公司」的普惠路径。"),
])

# ---- 主要场景及功能 ----
h = find_heading("主要场景及功能")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 三个应用场景"),
 ('p', "场景一：单店自查。店主打开对话，拍照或口述店内问题、给出本周销量与库存，系统输出诊断报告、整改清单与复查清单，解决「不知道哪里有问题、不知道怎么改」。"),
 ('p', "场景二：总部督导巡店。督导按门店批量诊断，横向对比各店得分与缺陷分布，跟踪整改进度与复查结果，把「跑店」转为「看报告 + 抽查」，降低巡店人力成本。"),
 ('p', "场景三：供应链企业赋能门店。区域零售与供应链企业（如同福集团等）把诊断服务作为门店服务抓手，配合商品库、仓配与运营标准，提升门店粘性与复购。"),
 ('b', "2. 核心功能"),
 ('t', ([[ "功能模块", "输入", "输出" ],
        [ "对话入口", "开场白与三个预设问题", "30 秒内明确该提供什么" ],
        [ "AI 巡店", "货架、价签、冷柜、后仓照片，或口述", "缺货空置、价签不符、陈列错位、临期/过期等问题清单，附证据与等级" ],
        [ "AI 算账", "一周销量、库存（表格或口述）", "补货建议、滞销 TOP、周转与缺货分析" ],
        [ "AI 卖货", "临期清单、活动目标", "临期促销方案、社群话术、活动方案" ],
        [ "九节报告", "自动汇总", "门店档案、诊断结论、高风险项、八维评分、缺陷明细、数据简析、整改清单、复查清单、待补充证据" ],
        [ "整改与复查", "报告结论", "责任人、期限、验收方式；30 天复查清单" ]], [3.2, 5.2, 7.0])),
 ('b', "3. 交付物：九节诊断报告"),
 ('p', "报告不是「问题清单」，而是可交付的诊断结论：第二节给出总分、红黄绿灯与缺陷分布；第三节只保留不超过 3 条高风险项；第四节八维评分写明扣分明细，任何人可手工复算；第五节缺陷明细做到「一条问题、一个证据、一个标准、一个等级、一个动作、一个期限」；第七、八节把整改与复查落到人与时间。"),
])

# ---- 实现方案 ----
h = find_heading("实现方案")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 设计理念"),
 ('p', "内控为骨架：把「目标—风险—控制点—证据—缺陷—整改—复查」七步链作为诊断主干，报告九节即七步链的展开。法规为标尺：红线来自《食品安全法》《消防法》《计量法》《明码标价和禁止价格欺诈规定》等法定要求，判断可追溯；法规类红线与内控自定红线分栏标注，不把内控偏好写成法定义务。零售为内核：检查项、基准值与整改动作来自门店实操，确保判得准、改得动。"),
 ('b', "2. 技术路线"),
 ('p', "方案以智能体为运行载体，由四部分构成：① 提示词工程固化角色、流程、红线、五档评分与输出自检；② 四层知识库承载判定依据与整改知识；③ 视觉多模态实现零硬件拍照巡检；④ 通过 WebApp、API 与 MCP（Model Context Protocol）三种方式对外提供服务。"),
 ('img', (IMG + r"\arch.png", "图 1  系统架构（五层）")),
 ('b', "3. 知识库：行业知识的注入与语义对齐"),
 ('p', "知识库采用四层结构，每层只回答一类问题，避免「资料堆得越多、结果越不准」。L1 法规红线回答「什么算错、依据是什么」；L2 方法论回答「怎么系统地查」；L3 执行层回答「具体查什么、怎么改」；L4 客户定制承载品牌自有标准，整层可替换。"),
 ('img', (IMG + r"\kb.png", "图 2  知识库四层结构与来源级别")),
 ('p', "为保证「懂行业语言」，所有知识按 A–F 六级标注来源：A 法定强制、B 监管操作、C 行业推荐、D 方法论、E 客户标准、F 自有经验。检查项统一使用 A01–H05 编号，案例统一使用 LC01–LC20，任何一条结论都能回溯到「依据哪一级、哪一条」。这一设计使通用大模型不必重新训练，即可通过检索与结构化约束获得行业判定能力，实现行业知识体系的有效注入与语义对齐。"),
 ('b', "4. 判定与评分机制：从信息检索到智能决策"),
 ('p', "判定分五档：符合（0 分）、轻微不符（−10 分，P2）、严重不符（−25 分，P1）、待补充（不计分）、不适用（N/A，不计分且不进分母）。维度分 = max(0, 100 − 该维度扣分合计)，仅对已判项计分；证据覆盖率低于 70% 的维度记「不可评级」；总分取已评级维度的算术平均，并设置封顶规则：命中 P0 直接红灯，严重项过多或维度分过低时总分封顶，避免「平均分稀释风险」。"),
 ('p', "红线采用事实触发：过期/变质/三无食品、无证经营、无证售烟、冷链温度超标且商品在售、消防通道堵塞或器材失效、电子秤未检定等，命中即判 P0、一票否决，禁止先判「轻微不符」再降级。这一机制把「AI 描述现象」推进为「AI 给出可执行、可追责的判定」。"),
 ('b', "5. 证据链与输出自检"),
 ('p', "每条缺陷必须对应「检查项 + 现状证据 + 标准要求」，无证据判「待补充」；照片看不清要求重拍，禁止猜测。输出前执行自检：红线是否命中、用户给的数据是否全部落到维度、结论条数是否等于明细表条数、待补充条数是否等于第九节行数、同一缺陷是否只扣一个维度、表格列数是否完整。六问不过，先修正再输出。"),
 ('b', "6. 软硬件部署"),
 ('p', "纯 SaaS 形态，无需硬件、无需门店系统对接、无需培训。门店侧只需一部手机；企业侧可通过 WebApp 直接使用，或经 API / MCP 集成到自有系统。数据最小化：只采集诊断必需信息，照片仅用于本次诊断，不留存超出必要期限。"),
 ('b', "7. 一人公司如何用 AI 完成全流程"),
 ('p', "需求分析：借助 AI 检索公开法规与行业资料、对照监管检查表整理检查项；产品设计：用 AI 生成知识库结构、评分口径与报告模板并反复评审；开发实现：通过智能体平台完成提示词、知识库、视觉与发布配置，无需传统编码；测试验证：用 AI 生成测试用例并做三轮独立审查（法规真实性、可操作性、一致性）；文档与运营：由 AI 辅助生成申报材料、演示脚本与迭代计划。全流程由一人完成，验证了 AI 对单人创业链路的实质放大。"),
 ('b', "8. 持续学习机制"),
 ('p', "一是案例入库：每次真实诊断的缺陷、整改与复查结果结构化沉淀为案例，反哺判定；二是偏差台账：复核对不上的判定记入台账，反推修改检查项或评分口径；三是版本迭代：知识库按版本管理（当前 v1.1），法规半年复核一次，客户标准整层替换；四是人机协同：前 10 份报告人工复核后发出，人工修正结果回流为规则。系统因此具备「越用越准」的动态进化能力。"),
])

# ---- 项目创新点 ----
h = find_heading("项目创新点")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 方法论创新：把内控审计移植到门店诊断"),
 ('p', "市面方案多在「识别」层面竞争（看得见什么），本方案把审计的七步链、五要素映射与关键控制机制（不相容职务分离、授权审批、凭证记录、实物控制、独立复核）移植到门店，使报告从「现象描述」升级为「审计结论」。这是专业方法论与 AI 的结合，而非提示词技巧。"),
 ('b', "2. 判定创新：法规红线与内控分级分离"),
 ('p', "红线分「法规类 6 条」与「内控自定类 2 条」，前者可追溯到法条，后者明确标注为内部标准。既守住法定底线，又避免把企业内控偏好包装成法规义务——这在与监管、客户沟通时尤其重要。"),
 ('b', "3. 工程创新：可复现、可追责、可复核"),
 ('p', "五档判定、固定扣分、覆盖率与封顶规则，使同一输入的结果可复算；每条缺陷可追到证据；复查清单要求「可检查的通过标准」。报告不再是「AI 写的作文」，而是可被总部、监管、客户逐条核对的交付物。"),
 ('b', "4. 落地创新：零硬件、零系统对接、零学习成本"),
 ('p', "不装摄像头、不接 POS、不做驻场实施，店长用手机拍照或说几句话即可。相较硬件方案，成本与落地门槛下降一个量级，这是能被海量小店真正用起来的前提。"),
 ('b', "5. 商业创新：知识库即标准，换品牌 3 天上线"),
 ('p', "客户标准独立为 L4 层，换一个品牌只需替换陈列图、商品库与区域基准，检查框架、评分口径与报告模板不动。诊断能力因此可复制、可规模化。"),
 ('t', ([[ "对比维度", "传统合规检查表", "经营咨询/督导", "通用 AI 看图/问答", "本方案" ],
        [ "依据", "有，但只查违法", "依赖个人经验", "无", "法规 + 内控双依据" ],
        [ "可复现", "高", "低", "低", "高（五档 + 固定扣分 + 封顶）" ],
        [ "可追责", "中", "低", "低", "高（证据链 + 复查）" ],
        [ "成本", "中", "高", "低", "低（零硬件）" ],
        [ "可复制", "中", "低", "中", "高（知识库即标准）" ]], [3.0, 3.6, 3.6, 3.6, 4.0])),
 ('b', "6. 与评审维度的对应"),
 ('t', ([[ "评审维度", "本方案对应内容" ],
        [ "创业方向的创意与价值（20%）", "瞄准小店「不会看、不会算、不会卖」的真实需求，以「内控式诊断」形成差异化定位；面向百万级小店与连锁总部，市场空间可支撑持续发展" ],
        [ "AI 全流程赋能深度（30%）", "需求分析、知识库构建、提示词工程、测试审查、文档运营均由一人借助 AI 完成；AI 替代了资料整理、判定计算、报告撰写等重复劳动，放大了个人专业能力" ],
        [ "商业逻辑的完整性与可行性（25%）", "个人参赛、轻资产、零硬件；收入来自诊断订阅与客户标准接入；已具备可演示原型与验证记录，试点对接中" ],
        [ "方案完整性与表达质量（25%）", "按官方模板完整填报，含背景、场景、实现、创新、市场、商业模式、应用情况、社会效益与附录材料" ]], [4.6, 12.0])),
 ('p', "此外，方案在「行业数据融合深度、精准决策提升、持续学习能力、普惠推广价值」四个维度同样具备支撑：知识库四层结构与 A–F 来源级别实现行业知识注入与语义对齐；五档判定、红线一票否决与封顶规则把信息检索推进为可执行决策；案例入库、偏差台账与人工复核形成持续学习闭环；零硬件与低门槛定价体现普惠特征。"),
])

# ---- 市场分析 ----
h = find_heading("市场分析")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 市场需求"),
 ('p', "小店经营者的核心诉求不是「上一套系统」，而是「有人告诉我哪里有问题、先改什么、几天改完」。总部侧的诉求是「低成本看见真实门店状态、让标准落下去」。两类需求都指向同一个产品形态：轻量、可解释、可闭环的诊断服务。"),
 ('b', "2. 市场趋势"),
 ('p', "一是零售数字化从「卖系统」转向「卖结果」，门店更愿意为可量化的改善付费；二是大模型与智能体降低了专业服务的边际成本，原本只有大型连锁才养得起的督导与审计能力，第一次可以下沉到社区店；三是监管趋严与食品安全责任加重，门店对合规自查的需求持续上升。"),
 ('b', "3. 市场容量与接受度"),
 ('p', "社区小店数量庞大，连锁化与加盟化持续推进，形成「总部—加盟店」的天然分销网络；通过供应链企业批量触达，获客成本远低于逐店地推。产品采用对话式交互、零硬件、可按店订阅，单店决策成本低，接受门槛低。"),
 ('b', "4. 规模化落地可行性"),
 ('p', "规模化不依赖增加人力，而依赖知识库复制：新增一个品牌只需替换 L4 客户标准层（陈列图、商品库、区域基准），3 天即可上线；新增一个业态只需追加业态检查包。诊断口径固定、报告结构固定，服务质量不随规模下降。"),
])

# ---- 商业模式分析 ----
h = find_heading("商业模式分析")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 市场定位"),
 ('p', "不做大而全的零售 SaaS，只做「门店经营诊断」这一层：对小店是随身的 AI 店长，对总部是低成本的巡店与整改抓手，对供应链企业是门店服务抓手。定位清晰带来两个好处：不与客户既有系统竞争，容易嵌入合作方生态。"),
 ('b', "2. 潜在竞争者与替代品"),
 ('p', "竞争者包括零售 SaaS 厂商（偏系统、偏报表）、AI 巡检硬件厂商（偏设备、偏识别）、咨询与督导服务（偏人力）。替代品是「店长自己看 + 总部偶尔巡店」。本方案的差异在于：以内控方法论形成判定与分级能力，且零硬件、可按店订阅，避开硬件价格战与系统实施战。"),
 ('b', "3. 合作模式"),
 ('p', "与区域零售与供应链企业（如同福集团等）合作：对方提供商品库、仓配、门店网络与运营标准，本方案提供诊断智能体、方法论与知识库，按项目或订阅分成；与初芯等智能体平台合作，按调用量计费。"),
 ('b', "4. 获客路径"),
 ('p', "第一步，通过供应链企业与连锁总部的门店网络批量触达，避免逐店地推；第二步，用免费诊断做信任建立，转化为订阅；第三步，以标杆门店与整改前后对比形成口碑与转介绍。"),
 ('b', "5. 收入模型与成本结构"),
 ('t', ([[ "收入项", "计价方式", "说明" ],
        [ "诊断订阅", "按店/月", "基础诊断、报告、整改与复查跟踪" ],
        [ "客户标准接入", "按项目", "陈列图、商品库、区域基准的接入与校准" ],
        [ "增值服务", "按次/按项目", "专项诊断、整改陪跑、报告定制" ]], [4.2, 3.4, 9.0])),
 ('p', "成本以 AI 调用与知识库维护为主，无硬件、无驻场、无销售团队，边际成本随调用规模下降；一人公司形态使固定成本极低，具备可持续经营的现金流基础。"),
 ('b', "6. 份额预期与融资"),
 ('p', "早期以单区域、单品牌试点为主，不追求份额；验证付费意愿与复购后再复制。个人创业、轻资产运行，暂无融资计划，避免在验证期稀释决策权。"),
])

# ---- 应用情况 ----
h = find_heading("应用情况（如有）")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 当前阶段"),
 ('p', "项目处于方案验证阶段：已完成产品设计、知识库与智能体搭建、演示环境发布与多轮测试验证；正在与区域零售与供应链企业（如同福集团等）对接试点，尚未形成商用合同与付费收入。"),
 ('b', "2. 已完成的应用验证"),
 ('t', ([[ "验证项", "结果" ],
        [ "智能体发布", "已在人民网「初芯」智能体平台发布，提供 WebApp、API 与 MCP 三种访问方式" ],
        [ "知识库", "v1.1，约 3.8 万字，L1–L4 四层 + 附录（判定口径、来源与审查记录）" ],
        [ "提示词", "v0.3，含红线清单、五档判定、覆盖率与封顶、数据映射、自检六问、九节输出格式" ],
        [ "测试用例", "问题店 / 正常店 / 信息缺失 / 拍照巡检四类用例，期望值可复算" ],
        [ "质量审查", "三轮独立审查（法规真实性、可操作性、一致性）+ 两轮复核，15 项阻断问题全部修复" ],
        [ "演示环境", "对话入口、开场白、预设问题、引用标注均已配置，支持手机与浏览器访问" ]], [4.2, 12.4])),
 ('b', "3. 应用成效（试点目标口径）"),
 ('p', "以「1 个品牌、10 家社区小店、4 周」为试点口径，目标为：单店巡店耗时由 30–40 分钟降至 5 分钟以内；巡店频次由每月 1 次提升至每周 1 次；诊断报告从 0 到每周每店 1 份；缺货率下降 20%、生鲜损耗率下降 15%。上述为目标值，试点首周测基线，之后以真实前后对比替换。"),
 ('b', "4. 尚未具备的条件"),
 ('p', "尚无付费客户与商用合同；区域基准数据、客户陈列图与商品库需在试点中接入；真实案例库尚待试点积累。项目对这些限制如实说明，不以演示数据替代经营数据。"),
])

# ---- 社会效益 ----
h = find_heading("社会效益")
remove_following_until_heading(h)
insert_after(h, [
 ('p', "一是推动小店数字化普惠。社区小店抗风险能力弱、无力承担系统与咨询成本，本方案以零硬件、低门槛的方式把「总部级」诊断能力下沉到单店，缩小数字鸿沟。"),
 ('p', "二是服务食品安全治理。通过效期、冷链、证照、消防等红线的常态化自查，把监管要求转化为门店可执行的日常动作，降低食品安全风险。"),
 ('p', "三是支持一人公司与灵活就业。项目本身验证了「专业知识 + AI 工程」的单人创业路径，为具备行业经验但缺少技术团队的个体提供可复制的范式。"),
 ('p', "四是形成可复用的公共知识资产。检查项、判定标准与整改模板按来源级别标注，可与行业标准、监管要求对接，具备向更多业态与地区推广的基础。"),
])

# ---- 附录 ----
h = find_heading("附录")
remove_following_until_heading(h)
insert_after(h, [
 ('b', "1. 演示环境与实际应用图片"),
 ('img', (IMG + r"\chat_opening.png", "图 3  对话入口：开场白与三个预设问题（初芯 WebApp 实机）")),
 ('p', "演示链接：https://agent.people.cn/chat/KQKBcNJLQrevl6b9（初芯智能体平台 WebApp，浏览器或手机打开即可体验）。"),
 ('img', (IMG + r"\builder.png", "图 4  智能体编排与诊断报告/整改清单实时预览")),
 ('b', "2. 测试验收记录"),
 ('t', ([[ "用例", "输入要点", "验收结果" ],
        [ "问题店", "含过期商品、冷链记录缺失、临期混放、缺货、投诉未闭环等", "红灯；P0 1 条；食品安全维度 40 分；库存 65 分；总分按规则封顶" ],
        [ "正常店", "各项合规、台账齐全、无缺陷", "绿灯；八维均为 100 分；无高风险项" ],
        [ "信息缺失", "仅提供门店名称与业态", "大量「待补充」；不编造数据；提示证据不足" ],
        [ "拍照巡检", "上传货架照片", "能指出具体位置问题；看不清时要求重拍" ]], [2.8, 7.6, 6.2])),
 ('b', "3. 知识库结构"),
 ('p', "知识库分为 L1 法规红线、L2 方法论、L3 执行层（检查项、整改模板、报告模板、业态差异、案例库）、L4 客户定制四层，共约 3.8 万字，全部标注 A–F 来源级别。上传至平台时按 8 个分片文件组织，以保证检索命中率。"),
 ('img', (IMG + r"\flow.png", "图 5  内控七步诊断链")),
 ('b', "4. 接口调用示例（MCP）"),
 ('p', "服务端点：https://agent.people.cn/mcp/server/jK6TFbhECTikM1cN/mcp；工具名：门店经营诊断助手；入参：query（用户输入/问题内容）。调用流程为 initialize → tools/list → tools/call，可在支持 MCP 的客户端中直接集成。"),
 ('p', "示例请求：{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"门店经营诊断助手\",\"arguments\":{\"query\":\"帮我诊断这家便利店：……\"}}}"),
 ('b', "5. 声明"),
 ('p', "本方案为 AI 辅助诊断工具，诊断结论不替代门店经营决策，最终判断需人工复核。所引用法规以现行有效文本为准；标注「自定标准」的评分口径、缺陷分级与业态基准值为本产品内部标准，不构成法规解释。"),
])

# ---------- 6. 保存 ----------
cp = doc.core_properties
cp.title = "小店 AI 店长 · 兴智杯项目申报"
cp.author = "nic-yuan"
cp.subject = "第三届兴智杯全国人工智能创新应用大赛 解决方案赛"
doc.save(OUT)
print("SAVED", OUT)
