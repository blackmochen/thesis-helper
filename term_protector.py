"""
术语保护增强模块
问题：依赖prompt要求AI保留术语，但AI可能仍会改动
解决：显式提取并锁定术语，用占位符机制确保不被改写
"""

import re
from typing import Dict, List, Tuple


class TermProtector:
    """术语保护器"""

    def __init__(self):
        self.placeholder_prefix = "__TERM_"
        self.placeholder_suffix = "__"

    def extract_terms(self, text: str) -> List[str]:
        """
        提取需要保护的术语

        包括：
        1. 英文缩写（大写字母组合）：CNN, RNN, API, HTTP
        2. 专有名词（首字母大写的英文词）：TensorFlow, PyTorch
        3. 技术术语（特定模式）：深度学习、机器学习、神经网络
        4. 文献引用：[1], [2,3], [1-5]
        5. 数学公式：包含在$...$或$$...$$中的内容
        6. 代码片段：包含在`...`中的内容
        7. 特殊符号和单位：%, ℃, km/h, etc.
        """
        terms = []

        # 1. 英文缩写（2-6个大写字母）
        acronyms = re.findall(r'\b[A-Z]{2,6}\b', text)
        terms.extend(acronyms)

        # 2. 专有名词（首字母大写的英文单词或词组）
        proper_nouns = re.findall(r'\b[A-Z][a-z]+(?:[A-Z][a-z]+)*\b', text)
        terms.extend(proper_nouns)

        # 3. 文献引用
        citations = re.findall(r'\[\d+(?:[,\-]\s*\d+)*\]', text)
        terms.extend(citations)

        # 4. 数学公式
        math_inline = re.findall(r'\$[^$]+\$', text)
        math_display = re.findall(r'\$\$[^$]+\$\$', text)
        terms.extend(math_inline)
        terms.extend(math_display)

        # 5. 代码片段
        code_snippets = re.findall(r'`[^`]+`', text)
        terms.extend(code_snippets)

        # 6. 特殊符号和单位
        units = re.findall(r'\d+\s*(?:%|℃|°C|km/h|m/s|GB|MB|KB|ms|μs)', text)
        terms.extend(units)

        # 7. 常见技术术语（中文）
        tech_terms_cn = [
            '深度学习', '机器学习', '神经网络', '卷积神经网络', '循环神经网络',
            '自然语言处理', '计算机视觉', '强化学习', '迁移学习', '对抗网络',
            '注意力机制', '残差网络', '批归一化', 'dropout', '反向传播',
            '梯度下降', '损失函数', '激活函数', '卷积层', '池化层',
            '全连接层', '嵌入层', '编码器', '解码器', '生成对抗网络',
        ]
        for term in tech_terms_cn:
            if term in text:
                terms.append(term)

        # 8. 英文技术术语（完整单词）
        tech_terms_en = [
            'deep learning', 'machine learning', 'neural network',
            'convolutional', 'recurrent', 'transformer', 'attention',
            'ResNet', 'BERT', 'GPT', 'LSTM', 'GRU', 'VAE', 'GAN',
        ]
        for term in tech_terms_en:
            # 不区分大小写匹配
            pattern = re.compile(re.escape(term), re.IGNORECASE)
            matches = pattern.findall(text)
            terms.extend(matches)

        # 去重，保持原始大小写
        unique_terms = []
        seen = set()
        for term in terms:
            if term and term not in seen:
                unique_terms.append(term)
                seen.add(term)

        # 按长度降序排序（先替换长的，避免短的被误替换）
        unique_terms.sort(key=len, reverse=True)

        return unique_terms

    def protect(self, text: str) -> Tuple[str, Dict[str, str]]:
        """
        保护术语：替换为占位符

        Args:
            text: 原始文本

        Returns:
            (替换后的文本, 占位符映射字典)
        """
        terms = self.extract_terms(text)
        placeholders = {}

        for i, term in enumerate(terms):
            placeholder = f"{self.placeholder_prefix}{i}{self.placeholder_suffix}"

            # 使用正则确保完整匹配（避免部分替换）
            # 对于包含特殊字符的术语，需要转义
            escaped_term = re.escape(term)

            # 替换所有出现
            text = re.sub(escaped_term, placeholder, text)

            placeholders[placeholder] = term

        return text, placeholders

    def restore(self, text: str, placeholders: Dict[str, str]) -> str:
        """
        还原术语：将占位符替换回原术语

        Args:
            text: 包含占位符的文本
            placeholders: 占位符映射字典

        Returns:
            还原后的文本
        """
        for placeholder, term in placeholders.items():
            text = text.replace(placeholder, term)

        return text

    def protect_and_rewrite(self, text: str, rewriter_func) -> str:
        """
        保护术语并改写的完整流程

        Args:
            text: 原始文本
            rewriter_func: 改写函数，接受文本返回改写后的文本

        Returns:
            改写后且术语已还原的文本
        """
        # 1. 提取并保护术语
        protected_text, placeholders = self.protect(text)

        # 2. 改写
        rewritten_text = rewriter_func(protected_text)

        # 3. 还原术语
        final_text = self.restore(rewritten_text, placeholders)

        return final_text


