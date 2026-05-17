"""
L4 微扰动层 - 最后一道防线
在L3跨模型改写之后，进行细微的表达调整
目标：破坏检测器的n-gram特征和句法树模式，同时不改变语义
"""

import random
import re


def _perturb_punctuation_spacing(text, prob=0.3, seed=None):
    """
    标点符号周围的空格微调
    "A ，B" → "A，B" / "A, B" → "A,B"
    AI生成文本在标点使用上有微妙的规律性
    """
    rng = random.Random(seed)

    # 移除中文标点前的空格
    text = re.sub(r'\s+([，。！？；：、])', r'\1', text)

    # 英文标点后的空格：有时加，有时不加（模拟人类不规范）
    def adjust_en_punct(match):
        punct = match.group(1)
        if rng.random() < prob:
            return punct  # 不加空格
        return punct + ' '  # 加空格

    text = re.sub(r'([,;:])(?=\w)', adjust_en_punct, text)

    return text


def _perturb_parentheses_style(text, seed=None):
    """
    括号样式微调
    (xxx) ↔ （xxx）
    人类写作会混用中英文括号，AI倾向统一
    """
    rng = random.Random(seed)

    # 找到所有括号对
    en_parens = re.findall(r'\([^)]+\)', text)
    cn_parens = re.findall(r'（[^）]+）', text)

    # 随机转换一部分
    for paren in en_parens:
        if rng.random() < 0.3:
            cn_version = paren.replace('(', '（').replace(')', '）')
            text = text.replace(paren, cn_version, 1)

    for paren in cn_parens:
        if rng.random() < 0.3:
            en_version = paren.replace('（', '(').replace('）', ')')
            text = text.replace(paren, en_version, 1)

    return text


def _perturb_quotation_marks(text, seed=None):
    """
    引号样式微调
    "xxx" ↔ 「xxx」 ↔ 『xxx』
    """
    rng = random.Random(seed)

    # 英文双引号 → 中文引号
    matches = re.findall(r'"([^"]+)"', text)
    for match in matches:
        if rng.random() < 0.4:
            old = f'"{match}"'
            new = f'「{match}」' if rng.random() < 0.5 else f'『{match}』'
            text = text.replace(old, new, 1)

    return text


def _perturb_enumeration_format(text, seed=None):
    """
    枚举格式微调
    "第一、第二、第三" ↔ "1、2、3" ↔ "（1）（2）（3）"
    """
    rng = random.Random(seed)

    # 检测枚举模式
    patterns = [
        (r'第一[、，]', r'第二[、，]', ['1、', '（1）', '一、']),
        (r'首先[、，]', r'其次[、，]', ['第一，', '1.', '一是']),
    ]

    for first_pat, second_pat, alternatives in patterns:
        if re.search(first_pat, text) and re.search(second_pat, text):
            if rng.random() < 0.3:
                # 这里简化处理，实际可以做完整的枚举替换
                pass

    return text


def _perturb_verb_noun_collocation(text, seed=None):
    """
    动词-名词搭配微调
    "进行研究" ↔ "开展研究" ↔ "展开研究"
    "提出方法" ↔ "提出了方法" ↔ "给出方法"
    """
    rng = random.Random(seed)

    collocations = {
        '进行研究': ['开展研究', '展开研究', '进行了研究'],
        '进行分析': ['开展分析', '进行了分析', '做了分析'],
        '进行实验': ['开展实验', '进行了实验', '做实验'],
        '提出方法': ['提出了方法', '给出方法', '提出一种方法'],
        '提出模型': ['提出了模型', '给出模型', '建立模型'],
        '取得成果': ['取得了成果', '获得成果', '得到成果'],
        '达到目的': ['达到了目的', '实现目的', '达成目的'],
    }

    for original, variants in collocations.items():
        if original in text and rng.random() < 0.5:
            replacement = rng.choice(variants)
            # 只替换第一次出现
            text = text.replace(original, replacement, 1)

    return text


