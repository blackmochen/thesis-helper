"""
本地风格注入（L2 加强）— 保守版

零 API 成本，针对 AIGC 检测器最常用的两个统计特征做扰动：
1. burstiness（句长方差）：AI 文本句长偏均匀，人类方差大
2. AI 高频连接词：'综上所述/此外/然而/总的来说' 是检测器的红旗词

保守策略：
- 不胡乱插入口语词（避免影响学术性）
- 只替换被检测器盯上的高频连接词为更自然的同义表达
- 只在句长过于均匀时做合并/拆分调整
"""

import random
import re


# AI 高频连接词 → 更自然的替换候选（保持学术性）
AI_CLICHE_REPLACEMENTS = {
    "综上所述": ["总体来看", "归纳起来", "由此可见", "整体而言"],
    "总而言之": ["概括地说", "总体来看", "综合来看"],
    "总的来说": ["整体来看", "概括而言", "从总体上看"],
    "首先": ["第一", "一方面", "起初"],
    "其次": ["第二", "另一方面", "接下来"],
    "再次": ["第三", "进一步"],
    "最后": ["最终", "末了"],
    "此外": ["另外", "除此之外", "与此同时"],
    "然而": ["不过", "但是", "可是"],
    "因此": ["所以", "于是", "故而"],
    "由此": ["因而", "据此"],
    "值得注意的是": ["需要指出的是", "应当注意", "值得一提的是"],
    "不仅如此": ["不只是这样", "除此而外"],
    "众所周知": ["如前所述", "通常认为"],
    "在某种程度上": ["在一定程度上", "某种意义上"],
    "随着": ["伴随", "随同"],
}


def _split_sentences(text):
    """按中文标点切句，保留分隔符"""
    parts = re.split(r'([。！？；])', text)
    sentences = []
    for i in range(0, len(parts) - 1, 2):
        s = parts[i].strip()
        sep = parts[i + 1] if i + 1 < len(parts) else ''
        if s:
            sentences.append(s + sep)
    if len(parts) % 2 == 1 and parts[-1].strip():
        sentences.append(parts[-1].strip())
    return sentences


def _replace_ai_cliches(text, prob=0.6, seed=None):
    """
    替换 AI 高频连接词。
    prob: 每次命中后实际替换的概率（不全替，留一点自然感）
    """
    rng = random.Random(seed)
    for cliche, alternatives in AI_CLICHE_REPLACEMENTS.items():
        if cliche not in text:
            continue
        # 找到所有出现位置，按概率替换
        def repl(_match):
            if rng.random() < prob:
                return rng.choice(alternatives)
            return cliche
        text = re.sub(re.escape(cliche), repl, text)
    return text


def _adjust_burstiness(text, seed=None):
    """
    调整句长方差。保守策略：
    - 如果连续 3+ 句长度都很接近（方差小），尝试合并最后两句
    - 不主动拆分（避免破坏语义）
    """
    rng = random.Random(seed)
    sentences = _split_sentences(text)
    if len(sentences) < 4:
        return text

    lengths = [len(s) for s in sentences]
    # 计算相邻三句长度的标准差
    out = [sentences[0]]
    i = 1
    while i < len(sentences):
        if i >= 2:
            window = lengths[i - 2:i + 1]
            mean = sum(window) / 3
            # 三句都接近平均（差异 < 20%），且都不太长，合并最后两句
            if (mean < 60 and
                all(abs(l - mean) / mean < 0.2 for l in window) and
                rng.random() < 0.5):
                # 把上一句和当前句合并：用逗号替换上一句结尾的句号
                prev = out[-1]
                if prev and prev[-1] in '。！？':
                    out[-1] = prev[:-1] + '，' + sentences[i].lstrip()
                    i += 1
                    continue
        out.append(sentences[i])
        i += 1
    return ''.join(out)


def inject(text, seed=None):
    """
    保守风格注入入口。
    seed: 传段落 hash 进来可让结果可复现
    """
    if not text or len(text) < 30:
        return text

    text = _replace_ai_cliches(text, prob=0.6, seed=seed)
    text = _adjust_burstiness(text, seed=seed)
    return text


if __name__ == '__main__':
    # 简单自测
    sample = (
        "综上所述，本研究取得了显著的成果。"
        "首先，我们提出了新方法。其次，我们验证了效果。"
        "再次，我们做了对比实验。最后，我们分析了原因。"
        "此外，本研究还存在一些局限。然而，未来工作可以解决这些问题。"
        "因此，本文具有重要的理论意义和实践价值。"
    )
    print("原文：", sample)
    print()
    print("注入：", inject(sample, seed=42))