# 引用格式保护（独立功能）
class CitationProtector:
    """专门保护文献引用格式"""

    @staticmethod
    def extract_citations(text: str) -> List[str]:
        """
        提取所有引用格式

        支持格式：
        - [1]
        - [1,2,3]
        - [1-5]
        - [1, 2, 3]
        - 上标形式：^[1]
        """
        patterns = [
            r'\[\d+(?:[,\-]\s*\d+)*\]',  # [1], [1,2], [1-5]
            r'\^\[\d+\]',  # ^[1]
        ]

        citations = []
        for pattern in patterns:
            citations.extend(re.findall(pattern, text))

        return list(set(citations))

    @staticmethod
    def protect(text: str) -> Tuple[str, Dict[str, str]]:
        """保护引用"""
        citations = CitationProtector.extract_citations(text)
        placeholders = {}

        for i, citation in enumerate(citations):
            placeholder = f"__CITE_{i}__"
            text = text.replace(citation, placeholder)
            placeholders[placeholder] = citation

        return text, placeholders

    @staticmethod
    def restore(text: str, placeholders: Dict[str, str]) -> str:
        """还原引用"""
        for placeholder, citation in placeholders.items():
            text = text.replace(placeholder, citation)
        return text


# 数据保护（数字、百分比、统计数据）
class DataProtector:
    """保护数据不被改写"""

    @staticmethod
    def extract_data(text: str) -> List[str]:
        """
        提取需要保护的数据

        包括：
        - 百分比：95.6%, 0.95
        - 数值范围：1-10, 0.1~0.9
        - 统计数据：p<0.05, R²=0.98
        - 精确数字（带单位）：3.14GB, 256MB
        """
        data_patterns = [
            r'\d+\.?\d*\s*%',  # 百分比
            r'\d+\.?\d*\s*[~\-]\s*\d+\.?\d*',  # 范围
            r'[pP]\s*[<>=]\s*\d+\.?\d*',  # p值
            r'[Rr]²?\s*=\s*\d+\.?\d*',  # R²
            r'\d+\.?\d*\s*(?:GB|MB|KB|TB|ms|μs|ns)',  # 带单位的数字
            r'\d+\.?\d*\s*(?:倍|次|个|项|种|类)',  # 中文量词
        ]

        data = []
        for pattern in data_patterns:
            data.extend(re.findall(pattern, text))

        return list(set(data))

    @staticmethod
    def protect(text: str) -> Tuple[str, Dict[str, str]]:
        """保护数据"""
        data_items = DataProtector.extract_data(text)
        # 按长度降序，避免短的被误替换
        data_items.sort(key=len, reverse=True)

        placeholders = {}
        for i, data in enumerate(data_items):
            placeholder = f"__DATA_{i}__"
            text = text.replace(data, placeholder)
            placeholders[placeholder] = data

        return text, placeholders

    @staticmethod
    def restore(text: str, placeholders: Dict[str, str]) -> str:
        """还原数据"""
        for placeholder, data in placeholders.items():
            text = text.replace(placeholder, data)
        return text


# 综合保护器
class ComprehensiveProtector:
    """综合保护器：术语+引用+数据"""

    def __init__(self):
        self.term_protector = TermProtector()
        self.citation_protector = CitationProtector()
        self.data_protector = DataProtector()

    def protect_all(self, text: str) -> Tuple[str, Dict[str, Dict[str, str]]]:
        """
        全面保护

        Returns:
            (保护后的文本, {
                'terms': {...},
                'citations': {...},
                'data': {...}
            })
        """
        all_placeholders = {}

        # 1. 保护术语
        text, term_ph = self.term_protector.protect(text)
        all_placeholders['terms'] = term_ph

        # 2. 保护引用
        text, cite_ph = self.citation_protector.protect(text)
        all_placeholders['citations'] = cite_ph

        # 3. 保护数据
        text, data_ph = self.data_protector.protect(text)
        all_placeholders['data'] = data_ph

        return text, all_placeholders

    def restore_all(self, text: str, all_placeholders: Dict[str, Dict[str, str]]) -> str:
        """全面还原"""
        # 按相反顺序还原
        text = self.data_protector.restore(text, all_placeholders.get('data', {}))
        text = self.citation_protector.restore(text, all_placeholders.get('citations', {}))
        text = self.term_protector.restore(text, all_placeholders.get('terms', {}))

        return text

    def protect_and_rewrite(self, text: str, rewriter_func) -> str:
        """完整流程：保护→改写→还原"""
        protected_text, placeholders = self.protect_all(text)
        rewritten_text = rewriter_func(protected_text)
        final_text = self.restore_all(rewritten_text, placeholders)
        return final_text


if __name__ == '__main__':
    # 测试
    sample = (
        "本研究使用CNN和RNN进行深度学习。"
        "实验在TensorFlow框架上实现，使用了BERT模型。"
        "数据集包含10000个样本，准确率达到95.6%。"
        "相关研究[1,2,3]表明，该方法优于传统方法。"
        "训练时间为3.5小时，模型大小为256MB。"
        "统计检验显示p<0.05，R²=0.98。"
    )

    print("原文：")
    print(sample)
    print("\n" + "="*60 + "\n")

    # 测试综合保护
    protector = ComprehensiveProtector()
    protected, placeholders = protector.protect_all(sample)

    print("保护后（占位符）：")
    print(protected)
    print("\n" + "="*60 + "\n")

    print("占位符映射：")
    for category, phs in placeholders.items():
        print(f"\n{category}:")
        for ph, original in phs.items():
            print(f"  {ph} → {original}")

    print("\n" + "="*60 + "\n")

    # 模拟改写（这里只是简单替换测试）
    def mock_rewriter(text):
        return text.replace("使用", "采用").replace("进行", "开展")

    final = protector.protect_and_rewrite(sample, mock_rewriter)
    print("改写后（术语已还原）：")
    print(final)
