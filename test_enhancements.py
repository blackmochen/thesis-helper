#!/usr/bin/env python3
"""
新功能测试脚本
验证增强模块是否正常工作
"""

import sys


def test_enhanced_style_injector():
    """测试增强版风格注入"""
    print("="*60)
    print("测试 1: 增强版风格注入")
    print("="*60)

    try:
        from enhanced_style_injector import inject_enhanced

        sample = (
            "综上所述，本研究提出了方法。"
            "首先，采用了技术进行分析。其次，进行了实验验证。"
            "实验结果表明，该方法取得了效果。"
            "本研究使用了3个数据集和5种算法。"
            "此外，本文还分析了A和B的关系。然而，仍存在局限性。"
        )

        print("\n原文：")
        print(sample)

        result = inject_enhanced(sample, seed=42, intensity='medium')
        print("\n增强注入后：")
        print(result)

        print("\n✅ 增强版风格注入模块正常\n")
        return True

    except Exception as e:
        print(f"\n❌ 增强版风格注入模块异常: {e}\n")
        return False


def test_l4_micro_perturbation():
    """测试L4微扰动"""
    print("="*60)
    print("测试 2: L4微扰动层")
    print("="*60)

    try:
        from l4_micro_perturbation import micro_perturbation

        sample = (
            "本研究提出方法，进行研究和进行实验。"
            "实验结果显著提高了性能。"
            "该方法被提出后，被应用于多个领域。"
            "我们使用了一个数据集和一种算法。"
        )

        print("\n原文：")
        print(sample)

        result = micro_perturbation(sample, seed=42, intensity='medium')
        print("\nL4微扰动后：")
        print(result)

        print("\n✅ L4微扰动模块正常\n")
        return True

    except Exception as e:
        print(f"\n❌ L4微扰动模块异常: {e}\n")
        return False


def test_term_protector():
    """测试术语保护"""
    print("="*60)
    print("测试 3: 术语保护模块")
    print("="*60)

    try:
        from term_protector import ComprehensiveProtector

        sample = (
            "本研究使用CNN和RNN进行深度学习。"
            "实验在TensorFlow框架上实现，使用了BERT模型。"
            "数据集包含10000个样本，准确率达到95.6%。"
            "相关研究[1,2,3]表明，该方法优于传统方法。"
            "训练时间为3.5小时，模型大小为256MB。"
        )

        print("\n原文：")
        print(sample)

        protector = ComprehensiveProtector()
        protected, placeholders = protector.protect_all(sample)

        print("\n保护后（占位符）：")
        print(protected)

        print("\n提取的术语：")
        all_terms = []
        for category, phs in placeholders.items():
            terms = list(phs.values())
            if terms:
                print(f"  {category}: {', '.join(terms)}")
                all_terms.extend(terms)

        # 模拟改写
        def mock_rewriter(text):
            return text.replace("使用", "采用").replace("进行", "开展")

        final = protector.protect_and_rewrite(sample, mock_rewriter)
        print("\n改写后（术语已还原）：")
        print(final)

        # 验证术语是否完整保留
        all_preserved = all(term in final for term in all_terms)
        if all_preserved:
            print("\n✅ 术语保护模块正常（所有术语已保留）\n")
            return True
        else:
            print("\n⚠️ 部分术语未保留\n")
            return False

    except Exception as e:
        print(f"\n❌ 术语保护模块异常: {e}\n")
        return False


def test_integration():
    """测试集成流程"""
    print("="*60)
    print("测试 4: 完整流程集成")
    print("="*60)

    try:
        from term_protector import ComprehensiveProtector
        from enhanced_style_injector import inject_enhanced
        from l4_micro_perturbation import micro_perturbation

        sample = (
            "综上所述，本研究使用CNN进行深度学习。"
            "首先，在TensorFlow上实现了模型。"
            "实验结果[1,2]表明，准确率达到95.6%。"
            "此外，该方法使用了3个数据集。"
            "然而，仍存在一些局限性。"
        )

        print("\n原文：")
        print(sample)

        # 完整流程
        protector = ComprehensiveProtector()

        def full_pipeline(text):
            # L2+: 增强风格注入
            text = inject_enhanced(text, seed=42, intensity='medium')
            # L4: 微扰动
            text = micro_perturbation(text, seed=42, intensity='medium')
            return text

        result = protector.protect_and_rewrite(sample, full_pipeline)

        print("\n完整处理后：")
        print(result)

        # 验证关键术语
        key_terms = ['CNN', 'TensorFlow', '[1,2]', '95.6%', '3个']
        preserved = [term for term in key_terms if term in result]

        print(f"\n术语保留情况：{len(preserved)}/{len(key_terms)}")
        for term in key_terms:
            status = "✓" if term in result else "✗"
            print(f"  {status} {term}")

        if len(preserved) == len(key_terms):
            print("\n✅ 完整流程集成正常\n")
            return True
        else:
            print("\n⚠️ 部分术语未保留\n")
            return False

    except Exception as e:
        print(f"\n❌ 完整流程集成异常: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("  论文助手 v2.0 - 新功能测试")
    print("="*60 + "\n")

    results = []

    # 运行测试
    results.append(("增强版风格注入", test_enhanced_style_injector()))
    results.append(("L4微扰动", test_l4_micro_perturbation()))
    results.append(("术语保护", test_term_protector()))
    results.append(("完整流程集成", test_integration()))

    # 汇总结果
    print("="*60)
    print("  测试结果汇总")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"  {status}  {name}")

    print(f"\n  总计: {passed}/{total} 通过")

    if passed == total:
        print("\n  🎉 所有测试通过！新功能可以正常使用。")
        print("="*60 + "\n")
        return 0
    else:
        print("\n  ⚠️  部分测试失败，请检查相关模块。")
        print("="*60 + "\n")
        return 1


if __name__ == '__main__':
    sys.exit(main())