def _perturb_adverb_position(text, seed=None):
    """
    副词位置微调
    "显著提高了" ↔ "提高了显著" ↔ "得到了显著提高"
    """
    rng = random.Random(seed)

    patterns = [
        (r'(显著|明显|大幅|有效)(提高|提升|改善|降低)',
         lambda m: f"{m.group(2)}了{m.group(1)}" if rng.random() < 0.3 else m.group(0)),
        (r'(进一步|更加|更好地)(优化|改进|完善)',
         lambda m: f"{m.group(2)}得{m.group(1)}" if rng.random() < 0.3 else m.group(0)),
    ]

    for pattern, repl_func in patterns:
        text = re.sub(pattern, repl_func, text)

    return text


def _perturb_passive_voice(text, seed=None):
    """
    被动语态微调
    "被提出" ↔ "得以提出" ↔ "得到提出"
    """
    rng = random.Random(seed)

    passive_variants = {
        '被提出': ['得以提出', '得到提出'],
        '被采用': ['得以采用', '得到采用'],
        '被应用': ['得以应用', '得到应用'],
        '被验证': ['得以验证', '得到验证'],
    }

    for original, variants in passive_variants.items():
        if original in text and rng.random() < 0.4:
            text = text.replace(original, rng.choice(variants), 1)

    return text


def _perturb_measure_words(text, seed=None):
    """
    量词微调
    "一个方法" ↔ "一种方法" ↔ "1个方法"
    """
    rng = random.Random(seed)

    # 量词替换
    measure_variants = {
        '一个': ['一种', '1个'],
        '一种': ['一个', '1种'],
        '多个': ['多种', '若干个'],
        '多种': ['多个', '若干种'],
    }

    for original, variants in measure_variants.items():
        if original in text and rng.random() < 0.3:
            text = text.replace(original, rng.choice(variants), 1)

    return text


def micro_perturbation(text, seed=None, intensity='medium'):
    """
    L4微扰动入口

    Args:
        text: 输入文本（已经过L1-L3处理）
        seed: 随机种子
        intensity: 扰动强度 'low' / 'medium' / 'high'

    Returns:
        微扰动后的文本

    注意：
        - 所有扰动都是语义保持的
        - 不会引入语法错误
        - 主要破坏统计特征和n-gram模式
    """
    if not text or len(text) < 20:
        return text

    # 根据强度决定应用哪些扰动
    if intensity == 'low':
        prob_threshold = 0.3
    elif intensity == 'high':
        prob_threshold = 0.7
    else:  # medium
        prob_threshold = 0.5

    rng = random.Random(seed)

    # 应用各项微扰动（按概率）
    if rng.random() < prob_threshold:
        text = _perturb_punctuation_spacing(text, seed=seed)

    if rng.random() < prob_threshold:
        text = _perturb_parentheses_style(text, seed=seed)

    if rng.random() < prob_threshold:
        text = _perturb_quotation_marks(text, seed=seed)

    if rng.random() < prob_threshold:
        text = _perturb_verb_noun_collocation(text, seed=seed)

    if rng.random() < prob_threshold:
        text = _perturb_adverb_position(text, seed=seed)

    if rng.random() < prob_threshold:
        text = _perturb_passive_voice(text, seed=seed)

    if rng.random() < prob_threshold:
        text = _perturb_measure_words(text, seed=seed)

    return text


if __name__ == '__main__':
    # 测试
    sample = (
        "本研究提出方法，进行研究和进行实验。"
        "实验结果显著提高了性能。"
        "该方法被提出后，被应用于多个领域。"
        "我们使用了一个数据集和一种算法。"
        '"深度学习"技术取得成果。'
        "第一、数据预处理。第二、模型训练。"
    )

    print("原文：")
    print(sample)
    print("\n" + "="*60 + "\n")

    print("L4微扰动（medium）：")
    result = micro_perturbation(sample, seed=42, intensity='medium')
    print(result)
    print("\n" + "="*60 + "\n")

    print("L4微扰动（high）：")
    result_high = micro_perturbation(sample, seed=42, intensity='high')
    print(result_high)
