# 论文助手优化方案

## 一、当前架构优势
✓ 三层防御体系（L1 AI改写 + L2 本地注入 + L3 跨模型）
✓ 完整的格式保护机制
✓ 字数精确控制
✓ 段落级智能过滤

## 二、核心优化方向

### 1. 增强L2本地风格注入（零成本提升）

#### 1.1 扩展统计特征扰动
当前仅处理：
- burstiness（句长方差）
- AI高频连接词替换

**新增特征**：
```python
# perplexity模拟：引入低概率词汇
# 人类写作会偶尔用生僻但准确的词，AI倾向高频词

# 标点符号多样性
# AI倾向规律使用逗号句号，人类会用分号、破折号、括号

# 句首多样性
# AI常用固定句式开头，人类更随机
```

#### 1.2 段落级特征调整
```python
# 段落长度不均匀性
# AI段落长度偏均匀，人类有长有短

# 过渡句自然度
# 在段落间插入更自然的承上启下
```

### 2. 优化L3跨模型策略

#### 2.1 模型选择优化
当前：Claude → DeepSeek

**建议增加**：
- 支持多个第二模型（DeepSeek/Qwen/GLM）
- 随机选择或轮换使用，避免形成新的"跨模型特征"

#### 2.2 温度参数动态调整
```python
# 当前固定 temperature=0.85
# 建议：根据段落类型动态调整
# - 理论阐述段落：0.7-0.8（保持严谨）
# - 分析讨论段落：0.85-0.95（增加多样性）
```

### 3. 新增L4层：后处理微扰动

```python
"""
L4 - 微观扰动层（在L3之后）
原理：在不改变语义的前提下，做细微的表达调整
目标：破坏检测器的n-gram特征和句法树模式
"""

def micro_perturbation(text):
    # 1. 数字表达多样化
    # "3个" → "三个" / "3 个"（随机）
    
    # 2. 标点微调
    # "，但是" → "，但" / "。但是"（句子边界调整）
    
    # 3. 可选修饰语插入
    # "提出了方法" → "提出了一种方法" / "提出了相应的方法"
    
    # 4. 同义结构替换
    # "A和B" → "A与B" / "A以及B"
    
    return perturbed_text
```

### 4. 智能段落分级改写

当前：所有段落用相同策略

**建议**：根据段落风险等级差异化处理

```python
def assess_paragraph_risk(text):
    """
    评估段落的AIGC检测风险
    - 高风险：句式工整、连接词密集、句长均匀
    - 低风险：已有人工修改痕迹、表达自然
    """
    risk_score = 0
    
    # 检测AI高频词密度
    ai_cliche_count = count_ai_cliches(text)
    risk_score += ai_cliche_count * 10
    
    # 检测句长方差
    sentence_lengths = get_sentence_lengths(text)
    variance = calculate_variance(sentence_lengths)
    if variance < threshold:
        risk_score += 20
    
    # 检测句式重复度
    syntax_patterns = extract_syntax_patterns(text)
    if has_repetitive_patterns(syntax_patterns):
        risk_score += 15
    
    return risk_score

# 根据风险分级处理
if risk_score > 60:
    # 高风险：全流程（L1+L2+L3+L4）
    apply_full_pipeline()
elif risk_score > 30:
    # 中风险：L1+L2+L4
    skip_cross_model()
else:
    # 低风险：仅L2+L4（节省API成本）
    skip_ai_rewrite()
```

### 5. 增加对抗性验证

```python
"""
在改写后，用开源AIGC检测器自检
如果检测率仍高，自动触发二次加强
"""

def validate_and_enhance(text, original_text):
    # 使用开源检测器（如GPTZero的开源替代）
    detection_score = detect_ai_probability(text)
    
    if detection_score > 0.7:
        # 检测率过高，触发加强
        print(f"⚠ 检测率 {detection_score:.0%}，启动加强模式")
        
        # 策略1：增加L4扰动强度
        text = micro_perturbation(text, intensity='high')
        
        # 策略2：如果有第三模型，再过一遍
        if third_model_available:
            text = third_model.repaint(text)
        
        # 策略3：增加人工风格特征
        text = inject_human_quirks(text)
    
    return text
```

