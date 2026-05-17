"""
主处理流程（完整版）
流程：记录原格式 → 改写文本（降重+降AIGC率+字数控制）→ 生成改写版（保留原格式）→ 生成对比版
"""

import json
import os
import sys
from format_manager import FormatManager
from claude_rewriter import ClaudeRewriter
from text_rewriter import TextRewriter
from comparison import ComparisonGenerator
from cross_model_rewriter import DeepSeekRewriter
from human_style_injector import inject as inject_style
from section_filter import mark_skip_sections, is_code_block
from score_analyzer import analyze_batch, print_score_report

# 新增优化模块
try:
    from enhanced_style_injector import inject_enhanced
    from l4_micro_perturbation import micro_perturbation
    from term_protector import ComprehensiveProtector
    ENHANCED_MODULES_AVAILABLE = True
except ImportError:
    ENHANCED_MODULES_AVAILABLE = False
    print("⚠ 增强模块未找到，使用基础版本")


def load_config():
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def print_usage():
    print("""
使用方法:
    python3 process.py <文档路径> [选项]

选项:
    --mode=MODE         处理模式 (默认: all)
                          all     - 降重+降AIGC率（推荐）
                          rewrite - 同 all（兼容旧参数）
                          format  - 只套用学校格式（独立功能）
    --ratio=0.8         目标字数比例（相对原文，默认 0.8）
                          1.0 = 保持原字数
                          1.2 = 扩写到120%
                          0.8 = 精简到80%（默认）
    --min-words=100     段落最小字数（少于此值的段落不改写）
    --no-compare        不生成对比版文档
    --no-format         不套用学校格式（仅对 all 模式有效）
    --second-pass       启用 DeepSeek 二次改写（L3 跨模型，需 config 配 key）
    --no-second-pass    关闭二次改写（覆盖 config）
    --inject-style      启用本地风格注入（默认开）
    --no-inject-style   关闭本地风格注入

示例:
    # 一键完整处理（推荐）
    python3 process.py 论文.docx

    # 扩写到120%字数
    python3 process.py 论文.docx --ratio=1.2

    # 精简到80%字数
    python3 process.py 论文.docx --ratio=0.8

    # 只改写不改格式
    python3 process.py 论文.docx --mode=rewrite

输出:
    原文件名_改写版.docx    - 改写后的论文（保留原格式）
    原文件名_对比版.docx    - 包含修改标记的对比文档

注意:
    参考文献、致谢、附录段落自动跳过不改写。
    原文档格式（字体/字号/行距/缩进）完全保留。
""")


def parse_args(argv):
    """解析命令行参数"""
    args = {
        'file_path': None,
        'mode': 'all',
        'ratio': 0.8,
        'min_words': 30,
        'no_compare': False,
        'no_format': False,
        'second_pass': None,   # None=按 config，True/False=命令行覆盖
        'inject_style': None,
        'use_enhanced': None,  # 使用增强版L2+L4
        'protect_terms': None,  # 术语保护
    }

    positional = []
    for arg in argv[1:]:
        if arg.startswith('--mode='):
            args['mode'] = arg.split('=', 1)[1]
        elif arg.startswith('--ratio='):
            args['ratio'] = float(arg.split('=', 1)[1])
        elif arg.startswith('--min-words='):
            args['min_words'] = int(arg.split('=', 1)[1])
        elif arg == '--no-compare':
            args['no_compare'] = True
        elif arg == '--no-format':
            args['no_format'] = True
        elif arg == '--second-pass':
            args['second_pass'] = True
        elif arg == '--no-second-pass':
            args['second_pass'] = False
        elif arg == '--inject-style':
            args['inject_style'] = True
        elif arg == '--no-inject-style':
            args['inject_style'] = False
        elif arg == '--use-enhanced':
            args['use_enhanced'] = True
        elif arg == '--no-enhanced':
            args['use_enhanced'] = False
        elif arg == '--protect-terms':
            args['protect_terms'] = True
        elif arg == '--no-protect-terms':
            args['protect_terms'] = False
        elif not arg.startswith('--'):
            positional.append(arg)

    if positional:
        args['file_path'] = positional[0].strip().strip("'\"")

    return args


