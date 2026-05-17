# 毕设论文修改助手 - 开发提示词

> 以下提示词可以用于指导 AI 从零开始构建这个工具，或在此基础上继续迭代。

---

## 提示词

```
你是一个 Python 桌面工具开发专家。请帮我开发一个「毕设论文修改助手」，用于对计算机专业的毕业论文进行降重、降 AIGC 检测率、以及按学校模板统一格式。

## 一、项目定位

面向本科/硕士毕业生，处理 Word（.docx）格式的毕业论文。
核心诉求：降低查重率、降低 AIGC 检测率、按学校要求统一格式。
每次处理必须产出两份文件：
  1. 完整版（改写 + 格式化，可直接提交）
  2. 对比版（红色删除线标记删除内容，蓝色下划线标记新增内容，方便人工审核）

## 二、技术栈

- Python 3.8+
- python-docx（Word 文档读写）
- anthropic SDK（Claude API 智能改写）
- difflib（文本差异对比）
- 命令行界面（支持参数化调用）

## 三、核心模块设计

### 模块 1：文档处理器（docx_processor.py）
- 读取 .docx 文档，逐段提取文本
- 自动识别并跳过包含图片、表格、特殊对象的段落（检测 w:drawing、w:pict、w:object、mc:AlternateContent）
- 跳过图表标题（如"图1-1"、"表2-1"等短标题段落）
- 替换段落文本时，保留第一个 run 的完整格式（字体、字号、颜色、加粗、斜体），删除多余 run，仅修改文字内容
- 格式化功能：按配置调整正文和各级标题的字体、字号、行距、缩进、对齐方式

### 模块 2：格式管理器（format_manager.py）
- snapshot()：读取原文档，记录每个段落的完整格式信息（样式名、对齐、缩进、行距、每个 run 的字体属性），标记哪些段落含图片需跳过
- apply_rewritten_text()：将改写后的文本写回文档，完全保留原有格式
- apply_school_template()：根据配置字典，按样式名匹配段落，套用学校模板格式（区分正文、一级/二级/三级标题）
- 使用 python-docx 的 oxml 接口设置中文字体（w:eastAsia）

### 模块 3：AI 改写器（claude_rewriter.py）
- 支持自定义 base_url（兼容第三方 API 代理）
- rewrite_combined()：一次 API 调用同时完成降重 + 降 AIGC 率，核心 prompt 要求：
  - 大幅改变句式结构（主动被动互换、长短句重组、语序调整）
  - 同义词替换（专业术语除外）
  - 增加表达多样性和自然性
  - 句子长度差异化，避免过于工整
  - 保留关键信息（数据、术语、引用、人名地名）
  - 严格控制输出字数在目标范围内
- 字数控制机制：
  - 接受 target_ratio 参数（1.0=保持原字数，1.2=扩写20%，0.8=精简20%）
  - 允许 ±10% 误差
  - 如果首次输出字数严重偏离，自动发起第二次调整请求
- 提供 rewrite_for_originality()（仅降重）和 rewrite_for_human_like()（仅降AI率）两个独立接口
- 统一接口 rewrite_paragraph(text, mode, target_ratio)

### 模块 4：本地改写器（text_rewriter.py）
- 作为无 API 时的降级方案
- 同义词替换（内置中文同义词词典，按比例随机替换）
- 句式重组（被动转主动等简单变换）
- 添加过渡词和连接词
- 调整句子长度（长句拆分）
- 三档强度：low(20%替换) / medium(40%+重组) / high(60%+重组+过渡词)

### 模块 5：对比文档生成器（comparison.py）
- 使用 difflib.SequenceMatcher 做字符级差异对比
- 生成独立的 Word 对比文档：
  - 删除的文字：红色 + 删除线
  - 新增的文字：蓝色 + 下划线
  - 未变的文字：黑色正常显示
  - 跳过的段落：灰色显示
- 每个修改段落标注序号
- 文档顶部添加图例说明
- 文档底部添加统计信息（修改段落数、字数变化百分比）

### 模块 6：主流程控制（process.py）
- 四步流水线：
  1. 读取原文档，记录所有段落格式（snapshot）
  2. 逐段改写文本（降重 + 降AIGC率 + 字数控制），显示进度
  3. 生成改写版文档（保留原格式）+ 生成对比版文档
  4. 在改写版基础上套用学校模板，生成完整版文档
- 命令行参数：
  - 位置参数：文档路径
  - --mode=all|rewrite|format（默认 all）
  - --ratio=浮点数（字数比例，默认 1.0）
  - --min-words=整数（段落最小字数，低于此值不改写，默认 30）
  - --no-compare（不生成对比版）
  - --no-format（不套用学校格式）
- 输出三个文件：xxx_完整版.docx、xxx_对比版.docx、xxx_改写版.docx

## 四、配置文件（config.json）

```json
{
  "api_key": "你的API密钥",
  "api_base_url": "API地址（可选，用于第三方代理）",
  "model": "claude-sonnet-4-6",
  "rewrite_strength": "medium",
  "school_template": {
    "body": {
      "font_name": "宋体",
      "font_size": 12,
      "line_spacing": 20,
      "first_line_indent": 0.85,
      "space_before": 0,
      "space_after": 0,
      "alignment": "justify"
    },
    "heading1": { "font_name": "黑体", "font_size": 16, "bold": true, "alignment": "center" },
    "heading2": { "font_name": "黑体", "font_size": 14, "bold": true, "alignment": "left" },
    "heading3": { "font_name": "黑体", "font_size": 12, "bold": true, "alignment": "left" }
  }
}
```

## 五、关键约束

1. 绝对不能破坏图片：检测到图片/对象的段落必须完整跳过
2. 保留原格式：替换文本时只改文字，不改字体/颜色/加粗等属性
3. 保护专业术语：改写 prompt 中明确要求保留术语、数据、引用
4. 字数可控：支持精简/保持/扩写三种策略
5. 双文件输出：每次必须同时产出完整版和对比版
6. 优雅降级：无 API 时自动切换到本地算法
7. 进度可见：处理过程中显示百分比进度

## 六、依赖

requirements.txt:
python-docx>=0.8.11
anthropic>=0.18.0
```

---

## 使用说明

将上面的提示词发给 AI（如 Claude、ChatGPT），即可指导它从零构建完整项目。

也可以在此基础上追加需求，例如：
- "增加 PDF 输入支持"
- "增加 Web 界面"
- "支持批量处理多个文件"
- "增加参考文献格式化功能"
