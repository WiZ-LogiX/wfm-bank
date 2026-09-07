from pathlib import Path
import re
import sys
from pypdf import PdfReader

path = Path(sys.argv[1])
reader = PdfReader(str(path))
out = []
headings = []
for i, page in enumerate(reader.pages, 1):
    text = page.extract_text() or ""
    out.append(f"\n\n===== PAGE {i} =====\n{text}")
    for line in text.splitlines():
        s = re.sub(r"\s+", " ", line).strip()
        if not s or len(s) > 140:
            continue
        if re.match(r"^(\d+(?:\.\d+)*|[A-Z]|[IVX]+)[.) -]", s) or s.isupper() or (len(s.split()) <= 10 and s == s.title()):
            headings.append({"page": i, "text": s})
Path("work/pdf_text.md").write_text("".join(out), encoding="utf-8")
Path("work/pdf_headings.txt").write_text("\n".join(f"p{h['page']}: {h['text']}" for h in headings), encoding="utf-8")
print({"pages": len(reader.pages), "text_chars": sum(len(page.extract_text() or "") for page in reader.pages), "headings_candidates": len(headings)})