def run(args, config):
    file_path = args['file_path']
    mode = args['mode']
    ratio = args['ratio']
    min_words = args['min_words']

    base_name = os.path.splitext(file_path)[0]

    fm = FormatManager()
    api_key = config.get('api_key', '')
    base_url = config.get('api_base_url')
    model = config.get('model', 'claude-sonnet-4-6')

    print(f"\n{'='*60}")
    print(f"  毕设论文修改助手")
    print(f"{'='*60}")
    print(f"  文件：{os.path.basename(file_path)}")
    print(f"  模式：{mode}")
    if mode != 'format':
        print(f"  字数比例：{ratio:.2f}x（{'保持' if ratio == 1.0 else ('扩写' if ratio > 1.0 else '精简')}）")
        print(f"  最小段落字数：{min_words}")
        print(f"  格式保护：✓ 完全保留原格式")
    print(f"{'='*60}\n")

    # ─── 仅格式化 ──────────────────────────────────────────
    if mode == 'format':
        out = base_name + '_格式化.docx'
        template = config.get('school_template', {})
        if not template:
            print("✗ config.json 中未配置 school_template")
            return
        fm.apply_school_template(file_path, template, out)
        print(f"✓ 完成：{out}\n")
        return

    # ─── 第 1 步：读取原文，记录格式 ─────────────────────────
    print("[1/3] 读取文档，记录原有格式...")
    all_paras = fm.snapshot(file_path)

    # 先在全部段落上做 section 识别（标题段可能很短，不能先过滤）
    skip_indices = mark_skip_sections(all_paras)

    # 再过滤：跳过短段落 + 参考文献/致谢/附录 + 代码块
    code_skipped = [p for p in all_paras
                    if not p['skip']
                    and p['index'] not in skip_indices
                    and len(p['text']) >= min_words
                    and is_code_block(p['text'])]
    code_skip_indices = {p['index'] for p in code_skipped}

    rewritable = [p for p in all_paras
                  if not p['skip']
                  and len(p['text']) >= min_words
                  and p['index'] not in skip_indices
                  and p['index'] not in code_skip_indices]

    skipped_sections = [p for p in all_paras if p['index'] in skip_indices and not p['skip']]
    total = len(rewritable)
    print(f"      共找到 {total} 个可改写段落（已跳过图片/表格/短段落）")
    if skip_indices:
        print(f"      跳过参考文献/致谢/附录段落 {len(skipped_sections)} 个")
    if code_skip_indices:
        print(f"      跳过代码块段落 {len(code_skip_indices)} 个")
    print()

    if total == 0:
        print("没有需要改写的段落，退出。")
        return

    # ─── 初始化改写器 ──────────────────────────────────────
    use_ai = bool(api_key and api_key != 'your-claude-api-key-here')
    if use_ai:
        rewriter = ClaudeRewriter(api_key, model, base_url=base_url)
        print(f"      使用 Claude API（{model}）\n")
    else:
        rewriter = TextRewriter()
        print(f"      ⚠ 未配置 API，使用本地算法（效果较差）\n")

    # 二次改写器（DeepSeek，可选）
    second_cfg = config.get('second_rewriter', {}) or {}
    if args['second_pass'] is None:
        use_second = bool(second_cfg.get('enabled') and second_cfg.get('api_key'))
    else:
        use_second = args['second_pass'] and bool(second_cfg.get('api_key'))
    second_rewriter = None
    if use_second:
        second_rewriter = DeepSeekRewriter(
            api_key=second_cfg['api_key'],
            model=second_cfg.get('model', 'deepseek-chat'),
            base_url=second_cfg.get('api_base_url', 'https://api.deepseek.com'),
        )
        print(f"      ✓ 启用二次改写（{second_cfg.get('model', 'deepseek-chat')}）— L3 跨模型\n")

    # 风格注入（本地，零成本）
    style_cfg = config.get('style_injection', {}) or {}
    if args['inject_style'] is None:
        use_inject = bool(style_cfg.get('enabled', True))
    else:
        use_inject = args['inject_style']

    # 增强版L2+L4（如果可用）
    if args['use_enhanced'] is None:
        use_enhanced = ENHANCED_MODULES_AVAILABLE and style_cfg.get('use_enhanced', True)
    else:
        use_enhanced = args['use_enhanced'] and ENHANCED_MODULES_AVAILABLE

    # 术语保护
    if args['protect_terms'] is None:
        use_term_protection = ENHANCED_MODULES_AVAILABLE and config.get('term_protection', {}).get('enabled', True)
    else:
        use_term_protection = args['protect_terms'] and ENHANCED_MODULES_AVAILABLE

    if use_inject:
        if use_enhanced:
            print(f"      ✓ 启用增强版风格注入（L2+）+ 微扰动（L4）\n")
        else:
            print(f"      ✓ 启用本地风格注入（保守模式）\n")

    if use_term_protection:
        term_protector = ComprehensiveProtector()
        print(f"      ✓ 启用术语保护（自动锁定专业术语、引用、数据）\n")

    # ─── 第 2 步：改写 ─────────────────────────────────────
    print("[2/3] 改写文本（降重 + 降AIGC率 + 字数控制）...")
    rewritten_map = {}
    failed = 0
    total_orig = 0
    total_new = 0
    orig_texts_for_score = []
    new_texts_for_score = []

    for i, para in enumerate(rewritable):
        text = para['text']
        idx = para['index']
        pct = int((i + 1) / total * 100)
        preview = text[:25].replace('\n', ' ')
        print(f"      [{pct:3d}%] {i+1}/{total}  {preview}...", end='\r')

        try:
            # 术语保护包装
            def rewrite_with_protection(txt):
                if use_ai:
                    return rewriter.rewrite_combined(txt, target_ratio=ratio)
                else:
                    step1 = rewriter.reduce_duplication(txt, 'medium')
                    return rewriter.reduce_ai_detection(step1)

            # L1：AI改写（带术语保护）
            if use_term_protection:
                new_text = term_protector.protect_and_rewrite(text, rewrite_with_protection)
            else:
                new_text = rewrite_with_protection(text)

            # L3：跨模型二次改写（跳出 Claude 概率极大值）
            if new_text and second_rewriter:
                second = second_rewriter.repaint(new_text, target_ratio=1.0)
                if second and second.strip():
                    new_text = second

            # L2 加强：本地风格注入（去 AI 高频词 + 句长方差）
            if new_text and use_inject:
                if use_enhanced:
                    # 使用增强版L2
                    new_text = inject_enhanced(new_text, seed=hash(text) & 0xFFFFFFFF, intensity='medium')
                else:
                    # 使用基础版
                    new_text = inject_style(new_text, seed=hash(text) & 0xFFFFFFFF)

            # L4：微扰动（最后一道防线）
            if new_text and use_enhanced:
                new_text = micro_perturbation(new_text, seed=hash(text) & 0xFFFFFFFF, intensity='medium')

            if new_text and new_text.strip():
                rewritten_map[idx] = new_text
                total_orig += len(text)
                total_new += len(new_text)
                orig_texts_for_score.append(text)
                new_texts_for_score.append(new_text)
            else:
                rewritten_map[idx] = text
                failed += 1
        except Exception as e:
            print(f"\n      ⚠ 段落 {i+1} 失败: {e}")
            rewritten_map[idx] = text
            failed += 1

    success = total - failed
    change = (total_new - total_orig) / total_orig * 100 if total_orig else 0
    print(f"      ✓ 成功 {success} / 失败 {failed}")
    print(f"      原文字数 {total_orig} → 新字数 {total_new}（变化 {change:+.1f}%）\n")

    # ─── 评分报告 ──────────────────────────────────────────
    score_result = analyze_batch(orig_texts_for_score, new_texts_for_score)
    print_score_report(score_result)

    # ─── 第 3 步：生成改写版（保留原格式）─────────────────
    print("[3/3] 生成改写版文档（保留原格式）...")
    rewritten_path = base_name + '_改写版.docx'
    fm.apply_rewritten_text(file_path, rewritten_map, rewritten_path)
    print(f"      ✓ {rewritten_path}\n")

    # 生成对比版
    if not args['no_compare']:
        print("      生成对比版文档（含修改标记）...")
        comparison_path = base_name + '_对比版.docx'
        cg = ComparisonGenerator()
        _, stats = cg.generate(file_path, rewritten_map, comparison_path)
        print(f"      ✓ {comparison_path}\n")

    # ─── 汇总 ─────────────────────────────────────────────
    print("=" * 60)
    print("  处理完成！输出文件：")
    print("=" * 60)
    print(f"  ★ 改写版（最终）: {os.path.basename(rewritten_path)}")
    if not args['no_compare']:
        print(f"  · 对比版（有标记）: {os.path.basename(comparison_path)}")
    print(f"\n  所有文件位于: {os.path.dirname(os.path.abspath(file_path))}")
    print(f"  格式保护：✓ 原文档格式完全保留")
    print("=" * 60 + "\n")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help'):
        print_usage()
        sys.exit(0)

    args = parse_args(sys.argv)

    if not args['file_path']:
        print("✗ 请指定文档路径")
        print_usage()
        sys.exit(1)

    if not os.path.exists(args['file_path']):
        print(f"✗ 文件不存在：{args['file_path']}")
        sys.exit(1)

    if not args['file_path'].endswith('.docx'):
        print("✗ 只支持 .docx 格式")
        sys.exit(1)

    if args['mode'] not in ('rewrite', 'format', 'all'):
        print(f"✗ 无效模式：{args['mode']}")
        print_usage()
        sys.exit(1)

    config = load_config()
    run(args, config)


if __name__ == '__main__':
    main()
