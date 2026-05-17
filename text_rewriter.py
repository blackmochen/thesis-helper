"""
文本改写模块
实现降重和降AI率的核心逻辑
"""

import re
import random


class TextRewriter:
    def __init__(self):
        """初始化改写器"""
        # 同义词词典（示例，实际使用时可扩展）
        self.synonyms = {
            '研究': ['探究', '分析', '考察', '调查'],
            '方法': ['手段', '途径', '方式', '策略'],
            '系统': ['体系', '机制', '框架'],
            '分析': ['剖析', '解析', '研判'],
            '实现': ['完成', '达成', '落实'],
            '提出': ['提供', '给出', '阐述'],
            '通过': ['经由', '借助', '凭借'],
            '进行': ['开展', '实施', '执行'],
            '结果': ['成果', '结论', '产出'],
            '表明': ['显示', '说明', '证明'],
        }

        # 连接词库
        self.connectors = {
            'start': ['首先', '第一', '起初', '开始时'],
            'middle': ['其次', '接着', '随后', '进而', '然后'],
            'end': ['最后', '最终', '综上所述', '总之'],
            'transition': ['此外', '另外', '同时', '与此同时'],
        }

    def reduce_duplication(self, text, strength='medium'):
        """
        降重处理
        strength: low/medium/high
        """
        if strength == 'low':
            return self._synonym_replace(text, replace_ratio=0.2)
        elif strength == 'medium':
            text = self._synonym_replace(text, replace_ratio=0.4)
            return self._sentence_restructure(text)
        else:  # high
            text = self._synonym_replace(text, replace_ratio=0.6)
            text = self._sentence_restructure(text)
            return self._add_transitions(text)

    def reduce_ai_detection(self, text):
        """
        降AI率处理
        增加表达多样性，模拟人类写作习惯
        """
        # 1. 调整句子长度
        text = self._vary_sentence_length(text)

        # 2. 添加过渡词
        text = self._add_transitions(text)

        # 3. 增加口语化表达
        text = self._add_natural_expressions(text)

        return text

    def _synonym_replace(self, text, replace_ratio=0.3):
        """同义词替换"""
        words = list(text)
        result = []

        i = 0
        while i < len(text):
            replaced = False
            # 尝试匹配多字词
            for length in [4, 3, 2]:
                if i + length <= len(text):
                    word = text[i:i+length]
                    if word in self.synonyms and random.random() < replace_ratio:
                        result.append(random.choice(self.synonyms[word]))
                        i += length
                        replaced = True
                        break

            if not replaced:
                result.append(text[i])
                i += 1

        return ''.join(result)

    def _sentence_restructure(self, text):
        """句式重组"""
        # 简单的句式调整：主动被动转换等
        sentences = re.split(r'([。！？])', text)
        result = []

        for i in range(0, len(sentences)-1, 2):
            sentence = sentences[i]
            punct = sentences[i+1] if i+1 < len(sentences) else ''

            # 被动转主动示例
            if '被' in sentence and random.random() < 0.3:
                sentence = sentence.replace('被', '')

            result.append(sentence + punct)

        return ''.join(result)

    def _add_transitions(self, text):
        """添加过渡词"""
        sentences = re.split(r'([。！？])', text)
        result = []

        for i in range(0, len(sentences)-1, 2):
            sentence = sentences[i].strip()
            punct = sentences[i+1] if i+1 < len(sentences) else ''

            # 随机在句首添加过渡词
            if sentence and random.random() < 0.2:
                connector = random.choice(self.connectors['transition'])
                sentence = connector + '，' + sentence

            result.append(sentence + punct)

        return ''.join(result)

    def _vary_sentence_length(self, text):
        """调整句子长度，增加多样性"""
        sentences = re.split(r'([。！？])', text)
        result = []

        for i in range(0, len(sentences)-1, 2):
            sentence = sentences[i].strip()
            punct = sentences[i+1] if i+1 < len(sentences) else ''

            # 长句拆分
            if len(sentence) > 50 and '，' in sentence:
                parts = sentence.split('，', 1)
                if random.random() < 0.3:
                    result.append(parts[0] + '。')
                    result.append(parts[1] + punct)
                    continue

            result.append(sentence + punct)

        return ''.join(result)

    def _add_natural_expressions(self, text):
        """添加自然表达"""
        # 添加一些使文本更自然的表达
        natural_phrases = [
            ('可以看出', '不难发现'),
            ('显而易见', '由此可见'),
            ('因此', '由此'),
        ]

        for old, new in natural_phrases:
            if old in text and random.random() < 0.3:
                text = text.replace(old, new, 1)

        return text
