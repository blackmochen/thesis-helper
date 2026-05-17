"""
对比文档生成模块
生成包含原文和改写后对照的 Word 文档
- 删除的文字：红色删除线
- 新增的文字：蓝色下划线
- 未变文字：正常显示
"""

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import difflib


RED = RGBColor(0xC0, 0x00, 0x00)
BLUE = RGBColor(0x00, 0x60, 0xC0)
GRAY = RGBColor(0x80, 0x80, 0x80)
BLACK = RGBColor(0x00, 0x00, 0x00)


class ComparisonGenerator:
    """生成对比版文档"""

    def generate(self, original_path, rewritten_map, output_path, title="论文修改对比"):
        """
        生成对比文档
        original_path: 原文档路径
        rewritten_map: {para_index: new_text} 改写映射
        output_path: 输出路径
        """
        src_doc = Document(original_path)
        out_doc = Document()

        # 设置默认字体为宋体
        style = out_doc.styles['Normal']
        style.font.name = '宋体'
        style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        style.font.size = Pt(11)

        # 标题
        title_para = out_doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(title)
        title_run.bold = True
        title_run.font.size = Pt(18)
        title_run.font.name = '黑体'
        title_run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

        # 图例说明
        legend = out_doc.add_paragraph()
        legend.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._add_colored_run(legend, "图例：", BLACK, bold=True)
        self._add_colored_run(legend, "红色删除线=删除的内容", RED, strike=True)
        self._add_colored_run(legend, "  ", BLACK)
        self._add_colored_run(legend, "蓝色下划线=新增的内容", BLUE, underline=True)
        self._add_colored_run(legend, "  ", BLACK)
        self._add_colored_run(legend, "灰色=未修改", GRAY)

        # 分隔线
        out_doc.add_paragraph("=" * 40).alignment = WD_ALIGN_PARAGRAPH.CENTER

        # 统计
        stats = {'modified': 0, 'unchanged': 0, 'skipped': 0, 'total_orig': 0, 'total_new': 0}

        # 遍历原文段落
        modified_count = 0
        for i, src_para in enumerate(src_doc.paragraphs):
            orig_text = src_para.text
            if not orig_text.strip():
                continue

            if i in rewritten_map:
                new_text = rewritten_map[i]
                if orig_text == new_text:
                    # 未变
                    self._add_unchanged_paragraph(out_doc, orig_text, i + 1)
                    stats['unchanged'] += 1
                else:
                    # 变了，生成对比
                    modified_count += 1
                    self._add_diff_paragraph(out_doc, orig_text, new_text, modified_count)
                    stats['modified'] += 1
                    stats['total_orig'] += len(orig_text)
                    stats['total_new'] += len(new_text)
            else:
                # 跳过（图片/短文本）
                self._add_skipped_paragraph(out_doc, orig_text)
                stats['skipped'] += 1

        # 尾部统计信息
        out_doc.add_paragraph()
        out_doc.add_paragraph("=" * 40).alignment = WD_ALIGN_PARAGRAPH.CENTER

        stats_para = out_doc.add_paragraph()
        stats_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._add_colored_run(stats_para, "【修改统计】", BLACK, bold=True, size=14)

        info = out_doc.add_paragraph()
        info.alignment = WD_ALIGN_PARAGRAPH.LEFT
        self._add_colored_run(info, f"已修改段落：{stats['modified']}\n", BLACK)
        self._add_colored_run(info, f"未修改段落：{stats['unchanged']}\n", BLACK)
        self._add_colored_run(info, f"跳过段落（图片/短文本）：{stats['skipped']}\n", BLACK)
        self._add_colored_run(info, f"原文总字数（修改部分）：{stats['total_orig']}\n", BLACK)
        self._add_colored_run(info, f"新版总字数（修改部分）：{stats['total_new']}\n", BLACK)
        if stats['total_orig'] > 0:
            change_rate = (stats['total_new'] - stats['total_orig']) / stats['total_orig'] * 100
            self._add_colored_run(info, f"字数变化：{change_rate:+.1f}%", BLACK)

        out_doc.save(output_path)
        return output_path, stats

    def _add_diff_paragraph(self, doc, orig, new, num):
        """添加一个对比段落"""
        # 段落编号
        num_para = doc.add_paragraph()
        self._add_colored_run(num_para, f"【段落 {num}】", BLACK, bold=True)

        # 使用 difflib 计算差异
        para = doc.add_paragraph()
        para.paragraph_format.line_spacing = 1.5

        matcher = difflib.SequenceMatcher(None, orig, new)
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            if op == 'equal':
                self._add_colored_run(para, orig[i1:i2], BLACK)
            elif op == 'delete':
                self._add_colored_run(para, orig[i1:i2], RED, strike=True)
            elif op == 'insert':
                self._add_colored_run(para, new[j1:j2], BLUE, underline=True)
            elif op == 'replace':
                self._add_colored_run(para, orig[i1:i2], RED, strike=True)
                self._add_colored_run(para, new[j1:j2], BLUE, underline=True)

        doc.add_paragraph()  # 空行

    def _add_unchanged_paragraph(self, doc, text, num):
        """未修改段落（灰色显示）"""
        para = doc.add_paragraph()
        para.paragraph_format.line_spacing = 1.5
        self._add_colored_run(para, f"[未修改] ", GRAY, bold=True)
        self._add_colored_run(para, text, GRAY)

    def _add_skipped_paragraph(self, doc, text):
        """跳过的段落（灰色显示）"""
        para = doc.add_paragraph()
        para.paragraph_format.line_spacing = 1.5
        self._add_colored_run(para, f"[跳过] ", GRAY, bold=True)
        self._add_colored_run(para, text[:80] + ("..." if len(text) > 80 else ""), GRAY)

    def _add_colored_run(self, para, text, color, bold=False, underline=False, strike=False, size=None):
        """添加带格式的文本片段"""
        if not text:
            return
        run = para.add_run(text)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        if size:
            run.font.size = Pt(size)
        run.font.color.rgb = color
        if bold:
            run.bold = True
        if underline:
            run.font.underline = True
        if strike:
            # 添加删除线
            rPr = run._element.get_or_add_rPr()
            strike_elem = rPr.makeelement(qn('w:strike'), {qn('w:val'): 'true'})
            rPr.append(strike_elem)
