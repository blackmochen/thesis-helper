"""
Word文档处理模块
负责读取、修改Word文档的内容和格式
"""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import os


class DocxProcessor:
    def __init__(self, file_path):
        """初始化文档处理器"""
        self.file_path = file_path
        self.doc = Document(file_path)

    def extract_text_by_paragraphs(self):
        """提取文档中的所有段落文本，跳过包含图片的段落"""
        paragraphs = []
        actual_index = 0
        for para in self.doc.paragraphs:
            # 跳过空段落
            if not para.text.strip():
                actual_index += 1
                continue

            # 跳过包含图片的段落
            if self._has_images_or_objects(para):
                actual_index += 1
                continue

            # 跳过表格标题、图片标题等
            if any(keyword in para.text for keyword in ['图', '表', 'Figure', 'Table']):
                if len(para.text) < 50:  # 标题通常较短
                    actual_index += 1
                    continue

            paragraphs.append({
                'text': para.text,
                'style': para.style.name,
                'index': actual_index
            })
            actual_index += 1

        return paragraphs

    def _has_images_or_objects(self, para):
        """检查段落是否包含图片或其他对象"""
        # 检查是否有图片
        for run in para.runs:
            if run._element.xpath('.//w:drawing') or run._element.xpath('.//w:pict'):
                return True
        return False

    def replace_paragraph_text(self, para_index, new_text):
        """替换指定段落的文本，完全保留原有格式"""
        if para_index < len(self.doc.paragraphs):
            para = self.doc.paragraphs[para_index]

            # 如果段落包含图片或其他对象，跳过
            if self._has_images_or_objects(para):
                return False

            # 保存原有的所有runs的格式
            if len(para.runs) > 0:
                # 清空所有runs的文本但保留第一个run
                first_run = para.runs[0]

                # 删除其他runs
                for i in range(len(para.runs) - 1, 0, -1):
                    para._element.remove(para.runs[i]._element)

                # 在第一个run中设置新文本，保留其格式
                first_run.text = new_text
            else:
                # 如果没有runs，直接设置文本
                para.text = new_text

            return True

    def apply_standard_format(self, template_config=None):
        """应用标准格式"""
        # 设置默认字体和段落格式
        for para in self.doc.paragraphs:
            # 正文格式
            if para.style.name == 'Normal' or '正文' in para.style.name:
                self._format_body_paragraph(para)
            # 标题格式
            elif 'Heading' in para.style.name or '标题' in para.style.name:
                self._format_heading_paragraph(para)

    def _format_body_paragraph(self, para):
        """格式化正文段落"""
        para.paragraph_format.line_spacing = 1.5  # 1.5倍行距
        para.paragraph_format.space_before = Pt(0)
        para.paragraph_format.space_after = Pt(0)
        para.paragraph_format.first_line_indent = Inches(0.5)  # 首行缩进2字符

        for run in para.runs:
            run.font.name = '宋体'
            run.font.size = Pt(12)
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    def _format_heading_paragraph(self, para):
        """格式化标题段落"""
        para.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        para.paragraph_format.space_before = Pt(12)
        para.paragraph_format.space_after = Pt(6)

        for run in para.runs:
            run.font.name = '黑体'
            run.font.bold = True
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')

    def save(self, output_path):
        """保存文档"""
        self.doc.save(output_path)
        return output_path
