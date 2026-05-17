"""
跨模型二次改写（L3 层）
原理：单一 LM 改写后的文本仍位于该 LM 的概率极大值附近，
      DetectGPT 类检测器靠概率曲率就能识别。
      用异构模型（DeepSeek）再改写一遍，可跳出 Claude 的极大值。

DeepSeek 兼容 OpenAI SDK 接口，这里用 requests 直连，
避免再引入一个 sdk 依赖。
"""

import json
import requests


class DeepSeekRewriter:
    """走 DeepSeek 官方 API 或兼容端点（OpenAI 风格）"""

    def __init__(self, api_key, model="deepseek-chat",
                 base_url="https://api.deepseek.com"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip('/')

    def _call(self, prompt, max_tokens=2000, temperature=0.85):
        url = f"{self.base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        try:
            r = requests.post(url, headers=headers,
                              data=json.dumps(payload), timeout=120)
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"].strip()
        except Exception as e:
            print(f"\n⚠ DeepSeek API 调用失败: {e}")
            return None

    def repaint(self, text, target_ratio=1.0, tolerance=0.05):
        """
        二次改写：在不破坏原意的前提下，把文本"重新表达"一遍。
        重点是改变词汇选择和句式骨架，让文本远离 Claude 的概率极大值。
        """
        original_len = len(text)
        target_len = int(original_len * target_ratio)
        min_len = int(target_len * (1 - tolerance))
        max_len = int(target_len * (1 + tolerance))

        prompt = f"""下面是一段已经过改写的学术论文文本。请你以**完全不同的表达习惯**再改写一次，目标：

1. 改变词汇选择：能换的非术语词都换掉
2. 改变句式骨架：长句拆短、短句合并、调整语序
3. 保持原意、保留专业术语和数据
4. 字数控制在 {min_len}~{max_len} 字（约 {target_len}）
5. 保持学术写作风格，不要过于口语化

【文本】
{text}

直接输出改写后的文本，不要解释、不要标注。"""

        result = self._call(prompt, max_tokens=max(2000, original_len * 3))
        return result if result else text
