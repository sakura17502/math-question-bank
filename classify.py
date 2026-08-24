#!/usr/bin/env python3
"""
高中数学题库 — 自动分类脚本
用法：python classify.py <源目录> <题库目录>

功能：
1. 读取每个 .md 文件内容
2. 关键词匹配 → 确定知识点 + 子知识点
3. 检测难度等级（高考/一试/二试/初中竞赛）
4. 移动到对应目录
5. 更新 frontmatter（topic, level）
6. 生成分类报告
"""

import os, sys, re, shutil
from pathlib import Path
from datetime import date
from collections import Counter

# Windows 控制台默认 GBK 编码，输出 emoji/中文会报 UnicodeEncodeError；
# 统一重配 stdout 为 UTF-8。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ═══════════════════════════════════════════
# 知识点关键词表（板块 → 子知识点 → 关键词列表）
# ═══════════════════════════════════════════

TOPICS = {
    "集合与逻辑": {
        "集合的概念与运算": [
            "集合", "子集", "交集", "并集", "补集", "全集", "空集",
            "Venn图", "元素", "属于", "包含于", "真子集",
        ],
        "充分条件与必要条件": [
            "充分条件", "必要条件", "充要条件", "全称量词",
            "存在量词", "命题", "逆否命题", "否定", "或且非",
        ],
    },
    "不等式": {
        "一元二次不等式": [
            "一元二次不等式", "二次不等式", "解集", "判别式", "求根",
            "ax²+bx+c", "恒正", "恒负",
        ],
        "基本不等式": [
            "基本不等式", "均值不等式", "柯西", "算术平均", "几何平均",
            "a+b", "ab≤", "a²+b²", "调和平均", "平方平均",
        ],
        "含参不等式": [
            "含参不等式", "参数不等式", "分类讨论", "恒成立",
            "有解", "无解", "解关于x",
        ],
    },
    "函数与导数": {
        "函数性质": [
            "定义域", "值域", "单调性", "奇偶性", "周期性",
            "对称性", "有界性", "函数图像", "函数图象",
        ],
        "二次函数": [
            "二次函数", "抛物线", "对称轴", "顶点", "开口",
            "y=ax²", "f(x)=ax²", "配方法",
        ],
        "指对幂函数": [
            "指数函数", "对数函数", "幂函数", r"e\^x", r"\\ln", r"\\log",
            "换底公式", "指数方程", "对数方程", "同底",
        ],
        "零点与方程": [
            "零点", "零点存在性", "零点个数", "f(x)=0",
            "根", "二分法", "函数的零点", "方程的解",
        ],
        "导数与极值": [
            "导数", "求导", "极值", "最值", r"f'(x)", "切线",
            "单调区间", "极值点", "拐点", "凹凸性",
            "恒成立求参", "参数范围", "构造函数",
        ],
        "函数综合": [
            "函数与方程", "函数与不等式", "抽象函数",
            "分段函数", "复合函数", "反函数",
        ],
    },
    "数列": {
        "等差数列": [
            "等差数列", "公差", "等差中项",
            r"a_n = a_1 \+ \(n-1\)d", r"S_n = n\(a_1\+a_n\)/2",
        ],
        "等比数列": [
            "等比数列", "公比", "等比中项",
            r"a_n = a_1q\^\{n-1\}", r"S_n = a_1\(1-q\^n\)/\(1-q\)",
        ],
        "递推数列": [
            "递推", r"a_\{n\+1\}", r"a_{n+1}", "不动点",
            "特征方程", "通项", "构造数列", "累加", "累乘",
            "待定系数", "一阶线性递推",
        ],
        "数列综合": [
            "数列综合", "数列创新", "数列放缩", "数列不等式",
            "数学归纳法", "数列极限",
        ],
    },
    "三角与向量": {
        "三角恒等变换": [
            "三角恒等", "和差化积", "积化和差", "倍角", "半角",
            r"\\sin", r"\\cos", r"\\tan", "诱导公式",
            "两角和", "两角差", "辅助角",
        ],
        "三角函数图象与性质": [
            "三角函数图象", "三角函数图像", "正弦函数", "余弦函数",
            "正切函数", "周期", "振幅", "相位", r"y=\\sin", r"y=\\cos",
            r"y=\\tan", "五点法",
        ],
        "解三角形": [
            "正弦定理", "余弦定理", "解三角形",
            r"a/\\sin A", r"a²=b²\+c²-2bc", "面积", "S=",
            "海伦公式",
        ],
        "平面向量": [
            "向量", "内积", "数量积", "共线", "垂直",
            "投影", "基底", "坐标表示", r"\\vec", "平行四边形",
            "三点共线",
        ],
    },
    "复数": {
        "_default": [
            "复数", "虚数", r"\\i", "a+bi", "模", "辐角",
            "共轭复数", "复平面", "棣莫弗", "实部", "虚部",
        ],
    },
    "立体几何": {
        "_default": [
            "立体几何", "三棱柱", "三棱锥", "四棱锥", "正方体",
            "长方体", "球", "圆柱", "圆锥", "体积", "表面积",
            "二面角", "线面角", "线面平行", "线面垂直",
            "面面平行", "面面垂直", "三视图", "外接球", "内切球",
            "建系", "空间直角坐标系", "法向量",
        ],
    },
    "解析几何": {
        "直线与圆": [
            "直线方程", "圆方程", "直线与圆", "切线", "弦",
            "圆心", "半径", "距离公式", "点到直线",
        ],
        "椭圆": [
            "椭圆", r"x²/a²\+y²/b²=1", "焦点", "离心率",
            "准线", "焦半径", "长轴", "短轴",
        ],
        "双曲线": [
            "双曲线", r"x²/a²-y²/b²=1", "渐近线", "焦点",
            "离心率", "实轴", "虚轴",
        ],
        "抛物线": [
            "抛物线", r"y²=2px", "焦点", "准线", "抛物线方程",
            "焦半径公式",
        ],
    },
    "概率与统计": {
        "_default": [
            "概率", "统计", "期望", "方差", "正态分布",
            "二项分布", "超几何分布", "频率", "样本", "总体",
            "回归", "独立性检验", "随机变量", "分布列",
            "条件概率", "全概率", "贝叶斯", "卡方",
        ],
    },
    "计数原理": {
        "排列组合": [
            "排列", "组合", r"A_n\^m", r"C_n\^m", "阶乘",
            "计数", "插空", "隔板", "捆绑", "优先法",
            "圆排列", "可重复排列",
        ],
        "二项式定理": [
            "二项式定理", "二项式", "展开式", "系数",
            "杨辉三角", r"\(a\+b\)\^n", "通项公式", "T_r+1",
        ],
    },
    "预备知识与初中竞赛": {
        "整式与因式分解": [
            "整式", "因式分解", "多项式", "乘法公式",
            "平方差", "完全平方", "十字相乘", "提公因式",
            "分组分解", "添项拆项",
        ],
        "方程与不等式": [
            "方程", "一元一次", "一元二次", "韦达定理",
            "分式方程", "无理方程", "根的判别式",
            "不等式组", "绝对值方程",
        ],
        "初中几何": [
            "三角形", "全等", "相似", "勾股定理",
            "四边形", "平行四边形", "矩形", "菱形", "梯形",
            "圆", "圆周角", "圆心角", "切线长",
            "面积比", "线段比",
        ],
        "初中数论与组合": [
            "整除", "同余", "质数", "因数", "倍数",
            "奇数", "偶数", "完全平方数", "高斯函数",
            "格点", "不定方程初等",
        ],
    },
    "竞赛-数论": {
        "_default": [
            "数论", "同余", "整除", "质数", "素数",
            "算术基本定理", "费马小定理", "欧拉定理",
            "威尔逊定理", "中国剩余定理", "佩尔方程",
            "丢番图方程", "不定方程", "高斯函数", r"\[x\]",
            "阶", "原根", "二次剩余", "勒让德符号",
            "完全剩余系", "简化剩余系", "欧拉函数",
        ],
    },
    "竞赛-组合": {
        "_default": [
            "组合", "图论", "染色", "抽屉原理", "容斥原理",
            "极端原理", "组合极值", "拉姆齐", "匹配", "覆盖",
            "生成函数", "递推计数", "算两次", "双计数",
        ],
    },
    "竞赛-平面几何": {
        "_default": [
            "共点", "共线", "共圆", "四点共圆", "梅涅劳斯",
            "塞瓦", "托勒密", "西姆松", "欧拉线", "九点圆",
            "内心", "外心", "重心", "垂心", "旁心",
            "根轴", "反演", "位似", "完全四边形",
            "密克点", "西摩松线", "垂足三角形",
        ],
    },
    "竞赛-代数": {
        "_default": [
            "不等式", "柯西", "排序不等式", "切比雪夫",
            "琴生", "伯努利", "舒尔", "函数方程",
            "多项式", "代数变形", "数学归纳法",
        ],
    },
}


