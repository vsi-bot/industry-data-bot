import io, re, requests, icp, fitz, pytesseract
from PIL import Image
d = icp.daftar()
print("DAFTAR", len(d), sorted(d)[:5], sorted(d)[-5:])
for per in ["2026-10", "2025-06", "2024-05", "2020-05"]:
    u = d.get(per); print("=== ", per, u)
    if not u: continue
    doc = fitz.open(stream=requests.get(u, headers=icp.UA, timeout=90).content, filetype="pdf")
    for i, p in enumerate(list(doc)[:6]):
        tx = re.sub(r"\s+", " ", pytesseract.image_to_string(Image.open(io.BytesIO(p.get_pixmap(dpi=200).tobytes("png"))), lang="ind+eng"))
        for m in re.finditer(r"rata", tx, re.I):
            print("   hal", i + 1, "|", tx[max(0, m.start() - 80):m.start() + 200])
