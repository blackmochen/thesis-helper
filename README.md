# 毕设论文修改助手 - 完整版

## 核心功能

每次处理产出 **3 份文件**：

| 文件 | 说明 |
|------|------|
| `xxx_完整版.docx` | ⭐ 改写 + 学校格式，可直接提交 |
| `xxx_对比版.docx` | 含红色删除/蓝色新增标记，方便审核 |
| `xxx_改写版.docx` | 仅改写文本，保留原格式（中间产物） |

## 三大核心能力

### 1. 降低重复率
- 大幅改变句式结构和表达方式
- 同义词替换（保留专业术语）
- 主动被动转换、长短句重组

### 2. 降低 AIGC 检测率
- 增加表达多样性
- 句子长度差异化
- 添加自然过渡词
- 模拟人类写作习惯
- **跨模型二次改写（L3）**：Claude 改写后再走 DeepSeek，跳出单一模型的概率极大值，对 DetectGPT 类曲率检测效果显著
- **本地风格注入**：自动替换 AI 高频连接词（"综上所述/此外/然而" 等），调整句长方差制造 burstiness

### 3. 字数控制
- 可指定目标字数比例（精简/保持/扩写）
- AI 自动控制字数在目标范围内
- 不达标自动重新调整

### 4. 格式统一
- 按学校模板自动调整字体、行距、缩进
- 区分正文 / 一级标题 / 二级标题 / 三级标题
- 完全保护图片、表格、特殊对象

## 快速开始

### 1. 安装依赖（仅首次）

```bash
cd ~/Desktop/thesis-helper
pip3 install -r requirements.txt
```

### 2. 一键处理（推荐）

```bash
python3 process.py ~/Documents/我的论文.docx
```

### 3. 高级用法

```bash
# 保持原字数（允许±10%浮动）
python3 process.py 论文.docx --ratio=1.0

# 精简到 80% 字数（适合字数超标的论文）
python3 process.py 论文.docx --ratio=0.8

# 扩写到 120% 字数（适合字数不足的论文）
python3 process.py 论文.docx --ratio=1.2

# 只改写，不改格式
python3 process.py 论文.docx --mode=rewrite

# 只改格式，不改写
python3 process.py 论文.docx --mode=format

# 不生成对比版（只要完整版）
python3 process.py 论文.docx --no-compare

# 段落最小字数过滤（默认30字以下不改写）
python3 process.py 论文.docx --min-words=50

# 启用 DeepSeek 二次改写（需先在 config.json 配 key）
python3 process.py 论文.docx --second-pass

# 关闭本地风格注入
python3 process.py 论文.docx --no-inject-style
```

**字数控制说明：**
- `--ratio=1.0`：保持原字数，实际允许 ±10% 浮动
- `--ratio=0.8`：精简到原文 80%，适合字数超标需要压缩的情况
- `--ratio=1.2`：扩写到原文 120%，适合字数不足需要扩充的情况
- AI 会自动进行二次调整，确保字数尽量接近目标
- 最终字数可能有 5-15% 的偏差，这是正常的

## 启用 DeepSeek 二次改写（推荐）

在 `config.json` 中填入 DeepSeek API key：

```json
"second_rewriter": {
  "enabled": true,
  "api_key": "sk-xxxxxxxxxxxx",
  "api_base_url": "https://api.deepseek.com",
  "model": "deepseek-chat"
}
```

启用后流程变为：原文 → Claude 改写 → DeepSeek 再改写 → 风格注入 → 输出。
跨模型改写能让文本远离单一 LM 的概率极大值，对学习式分类器和 DetectGPT 类曲率检测器更难识别。

## 配置学校格式

打开 `config.json`，修改 `school_template` 部分：

```json
"school_template": {
  "body": {
    "font_name": "宋体",      // 正文字体
    "font_size": 12,          // 字号（小四=12，五号=10.5）
    "line_spacing": 20,       // 行距（22磅=固定值22；倍数请改代码）
    "first_line_indent": 0.85, // 首行缩进（厘米，2字符≈0.85cm）
    "alignment": "justify"    // 对齐：justify/left/center/right
  },
  "heading1": {
    "font_name": "黑体",
    "font_size": 16,          // 三号=16
    "bold": true,
    "alignment": "center"
  },
  "heading2": {
    "font_name": "黑体",
    "font_size": 14,          // 四号=14
    "bold": true,
    "alignment": "left"
  },
  "heading3": {
    "font_name": "黑体",
    "font_size": 12,
    "bold": true,
    "alignment": "left"
  }
}
```

### 常用字号参考

| 中文字号 | pt 值 |
|---------|-------|
| 初号 | 42 |
| 一号 | 26 |
| 二号 | 22 |
| 小二 | 18 |
| 三号 | 16 |
| 小三 | 15 |
| 四号 | 14 |
| 小四 | 12 |
| 五号 | 10.5 |
| 小五 | 9 |

## 对比版说明

打开 `xxx_对比版.docx`，能看到：
- **红色删除线** 文字 = 被删除的内容
- **蓝色下划线** 文字 = 新增的内容
- **黑色** 文字 = 未修改的内容
- **灰色** 文字 = 跳过的段落（图片/标题/短文本）

文档底部会显示统计信息：
- 已修改段落数
- 字数变化百分比
- 跳过段落数

## 安全保障

✓ **保护图片** - 自动跳过含图片的段落
✓ **保护表格** - 不修改表格内容
✓ **保护标题** - 跳过"图1-1"、"表2-1"等标题
✓ **保护引用** - 数据、术语、人名地名保持不变
✓ **不修改原文** - 始终生成新文件

## 工作流程图

```
原文档.docx
    ↓
[1] 读取并记录原格式（字体、缩进、样式）
    ↓
[2] 改写文本（降重 + 降AI率 + 字数控制）
    ↓
[3] 写回到新文档（保留原格式）→ 改写版.docx
    ↓ ↓
    ↓ └─→ 生成对比文档 → 对比版.docx
    ↓
[4] 套用学校模板 → 完整版.docx ⭐
```

## 常见问题

**Q: 改写效果不满意怎么办？**
A: 调整 `--ratio` 参数，或使用 `--mode=rewrite` 多次改写

**Q: 字数不达标？**
A: AI 会自动重试调整，如仍不准可手动微调

**Q: 学校要求特殊格式？**
A: 修改 `config.json` 中的 `school_template`

**Q: 想看每段改了什么？**
A: 打开 `xxx_对比版.docx`，红色删除蓝色新增一目了然

**Q: 处理时间多长？**
A: 一篇 1 万字论文约 5-15 分钟（取决于段落数）
