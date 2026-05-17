"""
段落区段识别 - 决定哪些段落不应被改写

规则：只改写"绪论"到"结论"之间的内容（含绪论和结论章节本身）。
绪论之前（封面、摘要、目录等）和结论之后（参考文献、致谢、附录等）一律跳过。
"""

import re


# 绪论标题的常见写法
INTRO_HEADINGS = [
    '绪论', '绪言', '前言', '引言', 'introduction',
    '第一章', '1引言', '1绪论', '1前言',
]

# 结论标题的常见写法（结论章节本身可以改写，结论之后不改写）
CONCLUSION_HEADINGS = [
    '结论', '结语', '总结', '结束语', '全文总结',
    'conclusion', 'conclusions', 'summary',
    '总结与展望', '结论与展望', '结论与建议',
]

# 结论之后不改写的章节
POST_CONCLUSION_HEADINGS = [
    '参考文献', '參考文獻', 'references', 'reference', '引用文献',
    '致谢', '致謝', '感谢', '鸣谢', 'acknowledgment', 'acknowledgments',
    '附录', '附錄', 'appendix',
]

# 无论位置在哪里，绝对不能改写的章节（封面类、声明类）
ALWAYS_PROTECT_HEADINGS = [
    '授权书', '授权声明', '使用授权书', '学位论文使用授权',
    '声明书', '诚信声明', '原创性声明', '学术诚信声明', '独创性声明',
    '本科毕业设计', '本科毕业论文', '毕业设计', '毕业论文',
    '封面', '题目', '摘要', 'abstract', '目录', 'contents',
    '关键词', 'keywords',
]


def _normalize(s):
    """去掉空白、标点、数字编号，便于匹配"""
    s = s.strip().lower()
    s = re.sub(r'^[0-9零一二三四五六七八九十百]+[\.\、\s]*', '', s)
    s = re.sub(r'^第[0-9零一二三四五六七八九十]+[章节篇]\s*', '', s)
    s = re.sub(r'[\s\.\:：。，,、\-—_]+', '', s)
    return s


def _is_heading_of(text, candidates, max_len=20):
    if not text or len(text.strip()) > max_len:
        return False
    norm = _normalize(text)
    return any(norm == c or norm.startswith(c) for c in candidates)


def is_intro_heading(text):
    return _is_heading_of(text, INTRO_HEADINGS)


def is_conclusion_heading(text):
    return _is_heading_of(text, CONCLUSION_HEADINGS)


def is_post_conclusion_heading(text):
    return _is_heading_of(text, POST_CONCLUSION_HEADINGS)


def is_always_protected(text):
    """授权书、声明书、封面等，无论位置绝对不改写"""
    return _is_heading_of(text, ALWAYS_PROTECT_HEADINGS, max_len=30)


# 代码块识别：常见编程语言关键字 / 符号特征
_CODE_KEYWORDS = re.compile(
    r'\b(public|private|protected|class|void|return|import|package|static|final'
    r'|if|else|for|while|try|catch|throw|new|this|super|interface|extends|implements'
    r'|def|lambda|async|await|yield|from|with|pass|raise'
    r'|function|const|let|var|typeof|instanceof|=>|===|!=='
    r'|SELECT|INSERT|UPDATE|DELETE|FROM|WHERE|JOIN|CREATE|DROP|ALTER)\b'
)
_CODE_SYMBOLS = re.compile(r'[{};]\s*$|^\s*[{}();]|@\w+\(|::\w+|\bApiResponse\b|\bMapper\b')


def is_code_block(text):
    """
    判断段落是否为代码片段，代码段落不应被改写。
    判断依据：
    1. 包含编程关键字密度较高（每50字超过2个）
    2. 包含典型代码符号（行尾分号/大括号、注解、泛型等）
    3. 缩进特征（大量空格开头）
    """
    if not text or len(text.strip()) < 5:
        return False

    # 缩进特征：超过40%的行以4个以上空格开头
    lines = text.split('\n')
    if len(lines) >= 2:
        indented = sum(1 for l in lines if l.startswith('    ') or l.startswith('\t'))
        if indented / len(lines) > 0.4:
            return True

    # 代码符号特征
    if _CODE_SYMBOLS.search(text):
        return True

    # 关键字密度：每50字超过2个关键字
    keywords_found = len(_CODE_KEYWORDS.findall(text))
    density = keywords_found / (len(text) / 50) if len(text) >= 50 else keywords_found
    if density >= 2:
        return True

    return False


def mark_skip_sections(paragraphs):
    """
    只保留绪论到结论（含）之间的段落，其余全部跳过。
    授权书、声明书、封面等无论位置绝对跳过。

    返回：应跳过的段落 index 集合。
    """
    # 找绪论起始位置
    intro_idx = None
    for p in paragraphs:
        if is_intro_heading(p.get('text', '')):
            intro_idx = p['index']
            break

    # 找结论之后第一个后续章节的位置
    conclusion_end_idx = None
    in_conclusion = False
    for p in paragraphs:
        text = p.get('text', '')
        if is_conclusion_heading(text):
            in_conclusion = True
            continue
        if in_conclusion and is_post_conclusion_heading(text):
            conclusion_end_idx = p['index']
            break

    # 如果没找到绪论，全部跳过（保守策略）
    if intro_idx is None:
        print("  ⚠ 未找到绪论标题，所有段落将跳过改写。请检查论文标题格式。")
        return {p['index'] for p in paragraphs}

    skip = set()
    for p in paragraphs:
        idx = p['index']
        text = p.get('text', '')
        # 绝对保护：授权书、声明书、封面等所在段落及其后续段落（直到下一章节）
        if is_always_protected(text):
            skip.add(idx)
            continue
        # 绪论之前：跳过
        if idx < intro_idx:
            skip.add(idx)
        # 结论之后（找到了明确的后续章节）：跳过
        elif conclusion_end_idx is not None and idx >= conclusion_end_idx:
            skip.add(idx)

    return skip


if __name__ == '__main__':
    intro_samples = [
        ('绪论', True), ('第一章 绪论', True), ('引言', True),
        ('introduction', True), ('摘要', False), ('目录', False),
    ]
    conclusion_samples = [
        ('结论', True), ('总结', True), ('结语', True),
        ('conclusions', True), ('参考文献', False),
    ]
    post_samples = [
        ('参考文献', True), ('致谢', True), ('附录A', True),
        ('结论', False), ('第三章', False),
    ]
    print("=== 绪论识别 ===")
    for text, expected in intro_samples:
        got = is_intro_heading(text)
        print(f"{'✓' if got == expected else '✗'} {text!r:30} -> {got}")
    print("=== 结论识别 ===")
    for text, expected in conclusion_samples:
        got = is_conclusion_heading(text)
        print(f"{'✓' if got == expected else '✗'} {text!r:30} -> {got}")
    print("=== 结论后章节识别 ===")
    for text, expected in post_samples:
        got = is_post_conclusion_heading(text)
        print(f"{'✓' if got == expected else '✗'} {text!r:30} -> {got}")
