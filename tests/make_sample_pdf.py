"""テスト用の 2 段組み論文風 PDF を作る（見出し・本文・数式・References を含む）。

使い方: python3 tests/make_sample_pdf.py  → tests/sample.pdf
必要なもの: pip install reportlab
"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

OUT = Path(__file__).with_name("sample.pdf")

s = getSampleStyleSheet()
body = s["BodyText"]
body.fontSize, body.leading, body.firstLineIndent, body.alignment = 9.5, 12, 10, 4
W, H = A4
margin, gap = 50, 18
col = (W - 2 * margin - gap) / 2
frames = [Frame(margin, margin, col, H - 2 * margin, id="L"),
          Frame(margin + col + gap, margin, col, H - 2 * margin, id="R")]
doc = BaseDocTemplate(str(OUT), pagesize=A4, pageTemplates=[PageTemplate(frames=frames)])

txt = ("Large language models have shown remarkable ability in machine translation. However, small models "
       "running on consumer laptops still struggle with domain-specific terminology. ")
story = [Paragraph("Abstract", s["Heading3"]), Paragraph(txt * 3, body), Paragraph("1 Introduction", s["Heading3"])]
for i in range(9):
    story.append(Paragraph(f"Paragraph {i + 1}. " + txt * (2 + i % 3)
                           + "We evaluate the attention mechanism against a strong baseline.", body))
story += [Paragraph("E = mc^2 + x_i", body),
          Paragraph("References", s["Heading3"]),
          Paragraph("[1] A. Author. A paper. 2024.", body)]
doc.build(story)
print("wrote", OUT)
