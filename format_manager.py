"""
文档格式记录与恢复模块
先记住原文每个段落的格式，改写完文本后再套用目标格式
"""

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from copy import deepcopy
import json


class FormatManager:
    def __init__(self):
        self.original_formats = []   # 原文格式记录
        self.paragraphs_data = []    # 段落数据（文本 + 格式 + 是否含图）

    def snapshot(self, doc_path):
        """
        第一步：读取文档，记录每个段落的格式和文本
        返回全部段落列表（含 skip 标记，由调用方决定过滤逻辑）
        """
        doc = Document(doc_path)
        self.paragraphs_data = []

        for i, para in enumerate(doc.paragraphs):
            has_image = self._has_images(para)
            fmt = self._capture_format(para)
            self.paragraphs_data.append({
                'index': i,
                'text': para.text,
                'has_image': has_image,
                'format': fmt,
                'skip': has_image or len(para.text.strip()) < 10
            })

        return self.paragraphs_data

    def _capture_format(self, para):
        """捕获段落的完整格式信息"""
        fmt = {
            'style_name': para.style.name,
            'alignment': para.paragraph_format.alignment,
            'first_line_indent': para.paragraph_format.first_line_indent,
            'left_indent': para.paragraph_format.left_indent,
            'right_indent': para.paragraph_format.right_indent,
            'space_before': para.paragraph_format.space_before,
            'space_after': para.paragraph_format.space_after,
            'line_spacing': para.paragraph_format.line_spacing,
            'line_spacing_rule': para.paragraph_format.line_spacing_rule,
            'runs': []
        }

        for run in para.runs:
            run_fmt = {
                'text': run.text,
                'bold': run.bold,
                'italic': run.italic,
                'underline': run.underline,
                'font_size': run.font.size,
                'font_name': run.font.name,
                'font_color': run.font.color.rgb if run.font.color and run.font.color.type else None,
            }
            fmt['runs'].append(run_fmt)

        return fmt

    def _has_images(self, para):
        """检测段落是否含图片/表格/特殊对象"""
        xml = para._element.xml
        return any(tag in xml for tag in ['w:drawing', 'w:pict', 'w:object', 'mc:AlternateContent'])

    def apply_rewritten_text(self, doc_path, rewritten_map, output_path):
        """
        第三步：将改写后的文本写回文档，严格保留原格式。

        策略：保留段落里第一个 run 的全部格式（字体、字号、颜色、加粗等），
              把新文本写进第一个 run，其余 run 仅保留为空文本（避免 XML 结构断裂）。
              这比"删掉多余 run"更安全：原段落如果有混合样式，至少不会丢 run 节点。
        """
        doc = Document(doc_path)

        for i, para in enumerate(doc.paragraphs):
            if i not in rewritten_map:
                continue

            new_text = rewritten_map[i]

            # 跳过含图片的段落
            if self._has_images(para):
                continue

            if para.runs:
                # 把新文本放进第一个 run，保留它的全部样式
                para.runs[0].text = new_text
                # 其余 run 清空文本，但保留节点（保留段落整体的 XML 结构）
                for run in para.runs[1:]:
                    run.text = ''
            else:
                para.text = new_text

        doc.save(output_path)
        return output_path

    def apply_school_template(self, doc_path, template_config, output_path):
        """
        第四步（可选）：在改写完成后，套用学校模板格式
        template_config: 学校格式要求的配置字典
        """
        doc = Document(doc_path)

        for para in doc.paragraphs:
            # 跳过含图的段落
            if self._has_images(para):
                continue

            style = para.style.name

            # 根据样式类型套用模板格式
            if any(k in style for k in ['Normal', '正文', 'Body']):
                self._apply_body_format(para, template_config.get('body', {}))

            elif any(k in style for k in ['Heading 1', '标题 1', '一级']):
                self._apply_heading_format(para, template_config.get('heading1', {}))

            elif any(k in style for k in ['Heading 2', '标题 2', '二级']):
                self._apply_heading_format(para, template_config.get('heading2', {}))

            elif any(k in style for k in ['Heading 3', '标题 3', '三级']):
                self._apply_heading_format(para, template_config.get('heading3', {}))

        doc.save(output_path)
        return output_path

    def _apply_body_format(self, para, cfg):
        """套用正文格式"""
        if not cfg:
            return

        pf = para.paragraph_format
        if cfg.get('line_spacing'):
            pf.line_spacing = Pt(cfg['line_spacing'])
        if cfg.get('first_line_indent') is not None:
            pf.first_line_indent = Cm(cfg['first_line_indent'])
        if cfg.get('space_before') is not None:
            pf.space_before = Pt(cfg['space_before'])
        if cfg.get('space_after') is not None:
            pf.space_after = Pt(cfg['space_after'])
        if cfg.get('alignment') == 'justify':
            pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        for run in para.runs:
            if cfg.get('font_name'):
                run.font.name = cfg['font_name']
                run._element.rPr.rFonts.set(qn('w:eastAsia'), cfg['font_name'])
            if cfg.get('font_size'):
                run.font.size = Pt(cfg['font_size'])

    def _apply_heading_format(self, para, cfg):
        """套用标题格式"""
        if not cfg:
            return

        pf = para.paragraph_format
        if cfg.get('space_before') is not None:
            pf.space_before = Pt(cfg['space_before'])
        if cfg.get('space_after') is not None:
            pf.space_after = Pt(cfg['space_after'])
        if cfg.get('alignment') == 'center':
            pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif cfg.get('alignment') == 'left':
            pf.alignment = WD_ALIGN_PARAGRAPH.LEFT

        for run in para.runs:
            if cfg.get('font_name'):
                run.font.name = cfg['font_name']
                run._element.rPr.rFonts.set(qn('w:eastAsia'), cfg['font_name'])
            if cfg.get('font_size'):
                run.font.size = Pt(cfg['font_size'])
            if cfg.get('bold') is not None:
                run.font.bold = cfg['bold']
