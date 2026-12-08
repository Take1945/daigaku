"""report.docx の本文文字数（空白・改行を除く）をカウントする。

表紙・目次・図表キャプション・コード例・参考資料を除いた「本文」と、
文書全体（段落＋表）の両方を表示し、本文が 5,000 文字以上かを検証する。
"""
import re
import sys
from pathlib import Path

from docx import Document

path = Path(__file__).resolve().parent.parent / "report.docx"
doc = Document(path)

body, started, in_refs = [], False, False
for p in doc.paragraphs:
    text = p.text.strip()
    if p.style.name == "Heading 1":
        started = text.startswith("第1章") or started
        in_refs = text == "参考資料"
        continue
    if not started or in_refs or p.style.name == "Caption" or not text:
        continue
    body.append(text)

table_texts = []
for t in doc.tables:
    cells = [c.text for row in t.rows for c in row.cells]
    if len(t.columns) == 1:      # コード例は本文に含めない
        continue
    table_texts.extend(cells)

strip = lambda s: re.sub(r"\s", "", s)
body_chars = sum(len(strip(s)) for s in body)
table_chars = sum(len(strip(s)) for s in table_texts)
all_chars = sum(len(strip(p.text)) for p in doc.paragraphs) + table_chars

print(f"本文段落（第1章〜第6章、見出し・キャプション・参考資料・表を除く）: {body_chars:,} 文字")
print(f"表中のテキスト（コード例を除く）                               : {table_chars:,} 文字")
print(f"本文＋表                                                       : {body_chars + table_chars:,} 文字")
print(f"文書全体（段落＋表）                                           : {all_chars:,} 文字")
ok = body_chars >= 5000
print("判定:", "OK（5,000文字以上）" if ok else "NG（5,000文字未満）")
sys.exit(0 if ok else 1)
