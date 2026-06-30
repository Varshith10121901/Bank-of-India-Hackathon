import os
import re
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

MARKDOWN_PATH = r"C:\Users\HP\AppData\Local\Temp\antigravity_temp_md.md" if not os.path.exists(r"C:\Users\HP\.gemini\antigravity\brain\08ab7366-6577-4a7d-9830-ed4977f8898d\hackathon_submission_report.md") else r"C:\Users\HP\.gemini\antigravity\brain\08ab7366-6577-4a7d-9830-ed4977f8898d\hackathon_submission_report.md"
PDF_PATH = r"D:\Hackathons\Bank of India\submission_report.pdf"

def parse_markdown_to_flowables():
    if not os.path.exists(MARKDOWN_PATH):
        raise FileNotFoundError(f"Markdown file not found at: {MARKDOWN_PATH}")
        
    with open(MARKDOWN_PATH, "r", encoding="utf-8") as f:
        lines = f.readlines()
        
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'MainTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0054a6'),
        spaceAfter=12
    )
    
    h2_style = ParagraphStyle(
        'SubTitle',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=16,
        textColor=colors.HexColor('#ff7300'),
        spaceBefore=14,
        spaceAfter=6,
        keepWithNext=True
    )
    
    h3_style = ParagraphStyle(
        'SubSubTitle',
        parent=styles['Heading3'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#0d1222'),
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True
    )
    
    body_style = ParagraphStyle(
        'BodyText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor('#222222'),
        spaceAfter=6
    )
    
    bullet_style = ParagraphStyle(
        'BulletText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor('#222222'),
        leftIndent=15,
        firstLineIndent=-10,
        spaceAfter=4
    )
    
    table_cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor('#333333')
    )
    
    table_header_style = ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10.5,
        textColor=colors.white
    )

    code_style = ParagraphStyle(
        'CodeBlock',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=6.5,
        leading=8,
        textColor=colors.HexColor('#222222'),
        backColor=colors.HexColor('#fafafa'),
        borderColor=colors.HexColor('#e0e0e0'),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=6,
        spaceAfter=6
    )

    story = []
    
    # Helper to parse inline markdown (bold, links)
    def clean_text(text):
        # Escape XML entities first
        text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        # Bold: **text** -> <b>text</b>
        text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
        # Links: [label](url) -> <a href="\2" color="#0054a6"><u>\1</u></a>
        text = re.sub(r'\[(.*?)\]\((.*?)\)', r'<a href="\2" color="#0054a6"><u>\1</u></a>', text)
        # Clean LaTeX math formatting
        text = text.replace(r"$\tau = 0.35$", "t = 0.35")
        text = text.replace(r"$\tau$", "t")
        text = text.replace(r"$0.45 \times \text{XGBoost} + 0.30 \times \text{Random Forest} + 0.25 \times \text{Isolation Forest}$", "0.45 * XGBoost + 0.30 * Random Forest + 0.25 * Isolation Forest")
        text = text.replace(r"$\sigma$", "Sigma")
        text = text.replace(r"$> 0.8$", "&gt; 0.8")
        text = text.replace(r"$> 2.5\sigma$", "&gt; 2.5 Sigma")
        text = text.replace(r"$> 5.0\sigma$", "&gt; 5.0 Sigma")
        text = text.replace(r"$= 1$", "= 1")
        text = text.replace(r"$> 0.0$", "&gt; 0.0")
        text = text.replace(r"$> 2$", "&gt; 2")
        text = text.replace(r"$> 1000$", "&gt; 1000")
        return text.strip()

    in_table = False
    table_rows = []
    in_code_block = False
    code_lines = []
    
    for line in lines:
        stripped = line.strip()
        
        # 1. Code Blocks / ASCII Art detection
        if line.startswith("```"):
            if in_code_block:
                code_text = "".join(code_lines)
                # Escape XML entities for safety inside Courier Preformatted
                code_text = code_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                story.append(Preformatted(code_text, code_style))
                code_lines = []
                in_code_block = False
            else:
                in_code_block = True
            continue
            
        if in_code_block:
            code_lines.append(line)
            continue

        # 2. Markdown Tables
        if stripped.startswith("|"):
            in_table = True
            # Split and skip empty first/last elements
            parts = [clean_text(p) for p in stripped.split("|")[1:-1]]
            # Skip separator line (e.g. |---|---|)
            if parts and all(re.match(r'^[-:\s]+$', p) for p in parts):
                continue
            table_rows.append(parts)
            continue
        elif in_table:
            if table_rows:
                # Convert strings to Paragraph flowables to allow wrapping
                formatted_rows = []
                for row_idx, row in enumerate(table_rows):
                    formatted_row = []
                    for cell in row:
                        cell_style = table_header_style if row_idx == 0 else table_cell_style
                        formatted_row.append(Paragraph(cell, cell_style))
                    formatted_rows.append(formatted_row)
                
                # Custom column widths based on table content
                first_cell = table_rows[0][0].lower()
                num_cols = len(table_rows[0])
                
                if "metric" in first_cell or "evaluation" in first_cell:
                    col_widths = [130, 60, 310]  # 3 columns
                elif "category" in first_cell:
                    col_widths = [105, 55, 75, 195, 70]  # 5 columns
                elif "property" in first_cell or "file" in first_cell:
                    col_widths = [140, 360]  # 2 columns
                else:
                    col_widths = [500 // num_cols] * num_cols
                
                t = Table(formatted_rows, colWidths=col_widths)
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0054a6')),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('VALIGN', (0,0), (-1,-1), 'TOP'),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e0e0e0')),
                    ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f7f9fc')]),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                    ('TOPPADDING', (0,0), (-1,-1), 5),
                ]))
                story.append(t)
                story.append(Spacer(1, 8))
                
            table_rows = []
            in_table = False
            
        if not stripped:
            continue
            
        # 3. Math Block Equations
        if stripped.startswith("$$") or (stripped.startswith("$$\\text") and stripped.endswith("$$")):
            formula = stripped.replace("$$", "")
            # LaTeX math clean up
            formula = formula.replace(r"\text", "").replace("{", "").replace("}", "")
            formula = formula.replace(r"\times", "x").replace(r"\cdot", "*").replace(r"\tau", "t").replace(r"\sigma", "Sigma")
            
            formula_style = ParagraphStyle(
                'Formula',
                parent=styles['Normal'],
                fontName='Helvetica-BoldOblique',
                fontSize=9.5,
                leading=13.5,
                alignment=1,  # Centered
                spaceBefore=8,
                spaceAfter=8,
                textColor=colors.HexColor('#0054a6')
            )
            story.append(Paragraph(formula, formula_style))
            continue

        # 4. Standard Headings, Bullet Lists, and Paragraphs
        if stripped.startswith("# "):
            story.append(Paragraph(clean_text(stripped[2:]), title_style))
            story.append(Spacer(1, 4))
        elif stripped.startswith("## "):
            story.append(Paragraph(clean_text(stripped[3:]), h2_style))
        elif stripped.startswith("### "):
            story.append(Paragraph(clean_text(stripped[4:]), h3_style))
        elif stripped.startswith("* ") or stripped.startswith("- "):
            item_text = clean_text(stripped[2:])
            story.append(Paragraph(f"&bull; {item_text}", bullet_style))
        elif re.match(r'^\d+\.\s', stripped):
            match = re.match(r'^(\d+\.\s)(.*)', stripped)
            num = match.group(1)
            item_text = clean_text(match.group(2))
            story.append(Paragraph(f"<b>{num}</b> {item_text}", bullet_style))
        elif stripped.startswith("> "):
            clean_q = clean_text(stripped[2:])
            if "[!" in clean_q:
                clean_q = re.sub(r'\[\!.*?\]', '', clean_q).strip()
            story.append(Paragraph(f"<i>{clean_q}</i>", ParagraphStyle('Quote', parent=body_style, leftIndent=12, textColor=colors.HexColor('#555555'))))
        elif stripped == "---":
            story.append(Spacer(1, 4))
            hr = Table([['']], colWidths=[500], rowHeights=[1])
            hr.setStyle(TableStyle([
                ('LINEBELOW', (0,0), (-1,0), 0.5, colors.HexColor('#e0e0e0')),
                ('BOTTOMPADDING', (0,0), (-1,-1), 0),
                ('TOPPADDING', (0,0), (-1,-1), 0),
            ]))
            story.append(hr)
            story.append(Spacer(1, 4))
        else:
            story.append(Paragraph(clean_text(stripped), body_style))
            
    return story

def add_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(colors.HexColor('#555555'))
    canvas.drawString(54, 30, "Mule Hunter Core — Architecture Blueprint & Compliance Analysis Engine")
    canvas.drawRightString(doc.pagesize[0] - 54, 30, f"Page {doc.page}")
    
    canvas.setStrokeColor(colors.HexColor('#e0e0e0'))
    canvas.setLineWidth(0.5)
    canvas.line(54, 42, doc.pagesize[0] - 54, 42)
    canvas.restoreState()

def main():
    print("[+] Reading markdown report and parsing content...")
    try:
        story = parse_markdown_to_flowables()
        
        print(f"[+] Creating PDF document template: {PDF_PATH}")
        doc = SimpleDocTemplate(PDF_PATH, pagesize=letter,
                                rightMargin=54, leftMargin=54,
                                topMargin=54, bottomMargin=54)
                                
        doc.build(story, onFirstPage=add_footer, onLaterPages=add_footer)
        print(f"[+] PDF generated successfully at: {PDF_PATH}")
    except Exception as e:
        print(f"[!] Error generating PDF: {e}")

if __name__ == "__main__":
    main()
