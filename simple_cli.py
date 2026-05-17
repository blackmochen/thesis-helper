"""
简化版命令行工具 - 通过参数直接运行
用法: python simple_cli.py <文档路径> <模式> [强度]
"""

import json
import os
import sys
from docx_processor import DocxProcessor
from text_rewriter import TextRewriter
from claude_rewriter import ClaudeRewriter


def load_config():
    """加载配置"""
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}


def print_usage():
    """打印使用说明"""
    print("""
使用方法:
    python simple_cli.py <文档路径> <模式> [强度]

参数说明:
    文档路径: Word文档的完整路径
    模式:
        - originality (降重模式)
        - human_like (降AI率模式)
        - format (格式修改)
    强度 (可选，仅改写模式需要):
        - low (轻度)
        - medium (中度，默认)
        - high (重度)

示例:
    python simple_cli.py ~/Documents/论文.docx originality medium
    python simple_cli.py ~/Documents/论文.docx human_like
    python simple_cli.py ~/Documents/论文.docx format
""")


def process_document(file_path, mode, config, strength='medium'):
    """处理文档"""
    print(f"\n{'='*60}")
    print(f"开始处理: {os.path.basename(file_path)}")
    print(f"模式: {mode}")
    if mode != 'format':
        print(f"强度: {strength}")
    print(f"{'='*60}\n")

    try:
        # 加载文档
        processor = DocxProcessor(file_path)
        total_paras = len(processor.doc.paragraphs)
        print(f"✓ 已加载文档，共 {total_paras} 个段落")

        if mode == 'format':
            # 格式修改
            print("正在应用标准格式...")
            processor.apply_standard_format()
            print("✓ 格式修改完成")

        else:
            # 改写模式
            paragraphs = processor.extract_text_by_paragraphs()
            print(f"✓ 提取有效段落: {len(paragraphs)} 个\n")

            # 初始化改写器
            use_ai = False
            api_key = config.get("api_key", "")

            if api_key and api_key != "your-claude-api-key-here":
                try:
                    base_url = config.get("api_base_url")
                    rewriter = ClaudeRewriter(
                        api_key,
                        config.get("model", "claude-sonnet-4-6"),
                        base_url=base_url
                    )
                    use_ai = True
                    print("✓ 使用Claude API进行智能改写\n")
                except Exception as e:
                    print(f"⚠ Claude API初始化失败: {e}")
                    print("⚠ 切换到本地算法\n")
                    rewriter = TextRewriter()
            else:
                rewriter = TextRewriter()
                print("✓ 使用本地算法进行改写\n")

            # 处理每个段落
            total = len(paragraphs)
            processed = 0
            failed = 0

            for i, para_info in enumerate(paragraphs):
                text = para_info['text']
                if len(text.strip()) < 10:
                    continue

                # 显示进度
                progress = int((i + 1) / total * 100)
                print(f"处理进度: [{progress:3d}%] {i+1}/{total} - {text[:30]}...", end='\r')

                # 改写
                try:
                    if use_ai:
                        new_text = rewriter.rewrite_paragraph(text, mode)
                    else:
                        if mode == "originality":
                            new_text = rewriter.reduce_duplication(text, strength)
                        else:
                            new_text = rewriter.reduce_ai_detection(text)

                    # 替换段落（如果返回False说明段落包含图片，跳过）
                    success = processor.replace_paragraph_text(para_info['index'], new_text)
                    if success:
                        processed += 1
                    else:
                        # 跳过包含图片的段落
                        continue

                except Exception as e:
                    print(f"\n⚠ 段落 {i+1} 处理失败: {e}")
                    failed += 1
                    continue

            print(f"\n\n✓ 成功处理 {processed} 个段落", end='')
            if failed > 0:
                print(f"，失败 {failed} 个")
            else:
                print()

        # 保存文档
        output_path = file_path.replace('.docx', '_modified.docx')
        processor.save(output_path)

        print(f"\n{'='*60}")
        print(f"✓ 处理完成！")
        print(f"✓ 原文件: {file_path}")
        print(f"✓ 新文件: {output_path}")
        print(f"{'='*60}\n")

        return True

    except Exception as e:
        print(f"\n{'='*60}")
        print(f"✗ 错误: {str(e)}")
        print(f"{'='*60}\n")
        return False


def main():
    """主函数"""
    # 检查参数
    if len(sys.argv) < 3:
        print_usage()
        sys.exit(1)

    file_path = sys.argv[1]
    mode = sys.argv[2]
    strength = sys.argv[3] if len(sys.argv) > 3 else 'medium'

    # 验证文件
    if not os.path.exists(file_path):
        print(f"✗ 错误: 文件不存在 - {file_path}")
        sys.exit(1)

    if not file_path.endswith('.docx'):
        print("✗ 错误: 只支持.docx格式")
        sys.exit(1)

    # 验证模式
    valid_modes = ['originality', 'human_like', 'format']
    if mode not in valid_modes:
        print(f"✗ 错误: 无效的模式 '{mode}'")
        print(f"有效模式: {', '.join(valid_modes)}")
        sys.exit(1)

    # 验证强度
    valid_strengths = ['low', 'medium', 'high']
    if strength not in valid_strengths:
        print(f"✗ 错误: 无效的强度 '{strength}'")
        print(f"有效强度: {', '.join(valid_strengths)}")
        sys.exit(1)

    # 加载配置
    config = load_config()

    # 处理文档
    success = process_document(file_path, mode, config, strength)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
