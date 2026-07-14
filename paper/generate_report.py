import os
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement

def set_font(run, font_name='宋体', font_size=12, bold=False, italic=False, color=None):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    run.font.size = Pt(font_size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)

def add_heading(doc, text, level):
    heading = doc.add_heading(text, level=level)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    for run in heading.runs:
        font_size = {1: 18, 2: 16, 3: 14, 4: 12}[level]
        set_font(run, '黑体', font_size, bold=True)
    return heading

def add_paragraph(doc, text, font_name='宋体', font_size=12, first_line_indent=True, spacing_after=6):
    p = doc.add_paragraph()
    if first_line_indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(spacing_after)
    run = p.add_run(text)
    set_font(run, font_name, font_size)
    return p

def add_table(doc, data, caption=None, is_three_line=True):
    if len(data) < 2:
        return None
    
    rows = len(data)
    cols = len(data[0])
    
    if caption:
        p_caption = doc.add_paragraph()
        p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_caption = p_caption.add_run(f"表 {caption}")
        set_font(run_caption, '宋体', 10)
        p_caption.paragraph_format.space_after = Pt(6)
    
    table = doc.add_table(rows=rows, cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    
    for i, row in enumerate(data):
        for j, cell in enumerate(row):
            table.cell(i, j).text = str(cell)
            for paragraph in table.cell(i, j).paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    set_font(run, '宋体', 11)
    
    if is_three_line:
        set_three_line_table(table)
    
    return table

def set_three_line_table(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    
    tblBorders = OxmlElement('w:tblBorders')
    
    top_border = OxmlElement('w:top')
    top_border.set(qn('w:val'), 'single')
    top_border.set(qn('w:sz'), '24')
    top_border.set(qn('w:space'), '0')
    top_border.set(qn('w:color'), '000000')
    tblBorders.append(top_border)
    
    bottom_border = OxmlElement('w:bottom')
    bottom_border.set(qn('w:val'), 'single')
    bottom_border.set(qn('w:sz'), '24')
    bottom_border.set(qn('w:space'), '0')
    bottom_border.set(qn('w:color'), '000000')
    tblBorders.append(bottom_border)
    
    h_border = OxmlElement('w:insideH')
    h_border.set(qn('w:val'), 'single')
    h_border.set(qn('w:sz'), '12')
    h_border.set(qn('w:space'), '0')
    h_border.set(qn('w:color'), '000000')
    tblBorders.append(h_border)
    
    v_border = OxmlElement('w:insideV')
    v_border.set(qn('w:val'), 'nil')
    tblBorders.append(v_border)
    
    start_border = OxmlElement('w:start')
    start_border.set(qn('w:val'), 'nil')
    tblBorders.append(start_border)
    
    end_border = OxmlElement('w:end')
    end_border.set(qn('w:val'), 'nil')
    tblBorders.append(end_border)
    
    tblPr.append(tblBorders)

def add_image_placeholder(doc, caption):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    p_border = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')
    bottom.set(qn('w:color'), '999999')
    p_border.append(bottom)
    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:sz'), '12')
    top.set(qn('w:color'), '999999')
    p_border.append(top)
    left = OxmlElement('w:left')
    left.set(qn('w:val'), 'single')
    left.set(qn('w:sz'), '12')
    left.set(qn('w:color'), '999999')
    p_border.append(left)
    right = OxmlElement('w:right')
    right.set(qn('w:val'), 'single')
    right.set(qn('w:sz'), '12')
    right.set(qn('w:color'), '999999')
    p_border.append(right)
    
    p_para = p._element
    pPr = p_para.get_or_add_pPr()
    pPr.append(p_border)
    
    run = p.add_run(f"【此处插入图 {caption}】")
    set_font(run, '宋体', 12, color=(153, 153, 153))
    
    p_caption = doc.add_paragraph()
    p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_caption = p_caption.add_run(f"图 {caption}")
    set_font(run_caption, '宋体', 10)
    
    return p

def add_equation(doc, latex_text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    run = p.add_run(latex_text)
    set_font(run, 'Times New Roman', 12, italic=True)
    
    return p

def parse_markdown_to_docx(doc, markdown_text):
    lines = markdown_text.split('\n')
    i = 0
    
    while i < len(lines):
        line = lines[i].strip()
        
        if line.startswith('# '):
            title = line[2:].strip()
            add_heading(doc, title, level=1)
            i += 1
        
        elif line.startswith('## '):
            title = line[3:].strip()
            add_heading(doc, title, level=2)
            i += 1
        
        elif line.startswith('### '):
            title = line[4:].strip()
            add_heading(doc, title, level=3)
            i += 1
        
        elif line.startswith('#### '):
            title = line[5:].strip()
            add_heading(doc, title, level=4)
            i += 1
        
        elif line.startswith('**') and line.endswith('**'):
            text = line[2:-2].strip()
            p = doc.add_paragraph()
            p.paragraph_format.first_line_indent = Cm(0.74)
            run = p.add_run(text)
            set_font(run, '宋体', 12, bold=True)
            i += 1
        
        elif line.startswith('$$') and line.endswith('$$'):
            latex_text = line[2:-2].strip()
            add_equation(doc, latex_text)
            i += 1
        
        elif line.startswith('|'):
            table_data = []
            table_start = i
            while i < len(lines) and lines[i].strip().startswith('|'):
                row = [cell.strip() for cell in lines[i].strip().split('|')[1:-1]]
                if row and not all(cell == '---' for cell in row):
                    table_data.append(row)
                i += 1
            if len(table_data) >= 2:
                add_table(doc, table_data)
            else:
                i = table_start + 1
        
        elif line.startswith('**图片描述'):
            match = re.search(r'图(\d+-\d+)：(.+)', line)
            if match:
                figure_num = match.group(1)
                figure_title = match.group(2)
                add_image_placeholder(doc, f"{figure_num}：{figure_title}")
            i += 1
        
        elif line.startswith('```'):
            code_block = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                code_block.append(lines[i])
                i += 1
            if code_block:
                p = doc.add_paragraph()
                run = p.add_run('\n'.join(code_block))
                set_font(run, 'Consolas', 10)
                p.paragraph_format.line_spacing = 1.0
            i += 1
        
        elif line.startswith('- ') or line.startswith('• '):
            p = doc.add_paragraph(style='List Bullet')
            run = p.add_run(line[2:].strip())
            set_font(run, '宋体', 12)
            i += 1
        
        elif line.startswith('---'):
            i += 1
        
        elif line:
            add_paragraph(doc, line)
            i += 1
        
        else:
            i += 1

def add_table_of_contents(doc):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run('目　　录')
    set_font(run, '黑体', 16, bold=True)
    
    doc.add_paragraph()
    
    toc_paragraph = doc.add_paragraph()
    field_code = '{ TOC \\o "1-2" \\h \\z \\u }'
    run = toc_paragraph.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    run._element.append(fldChar1)
    
    instrText = OxmlElement('w:instrText')
    instrText.text = field_code
    run._element.append(instrText)
    
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'end')
    run._element.append(fldChar2)
    
    doc.add_page_break()

def create_document():
    doc = Document()
    
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    
    style = doc.styles['Normal']
    font = style.font
    font.name = '宋体'
    font.size = Pt(12)
    
    return doc

def main():
    report_path = r'p:\claude\claudecode\CircleMind\paper\output\完整报告.md'
    output_path = r'p:\claude\claudecode\CircleMind\paper\output\完整报告.docx'
    
    with open(report_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    doc = create_document()
    
    doc.add_paragraph()
    
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title.add_run('长沙市环保大道—金海路沿线五个连续信号交叉口\n干线协调绿波优化设计')
    set_font(title_run, '黑体', 22, bold=True)
    title.paragraph_format.space_after = Pt(20)
    
    doc.add_paragraph()
    doc.add_paragraph()
    doc.add_paragraph()
    
    doc.add_page_break()
    
    add_table_of_contents(doc)
    
    parse_markdown_to_docx(doc, content)
    
    doc.save(output_path)
    print(f"Word文档已生成: {output_path}")

if __name__ == '__main__':
    main()
