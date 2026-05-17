"""
命令行版本 - 毕设论文修改助手
适用于无法运行GUI的环境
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


def print_menu():
    """打印菜单"""
    print("\n" + "="*50)
    print("毕设论文修改助手 - 命令行版")
    print("="*50)
    print("1. 降重模式（保持原意，改变表达）")
    print("2. 降AI率模式（增加自然性）")
    print("3. 格式修改（调整字体行距）")
    print("4. 退出")
    print("="*50)


def select_file():
    """选择文件"""
    print("\n请输入Word文档路径（拖拽文件到终端即可）：")
    file_path = input().strip().strip("'\"")

    if not os.path.exists(file_path):
        print(f"错误：文件不存在 - {file_path}")
        return None

    if not file_path.endswith('.docx'):
        print("错误：只支持.docx格式")
        return None

    return file_path


def select_strength():
    """选择改写强度"""
    print("\n选择改写强度：")
    print("1. 轻度")
    print("2. 中度（推荐）")
    print("3. 重度")

    choice = input("请选择 (1-3): ").strip()

    strength_map = {
        '1': 'low',
        '2': 'medium',
        '3': 'high'
    }

    return strength_map.get(choice, 'medium')


def process_document(file_path, mode, config, strength='medium'):
    """处理文档"""
    print(f"\n开始处理文档: {os.path.basename(file_path)}")
    print("-" * 50)

    try:
        # 加载文档
        processor = DocxProcessor(file_path)
        print(f"✓ 已加载文档，共 {len(processor.doc.paragraphs)} 个段落")

        if mode == 'format':
            # 格式修改
            print("正在应用标准格式...")
            processor.apply_standard_format()
            print("✓ 格式修改完成")

        else:
            # 改写模式
            paragraphs = processor.extract_text_by_paragraphs()
            print(f"✓ 提取文本段落: {len(paragraphs)} 个")

            # 初始化改写器
            use_ai = False
            if config.get("api_key") and config.get("api_key") != "your-claude-api-key-here":
                try:
                    base_url = config.get("api_base_url")
                    rewriter = ClaudeRewriter(
                        config["api_key"],
                        config.get("model", "claude-sonnet-4-6"),
                        base_url=base_url
                    )
                    use_ai = True
                    print("✓ 使用Claude API进行智能改写")
                except Exception as e:
                    print(f"⚠ Claude API初始化失败: {e}")
                    print("⚠ 切换到本地算法")
                    rewriter = TextRewriter()
            else:
                rewriter = TextRewriter()
                print("✓ 使用本地算法进行改写")

            # 处理每个段落
            total = len(paragraphs)
            processed = 0

            for i, para_info in enumerate(paragraphs):
                text = para_info['text']
                if len(text.strip()) < 10:
                    continue

                # 显示进度
                progress = int((i + 1) / total * 100)
                print(f"处理进度: [{progress}%] {i+1}/{total}", end='\r')

                # 改写
                try:
                    if use_ai:
                        new_text = rewriter.rewrite_paragraph(text, mode)
                    else:
                        if mode == "originality":
                            new_text = rewriter.reduce_duplication(text, strength)
                        else:
                            new_text = rewriter.reduce_ai_detection(text)

                    # 替换段落
                    processor.replace_paragraph_text(para_info['index'], new_text)
                    processed += 1

                except Exception as e:
                    print(f"\n⚠ 段落 {i+1} 处理失败: {e}")
                    continue

            print(f"\n✓ 成功处理 {processed} 个段落")

        # 保存文档
        output_path = file_path.replace('.docx', '_modified.docx')
        processor.save(output_path)
        print(f"\n{'='*50}")
        print(f"✓ 处理完成！")
        print(f"✓ 保存位置: {output_path}")
        print(f"{'='*50}\n")

        return True

    except Exception as e:
        print(f"\n✗ 错误: {str(e)}")
        return False


def main():
    """主函数"""
    config = load_config()

    while True:
        print_menu()
        choice = input("\n请选择功能 (1-4): ").strip()

        if choice == '4':
            print("\n感谢使用！")
            break

        if choice not in ['1', '2', '3']:
            print("无效选择，请重新输入")
            continue

        # 选择文件
        file_path = select_file()
        if not file_path:
            continue

        # 确定模式
        mode_map = {
            '1': 'originality',
            '2': 'human_like',
            '3': 'format'
        }
        mode = mode_map[choice]

        # 选择强度（仅改写模式需要）
        strength = 'medium'
        if choice in ['1', '2']:
            strength = select_strength()

        # 处理文档
        process_document(file_path, mode, config, strength)

        # 询问是否继续
        cont = input("\n是否继续处理其他文档？(y/n): ").strip().lower()
        if cont != 'y':
            print("\n感谢使用！")
            break


if __name__ == "__main__":
    main()