### 6. 优化字数控制策略

当前：全局统一ratio

**建议**：智能字数分配

```python
def smart_ratio_allocation(paragraphs, target_total_ratio):
    """
    不同段落差异化字数调整
    - 理论部分：可适当扩写（增加论述）
    - 实验部分：保持原字数（数据为主）
    - 结论部分：可适当精简
    """
    for para in paragraphs:
        if is_theory_section(para):
            para['ratio'] = target_total_ratio * 1.1
        elif is_experiment_section(para):
            para['ratio'] = 1.0
        elif is_conclusion_section(para):
            para['ratio'] = target_total_ratio * 0.9
        else:
            para['ratio'] = target_total_ratio
    
    return paragraphs
```

### 7. 性能优化

#### 7.1 并行处理
```python
# 当前：串行处理每个段落
# 优化：批量并行调用API

from concurrent.futures import ThreadPoolExecutor

def parallel_rewrite(paragraphs, rewriter, max_workers=5):
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(rewriter.rewrite_combined, p['text']): p
            for p in paragraphs
        }
        # 处理结果...
```

#### 7.2 缓存机制
```python
# 相同段落不重复改写（用于多次调试）
import hashlib
import json

def get_cache_key(text, ratio, model):
    content = f"{text}|{ratio}|{model}"
    return hashlib.md5(content.encode()).hexdigest()

def cached_rewrite(text, ratio, model):
    cache_file = ".cache/rewrites.json"
    key = get_cache_key(text, ratio, model)
    
    # 读缓存
    if os.path.exists(cache_file):
        with open(cache_file) as f:
            cache = json.load(f)
            if key in cache:
                return cache[key]
    
    # 调用API
    result = rewriter.rewrite_combined(text, ratio)
    
    # 写缓存
    cache[key] = result
    with open(cache_file, 'w') as f:
        json.dump(cache, f)
    
    return result
```

### 8. 新增功能模块

#### 8.1 术语保护增强
```python
"""
当前：依赖prompt要求保留术语
问题：AI可能仍会改动
优化：显式提取并锁定术语
"""

def extract_and_lock_terms(text):
    # 1. 提取专业术语（英文缩写、专有名词）
    terms = extract_technical_terms(text)
    
    # 2. 替换为占位符
    placeholders = {}
    for i, term in enumerate(terms):
        placeholder = f"__TERM_{i}__"
        text = text.replace(term, placeholder)
        placeholders[placeholder] = term
    
    # 3. 改写
    rewritten = rewriter.rewrite(text)
    
    # 4. 还原术语
    for placeholder, term in placeholders.items():
        rewritten = rewritten.replace(placeholder, term)
    
    return rewritten
```

#### 8.2 引用格式保护
```python
def protect_citations(text):
    """
    保护文献引用格式 [1] [2,3] 等
    """
    citation_pattern = r'\[\d+(?:,\s*\d+)*\]'
    citations = re.findall(citation_pattern, text)
    # 类似术语保护的占位符机制
```

## 三、实施优先级

### P0（立即实施，零成本高收益）
1. ✅ 扩展L2本地风格注入特征
2. ✅ 增加L4微扰动层
3. ✅ 术语保护增强

### P1（中期，需要适度开发）
4. 智能段落分级改写
5. 并行处理优化
6. 缓存机制

### P2（长期，需要外部资源）
7. 对抗性验证（需集成检测器）
8. 多模型轮换（需多个API key）

## 四、预期效果

| 优化项 | 降重提升 | 降AIGC提升 | 成本增加 |
|--------|---------|-----------|---------|
| L2扩展 | +5% | +15% | 0 |
| L4微扰动 | +3% | +10% | 0 |
| 术语保护 | +8% | 0 | 0 |
| 分级改写 | +5% | +8% | -20%（节省API） |
| 对抗验证 | +10% | +20% | +30%（额外检测） |

**总体预期**：
- 降重率：当前70-80% → 优化后85-90%
- AIGC检测通过率：当前60-70% → 优化后80-90%
- 处理速度：提升40%（并行+缓存）
- API成本：降低15%（分级改写）
