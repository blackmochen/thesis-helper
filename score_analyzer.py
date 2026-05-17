"""
降重率 & AIGC率 估算模块

降重率：基于字符级 5-gram 相似度，模拟万方/维普滑动窗口查重算法。
AIGC率：综合 AI 连接词密度、句长方差（burstiness）、词汇多样性、平均句长，
        模拟万方 AIGC / 维普 AIGC 分类器的主要判别维度。
"""

import re
import math
from collections import Counter


# 万方/维普 AIGC 检测重点特征：AI 高频连接词
AI_CONNECTORS = [
    '综上所述', '总而言之', '由此可见', '不难发现', '值得注意的是',
    '需要指出的是', '与此同时', '在此基础上', '进一步地', '更重要的是',
    '不仅如此', '除此之外', '值得一提的是', '有必要指出', '可以看出',
    '显而易见', '毋庸置疑', '不可否认', '总的来说', '从整体来看',
    '此外', '另外', '进而', '从而', '因此', '所以', '然而',
    '首先', '其次', '再次', '最后', '综上', '总之',
    '一方面', '另一方面',
]

# 万方查重：5-gram 滑动窗口（中文按字符）
NGRAM_SIZE = 5


# ─── 基础特征函数 ──────────────────────────────────────────────────────────────

def _clean(text):
    """去除多余空白"""
    return re.sub(r'\s+', '', text)


def _split_sentences(text):
    """按中英文句末标点切句"""
    parts = re.split(r'[。！？.!?]+', text)
    return [s.strip() for s in parts if len(s.strip()) > 2]


def _ngrams(text, n):
    t = _clean(text)
    return Counter(t[i:i+n] for i in range(len(t) - n + 1))


def ngram_similarity(text1, text2, n=NGRAM_SIZE):
    """
    字符级 n-gram Jaccard 相似度（0~1）。
    万方/维普均采用类似的滑动窗口字符匹配，5-gram 是常用粒度。
    """
    ng1 = _ngrams(text1, n)
    ng2 = _ngrams(text2, n)
    if not ng1 or not ng2:
        return 0.0
    intersection = sum((ng1 & ng2).values())
    union = sum((ng1 | ng2).values())
    return intersection / union if union > 0 else 0.0


def sentence_burstiness(text):
    """
    句长标准差（burstiness）。
    人类写作句长波动大（>10），AI 写作句长均匀（<6）。
    维普 AIGC 将此作为核心特征之一。
    """
    sentences = _split_sentences(text)
    if len(sentences) < 3:
        return 0.0
    lengths = [len(s) for s in sentences]
    mean = sum(lengths) / len(lengths)
    variance = sum((l - mean) ** 2 for l in lengths) / len(lengths)
    return math.sqrt(variance)


def connector_density(text):
    """
    AI 连接词密度（每百字出现次数）。
    万方 AIGC 将连接词过密作为强信号。
    """
    if not text:
        return 0.0
    count = sum(text.count(w) for w in AI_CONNECTORS)
    return count / (len(text) / 100)


def vocabulary_diversity(text):
    """
    字符级词汇多样性 TTR（唯一汉字数 / 总汉字数）。
    AI 文本 TTR 偏低（重复用词多）。
    """
    chars = re.findall(r'[一-鿿]', text)
    if not chars:
        return 0.0
    return len(set(chars)) / len(chars)


def avg_sentence_length(text):
    """平均句长。AI 倾向于写更长、更均匀的句子（通常 >25 字）。"""
    sentences = _split_sentences(text)
    if not sentences:
        return 0.0
    return sum(len(s) for s in sentences) / len(sentences)


# ─── 综合评分 ──────────────────────────────────────────────────────────────────

def estimate_ai_score(text):
    """
    估算文本 AIGC 概率（0~100，越高越像 AI 生成）。

    权重设计参考万方 AIGC / 维普 AIGC 公开的判别维度：
      - AI 连接词密度   40分（最强信号）
      - 句长方差不足    30分（burstiness 缺失）
      - 词汇多样性不足  15分
      - 平均句长过长    15分
    """
    if not text or len(text) < 30:
        return 50.0

    cd = connector_density(text)
    bursty = sentence_burstiness(text)
    vd = vocabulary_diversity(text)
    al = avg_sentence_length(text)

    # 连接词密度：每百字 >0.5 次开始扣分，满分 40
    connector_score = min(cd / 0.5 * 40, 40)

    # 句长方差：标准差 <8 认为偏 AI，满分 30
    variance_score = max(0.0, (8.0 - bursty) / 8.0 * 30)

    # 词汇多样性：TTR <0.55 认为偏 AI，满分 15
    diversity_score = max(0.0, (0.55 - vd) / 0.55 * 15)

    # 平均句长：>20 字开始加分，>40 字满分 15
    length_score = min(max(0.0, (al - 20) / 20 * 15), 15)

    total = connector_score + variance_score + diversity_score + length_score
    return round(min(max(total, 5.0), 95.0), 1)


# ─── 批量分析 ──────────────────────────────────────────────────────────────────