def detect_level(filepath, filename, content):
    """检测难度等级"""
    full_text = filename + " " + content[:500]
    full_path = str(filepath).lower()

    # 目录名/文件名提示
    if "二试" in full_path or "二试" in full_text:
        return "二试"
    if "初中竞赛" in full_path or "初中竞赛" in full_text or "初中" in full_path:
        if any(kw in full_text for kw in ["竞赛", "联赛", "奥数", "奥赛"]):
            return "初中竞赛"
    if "一试" in full_path or "高联一试" in full_path or "一试" in full_text:
        return "一试"
    if "高联" in full_path or "联赛" in full_path:
        return "一试"  # 默认高联归入一试
    if "高考压轴" in full_path or "高考" in full_path or "高考" in full_text:
        return "高考"

    return "高考"


def classify_content(content):
    """
    关键词匹配 → (板块, 子知识点, 得分)
    返回得分最高的前 3 个候选
    """
    scores = {}

    for topic, subtopics in TOPICS.items():
        for subtopic, keywords in subtopics.items():
            score = 0
            matched = []
            for kw in keywords:
                count = len(re.findall(kw, content, re.IGNORECASE))
                if count > 0:
                    score += count * (2 if len(kw) > 3 else 1)
                    matched.append(kw)
            if score > 0:
                key = (topic, None if subtopic == "_default" else subtopic)
                if key not in scores:
                    scores[key] = (0, [])
                old_score, old_matched = scores[key]
                scores[key] = (old_score + score, old_matched + matched)

    # 排序
    ranked = sorted(scores.items(), key=lambda x: x[1][0], reverse=True)
    return [(topic, subtopic, score, matched) for (topic, subtopic), (score, matched) in ranked]


