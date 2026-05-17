"""
增强版本地风格注入（L2+）
在原有基础上新增多个统计特征扰动，零API成本
"""

import random
import re
from human_style_injector import AI_CLICHE_REPLACEMENTS


# 标点符号多样化映射
PUNCTUATION_VARIANTS = {
    '，': ['，', '、'],  # 偶尔用顿号
    '。': ['。', '；'],  # 偶尔用分号（连接紧密的句子）
}

# 数字表达多样化
def _diversify_numbers(text, prob=0.4, seed=None):
    """
    数字表达多样化：3个 ↔ 三个
    AI倾向统一格式，人类会混用
    """
    rng = random.Random(seed)

    # 中文数字映射
    num_map = {'0': '零', '1': '一', '2': '二', '3': '三', '4': '四',
               '5': '五', '6': '六', '7': '七', '8': '八', '9': '九', '10': '十'}

    def replace_num(match):
        num = match.group(1)
        unit = match.group(2)
        if rng.random() < prob and num in num_map:
            return num_map[num] + unit
        return match.group(0)

    # 匹配 "数字+量词" 模式
    text = re.sub(r'(\d+)(个|种|项|次|步|点|方面|阶段)', replace_num, text)
    return text


def _diversify_conjunctions(text, seed=None):
    """
    连接词多样化：A和B → A与B / A以及B
    """
    rng = random.Random(seed)

    variants = {
        '和': ['和', '与', '以及', '及'],
        '或': ['或', '或者', '亦或'],
        '但': ['但', '但是', '可是', '不过'],
    }

    for original, alternatives in variants.items():
        if original not in text:
            continue

        def repl(_match):
            return rng.choice(alternatives)

        # 只替换部分出现（保持自然）
        occurrences = [m.start() for m in re.finditer(re.escape(original), text)]
        if len(occurrences) > 1:
            # 随机替换一半
            replace_indices = rng.sample(occurrences, len(occurrences) // 2)
            for idx in sorted(replace_indices, reverse=True):
                replacement = rng.choice(alternatives)
                text = text[:idx] + replacement + text[idx + len(original):]

    return text


def _add_optional_modifiers(text, prob=0.3, seed=None):
    """
    插入可选修饰语，增加表达自然度
    "提出了方法" → "提出了一种方法" / "提出了相应的方法"
    """
    rng = random.Random(seed)

    patterns = [
        # (匹配模式, 插入位置, 候选修饰语)
        (r'(提出了)([^一某相这])(方法|模型|算法|框架)', 1, ['一种', '相应的', '新的']),
        (r'(采用了)([^一某相这])(方法|技术|策略)', 1, ['一种', '相应的', '特定的']),
        (r'(进行了)([^详深全])(分析|研究|实验|测试)', 1, ['详细的', '深入的', '全面的']),
        (r'(取得了)([^显较良])(效果|成果|进展)', 1, ['显著的', '较好的', '良好的']),
    ]

    for pattern, insert_pos, modifiers in patterns:
        def repl(match):
            if rng.random() < prob:
                parts = list(match.groups())
                parts.insert(insert_pos, rng.choice(modifiers))
                return ''.join(parts)
            return match.group(0)

        text = re.sub(pattern, repl, text)

    return text


def _adjust_sentence_boundaries(text, seed=None):
    """
    调整句子边界，增加句长多样性
    "A。B" → "A，B" (合并短句)
    "A，B，C" → "A，B。C" (拆分长句)
    """
    rng = random.Random(seed)

    sentences = re.split(r'([。！？])', text)
    if len(sentences) < 3:
        return text

    result = []
    i = 0
    while i < len(sentences):
        if i + 3 < len(sentences):
            curr = sentences[i].strip()
            sep = sentences[i + 1] if i + 1 < len(sentences) else ''
            next_sent = sentences[i + 2].strip() if i + 2 < len(sentences) else ''

            # 如果当前句和下一句都很短（<30字），考虑合并
            if (sep == '。' and len(curr) < 30 and len(next_sent) < 30
                and rng.random() < 0.3):
                result.append(curr + '，' + next_sent)
                result.append(sentences[i + 3] if i + 3 < len(sentences) else '')
                i += 4
                continue

        result.append(sentences[i])
        i += 1

    return ''.join(result)


def _replace_ai_cliches_enhanced(text, prob=0.7, seed=None):
    """
    增强版AI高频词替换（从原版继承）
    """
    rng = random.Random(seed)
    for cliche, alternatives in AI_CLICHE_REPLACEMENTS.items():
        if cliche not in text:
            continue

        def repl(_match):
            if rng.random() < prob:
                return rng.choice(alternatives)
            return cliche

        text = re.sub(re.escape(cliche), repl, text)

    return text


def _adjust_burstiness_enhanced(text, seed=None):
    """
    增强版句长方差调整
    """
    rng = random.Random(seed)

    def split_sentences(txt):
        parts = re.split(r'([。！？；])', txt)
        sentences = []
        for i in range(0, len(parts) - 1, 2):
            s = parts[i].strip()
            sep = parts[i + 1] if i + 1 < len(parts) else ''
            if s:
                sentences.append(s + sep)
        if len(parts) % 2 == 1 and parts[-1].strip():
            sentences.append(parts[-1].strip())
        return sentences

    sentences = split_sentences(text)
    if len(sentences) < 4:
        return text

    lengths = [len(s) for s in sentences]

    # 计算整体方差
    mean_len = sum(lengths) / len(lengths)
    variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)

    # 如果方差过小（<100），说明句长过于均匀，需要调整
    if variance < 100:
        out = []
        i = 0
        while i < len(sentences):
            # 策略1：合并短句
            if i + 1 < len(sentences) and lengths[i] < 25 and lengths[i + 1] < 25:
                if rng.random() < 0.4:
                    merged = sentences[i].rstrip('。！？') + '，' + sentences[i + 1].lstrip()
                    out.append(merged)
                    i += 2
                    continue

            # 策略2：拆分长句（在逗号处）
            if lengths[i] > 60 and '，' in sentences[i]:
                parts = sentences[i].split('，', 1)
                if len(parts[0]) > 20 and len(parts[1]) > 20 and rng.random() < 0.3:
                    out.append(parts[0] + '。')
                    out.append(parts[1])
                    i += 1
                    continue

            out.append(sentences[i])
            i += 1

        return ''.join(out)

    return text