def analyze_batch(original_texts, rewritten_texts):
    """
    对改写前后的段落列表做整体分析。

    返回 dict：
      similarity      改写后与原文的字符 5-gram 相似度（%）
      reduction       估算降重率 = 100 - similarity（%）
      orig_ai_score   原文 AIGC 估算得分（0~100）
      new_ai_score    改写后 AIGC 估算得分（0~100）
      ai_reduction    AIGC 得分降低幅度
      detail          各特征的前后对比
    """
    if not original_texts or not rewritten_texts:
        return None

    orig = ''.join(original_texts)
    new = ''.join(rewritten_texts)

    similarity = round(ngram_similarity(orig, new) * 100, 1)
    orig_ai = estimate_ai_score(orig)
    new_ai = estimate_ai_score(new)

    return {
        'similarity': similarity,
        'reduction': round(100 - similarity, 1),
        'orig_ai_score': orig_ai,
        'new_ai_score': new_ai,
        'ai_reduction': round(orig_ai - new_ai, 1),
        'detail': {
            'orig_connector_density': round(connector_density(orig), 2),
            'new_connector_density':  round(connector_density(new), 2),
            'orig_burstiness': round(sentence_burstiness(orig), 1),
            'new_burstiness':  round(sentence_burstiness(new), 1),
            'orig_vocab_diversity': round(vocabulary_diversity(orig), 3),
            'new_vocab_diversity':  round(vocabulary_diversity(new), 3),
            'orig_avg_sent_len': round(avg_sentence_length(orig), 1),
            'new_avg_sent_len':  round(avg_sentence_length(new), 1),
        }
    }


def print_score_report(result):
    """在终端打印评分报告"""
    if not result:
        return

    r = result
    d = result['detail']

    def bar(score, width=20):
        filled = int(score / 100 * width)
        return '█' * filled + '░' * (width - filled)

    def trend(before, after, lower_is_better=True):
        if lower_is_better:
            return '↓ 好' if after < before else ('↑ 差' if after > before else '→ 持平')
        else:
            return '↑ 好' if after > before else ('↓ 差' if after < before else '→ 持平')

    print()
    print("=" * 60)
    print("  改写效果评估报告（估算值，仅供参考）")
    print("=" * 60)

    # 降重率
    print(f"\n  【降重率估算】（参考万方/维普 5-gram 查重逻辑）")
    print(f"  改写后与原文相似度：{r['similarity']}%  {bar(r['similarity'])}")
    print(f"  估算降重幅度：      {r['reduction']}%  {bar(r['reduction'])}")
    if r['reduction'] >= 40:
        print(f"  评级：★★★ 降重效果显著")
    elif r['reduction'] >= 20:
        print(f"  评级：★★☆ 降重效果良好")
    else:
        print(f"  评级：★☆☆ 降重效果一般，建议提高改写强度")

    # AIGC率
    print(f"\n  【AIGC率估算】（参考万方AIGC/维普AIGC检测逻辑）")
    print(f"  原文  AIGC得分：{r['orig_ai_score']:5.1f}  {bar(r['orig_ai_score'])}")
    print(f"  改写后AIGC得分：{r['new_ai_score']:5.1f}  {bar(r['new_ai_score'])}  {trend(r['orig_ai_score'], r['new_ai_score'])}")
    if r['new_ai_score'] < 30:
        print(f"  评级：★★★ AIGC特征极低，接近人类写作")
    elif r['new_ai_score'] < 50:
        print(f"  评级：★★☆ AIGC特征较低，通过概率较高")
    elif r['new_ai_score'] < 70:
        print(f"  评级：★☆☆ AIGC特征中等，建议再次改写")
    else:
        print(f"  评级：☆☆☆ AIGC特征偏高，建议手动修改")

    # 特征明细
    print(f"\n  【特征明细】")
    print(f"  {'特征':<16} {'改写前':>8} {'改写后':>8}  趋势")
    print(f"  {'-'*44}")
    print(f"  {'AI连接词密度(/百字)':<14} {d['orig_connector_density']:>8.2f} {d['new_connector_density']:>8.2f}  {trend(d['orig_connector_density'], d['new_connector_density'])}")
    print(f"  {'句长方差(burstiness)':<14} {d['orig_burstiness']:>8.1f} {d['new_burstiness']:>8.1f}  {trend(d['orig_burstiness'], d['new_burstiness'], lower_is_better=False)}")
    print(f"  {'词汇多样性(TTR)':<16} {d['orig_vocab_diversity']:>8.3f} {d['new_vocab_diversity']:>8.3f}  {trend(d['orig_vocab_diversity'], d['new_vocab_diversity'], lower_is_better=False)}")
    print(f"  {'平均句长(字)':<17} {d['orig_avg_sent_len']:>8.1f} {d['new_avg_sent_len']:>8.1f}  {trend(d['orig_avg_sent_len'], d['new_avg_sent_len'])}")

    print(f"\n  ⚠ 以上为本地估算，实际查重/AIGC结果以平台为准")
    print("=" * 60 + "\n")