def update_frontmatter(filepath, topic_list, level):
    """更新或添加 frontmatter"""
    with open(filepath, "r", encoding="utf-8") as f:
        text = f.read()

    today = date.today().isoformat()

    if text.startswith("---"):
        # 已有 frontmatter —— 更新 topic 和 level
        end = text.find("---", 3)
        if end == -1:
            return
        fm_text = text[3:end].strip()
        body = text[end + 3:]

        # 更新 topic
        if re.search(r"^topic:", fm_text, re.MULTILINE):
            fm_text = re.sub(
                r"^topic:.*$", f"topic: {topic_list}", fm_text, flags=re.MULTILINE
            )
        else:
            fm_text += f"\ntopic: {topic_list}"

        # 更新 level
        if re.search(r"^level:", fm_text, re.MULTILINE):
            fm_text = re.sub(
                r"^level:.*$", f"level: {level}", fm_text, flags=re.MULTILINE
            )
        else:
            fm_text += f"\nlevel: {level}"

        new_text = f"---\n{fm_text}\n---{body}"
    else:
        # 没有 frontmatter —— 创建
        title = os.path.basename(filepath).replace(".md", "")
        new_text = f"""---
type: problem
topic: {topic_list}
level: {level}
difficulty: medium
source: ""
status: unsolved
created: {today}
---

# {title}

{text}"""

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(new_text)


def sanitize_name(name):
    """清理文件夹名中的非法字符"""
    return re.sub(r'[<>:"/\\|?*]', "-", name).strip()