def inject_enhanced(text, seed=None, intensity='medium'):
    """
    增强版风格注入入口

    Args:
        text: 输入文本
        seed: 随机种子（传段落hash保证可复现）
        intensity: 强度 'low' / 'medium' / 'high'

    Returns:
        注入风格后的文本
    """
    if not text or len(text) < 30:
        return text

    # 根据强度调整各项概率
    if intensity == 'low':
        num_prob, mod_prob, cliche_prob = 0.2, 0.2, 0.5
    elif intensity == 'high':
        num_prob, mod_prob, cliche_prob = 0.6, 0.5, 0.8
    else:  # medium
        num_prob, mod_prob, cliche_prob = 0.4, 0.3, 0.7

    # 应用各项增强
    text = _replace_ai_cliches_enhanced(text, prob=cliche_prob, seed=seed)
    text = _diversify_numbers(text, prob=num_prob, seed=seed)
    text = _diversify_conjunctions(text, seed=seed)
    text = _add_optional_modifiers(text, prob=mod_prob, seed=seed)
    text = _adjust_burstiness_enhanced(text, seed=seed)
    text = _adjust_sentence_boundaries(text, seed=seed)

    return text


if __name__ == '__main__':
    # 测试
    sample = (
        "综上所述，本研究提出了方法。"
        "首先，采用了技术进行分析。其次，进行了实验验证。"
        "实验结果表明，该方法取得了效果。"
        "本研究使用了3个数据集和5种算法。"
        "此外，本文还分析了A和B的关系。然而，仍存在局限性。"
        "因此，未来工作可以进一步改进。"
    )

    print("原文：")
    print(sample)
    print("\n" + "="*60 + "\n")

    print("增强注入（medium）：")
    print(inject_enhanced(sample, seed=42, intensity='medium'))
    print("\n" + "="*60 + "\n")

    print("增强注入（high）：")
    print(inject_enhanced(sample, seed=42, intensity='high'))
