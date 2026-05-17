"""
Claude API 集成模块
使用 Claude 进行智能文本改写，支持字数控制
"""

import anthropic


class ClaudeRewriter:
    def __init__(self, api_key, model="claude-sonnet-4-6", base_url=None):
        if base_url:
            self.client = anthropic.Anthropic(api_key=api_key, base_url=base_url)
        else:
            self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    def _call(self, prompt, max_tokens=2000):
        """统一的 API 调用"""
        try:
            msg = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}]
            )
            return msg.content[0].text.strip()
        except Exception as e:
            print(f"\n⚠ Claude API 调用失败: {e}")
            return None

    def rewrite_combined(self, text, target_ratio=1.0, tolerance=0.10):
        """
        一次性完成：降重 + 降AIGC率
        target_ratio: 目标字数比例（1.0=保持原字数，1.2=比原文多20%，0.8=少20%）
        tolerance: 允许的字数误差（默认±10%）
        """
        original_len = len(text)
        target_len = int(original_len * target_ratio)
        min_len = int(target_len * (1 - tolerance))
        max_len = int(target_len * (1 + tolerance))

        prompt = f"""请改写以下学术论文段落，同时达到以下目标：

【改写目标】
1. 降低重复率：大幅改变句式结构、词汇选择、表达方式
2. 降低AIGC检测率：使语言更像人类自然写作，避免机械化表达
3. 保持原意和专业术语准确性
4. 保持学术写作风格

【字数要求 - 非常重要】
- 原文字数：{original_len} 字
- 目标字数：{target_len} 字（允许范围 {min_len}~{max_len} 字）
- **必须严格控制在此范围内，这是硬性要求**
- 如果内容不够，适当展开细节；如果超出，精简冗余表达

【改写策略】
- 改变句式：主动被动互换、长短句重组、语序调整
- 替换表达：用不同的词汇或短语表达相同意思（专业术语除外）
- 增加自然性：适当使用过渡词、连接词，避免过于工整
- 句子长度多样化：不要所有句子都一样长
- 保留关键信息：数据、术语、引用、人名地名不变

【原文】
{text}

【要求】
直接输出改写后的文本，不要任何解释、标记或说明。字数必须在 {min_len}~{max_len} 字之间。"""

        result = self._call(prompt, max_tokens=max(2000, int(original_len * 3)))
        if result is None:
            return text

        # 字数检查与二次调整
        result_len = len(result)
        deviation = abs(result_len - target_len) / target_len

        # 如果偏离超过15%，强制二次调整
        if deviation > 0.15:
            if result_len < min_len:
                adjust_prompt = f"""下面的文本字数不足，需要扩充到目标字数。

目标字数：{target_len} 字（允许范围 {min_len}~{max_len} 字）
当前字数：{result_len} 字（不足 {target_len - result_len} 字）

请在保持原意的基础上，通过以下方式扩充：
- 适当展开细节描述
- 补充必要的过渡和说明
- 不要重复已有内容，不要添加无关信息

原文本：
{result}

要求：直接输出扩充后的文本，字数必须达到 {min_len}~{max_len} 字。"""
            else:
                adjust_prompt = f"""下面的文本字数超标，需要精简到目标字数。

目标字数：{target_len} 字（允许范围 {min_len}~{max_len} 字）
当前字数：{result_len} 字（超出 {result_len - target_len} 字）

请在保持核心意思的基础上，通过以下方式精简：
- 删除冗余表达和重复内容
- 合并相似句子
- 保留关键信息和专业术语

原文本：
{result}

要求：直接输出精简后的文本，字数必须在 {min_len}~{max_len} 字之间。"""

            adjusted = self._call(adjust_prompt, max_tokens=max(2000, int(original_len * 3)))
            if adjusted and len(adjusted) >= min_len * 0.85 and len(adjusted) <= max_len * 1.15:
                result = adjusted

        return result

    def rewrite_for_originality(self, text, context=""):
        """仅降重"""
        prompt = f"""请对以下学术论文段落进行改写，降低重复率：
1. 保持原意和专业术语准确性
2. 大幅改变句式结构和表达方式
3. 使用同义词替换（专业术语除外）
4. 确保改写后的文本通顺自然

原文：
{text}

直接输出改写后的文本，不要任何解释。"""
        result = self._call(prompt)
        return result if result else text

    def rewrite_for_human_like(self, text):
        """仅降AI率"""
        prompt = f"""请对以下文本进行改写，使其更像人类自然写作：
1. 增加表达多样性
2. 调整句子长度，避免过于规整
3. 添加适当过渡词
4. 保持学术严谨，但语言更自然

原文：
{text}

直接输出改写后的文本，不要任何解释。"""
        result = self._call(prompt)
        return result if result else text

    def rewrite_paragraph(self, text, mode="combined", target_ratio=1.0):
        """
        统一接口
        mode: combined(降重+降AI率，推荐) / originality(仅降重) / human_like(仅降AI率)
        target_ratio: 字数比例
        """
        if mode == "combined":
            return self.rewrite_combined(text, target_ratio)
        elif mode == "originality":
            return self.rewrite_for_originality(text)
        elif mode == "human_like":
            return self.rewrite_for_human_like(text)
        return text