def process_files(source_dir, bank_dir):
    """
    扫描源目录下所有 .md 文件 → 分类 → 移动 → 更新 frontmatter
    """
    source = Path(source_dir)
    bank = Path(bank_dir)
    pending = bank / "📥-待整理"
    pending.mkdir(parents=True, exist_ok=True)

    # 确保目标子目录存在
    for topic, subtopics in TOPICS.items():
        topic_dir = bank / sanitize_name(topic)
        topic_dir.mkdir(parents=True, exist_ok=True)
        for subtopic in subtopics:
            if subtopic != "_default":
                (topic_dir / sanitize_name(subtopic)).mkdir(parents=True, exist_ok=True)

    # 统计
    stats = Counter()
    unclassified = []
    moved = []

    md_files = list(source.rglob("*.md"))
    total = len(md_files)
    print(f"📂 找到 {total} 个 .md 文件\n")

    for i, filepath in enumerate(md_files, 1):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception as e:
            print(f"  ⚠️ 无法读取 {filepath.name}: {e}")
            stats["read_error"] += 1
            continue

        # 提取正文（去掉 frontmatter）
        if text.startswith("---"):
            end = text.find("---", 3)
            content = text[end + 3:] if end != -1 else text
        else:
            content = text

        filename = filepath.name

        # 检测等级
        level = detect_level(filepath, filename, content)

        # 关键词分类
        candidates = classify_content(content)

        if not candidates or candidates[0][2] < 2:
            # 无法分类
            dest = pending / filename
            shutil.copy2(filepath, dest)
            update_frontmatter(dest, [], "高考")
            unclassified.append(str(filepath))
            stats["unclassified"] += 1
            if i % 50 == 0:
                print(f"  [{i}/{total}] 处理中...")
            continue

        # 取最佳匹配
        topic, subtopic, score, matched = candidates[0]

        # 如果最佳匹配得分太低，或前两名得分太接近 → 待整理
        if score < 3:
            dest = pending / filename
            shutil.copy2(filepath, dest)
            update_frontmatter(dest, [], level)
            unclassified.append(f"{filepath} (低分: topic={topic}, score={score})")
            stats["low_confidence"] += 1
            continue

        if len(candidates) > 1 and candidates[1][2] > score * 0.7:
            # 两个候选得分太接近 → 可能是综合卷
            dest = pending / filename
            shutil.copy2(filepath, dest)
            update_frontmatter(dest, [], level)
            unclassified.append(
                f"{filepath} (歧义: {topic} vs {candidates[1][0]})"
            )
            stats["ambiguous"] += 1
            continue

        # 确定目标目录
        if subtopic:
            dest_dir = bank / sanitize_name(topic) / sanitize_name(subtopic)
        else:
            dest_dir = bank / sanitize_name(topic)

        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / filename

        # 处理重名
        if dest.exists():
            stem, ext = os.path.splitext(filename)
            dest = dest_dir / f"{stem}_(1){ext}"

        # 复制（保留原文件，以后统一清理）
        shutil.copy2(filepath, dest)

        # 更新 frontmatter
        topic_list = [topic]
        if subtopic:
            topic_list.append(subtopic)
        update_frontmatter(dest, topic_list, level)

        moved.append(f"{dest.relative_to(bank)}  ← {filepath.name}  [{level}]  {', '.join(matched[:5])}")
        stats["classified"] += 1

        if i % 50 == 0:
            print(f"  [{i}/{total}] 已分类 {stats['classified']} ...")

    # ════════════════
    # 输出报告
    # ════════════════
    print(f"\n{'='*60}")
    print(f"📊 分类报告")
    print(f"{'='*60}")
    print(f"  总文件数:       {total}")
    print(f"  ✅ 已分类:      {stats['classified']}")
    print(f"  ❓ 待人工整理:  {stats['unclassified'] + stats['low_confidence'] + stats['ambiguous']}")
    print(f"     - 无匹配:    {stats['unclassified']}")
    print(f"     - 低置信度:  {stats['low_confidence']}")
    print(f"     - 歧义:      {stats['ambiguous']}")
    print(f"  ⚠️ 读取失败:    {stats['read_error']}")

    # 按知识点统计
    print(f"\n📈 各知识点分布:")
    topic_count = Counter()
    for entry in moved:
        top_topic = str(entry).split("/")[0]
        topic_count[top_topic] += 1
    for t, c in topic_count.most_common():
        print(f"  {t}: {c}")

    # 待整理清单
    if unclassified:
        print(f"\n📥 待人工整理 ({len(unclassified)} 个):")
        for item in unclassified[:30]:
            print(f"  → {item}")
        if len(unclassified) > 30:
            print(f"  ... 还有 {len(unclassified) - 30} 个")

    print(f"\n✅ 完成。已分类文件在: {bank}")
    print(f"   待处理文件在: {pending}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("用法: python classify.py <源目录> <题库目录>")
        print("示例: python classify.py ./收件箱 ./📚-题库")
        sys.exit(1)

    process_files(sys.argv[1], sys.argv[2])
