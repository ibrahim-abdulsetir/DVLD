from io import BytesIO

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas


def report_pdf(start, end, rows, totals):
    out = BytesIO()
    c = Canvas(out, pagesize=A4)
    w, h = A4
    ink = HexColor("#1c3248")
    muted = HexColor("#53677a")
    c.setTitle("DVLD - Applications by license class")
    c.setFillColor(ink)
    c.rect(0, h - 84, w, 84, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 19)
    c.drawString(36, h - 38, "DVLD Management System")
    c.setFont("Helvetica", 11)
    c.drawString(36, h - 59, "Applications by license class")
    c.setFillColor(muted)
    c.setFont("Helvetica", 10)
    c.drawString(
        36,
        h - 108,
        f"Submitted from {start:%d %b %Y} through {end:%d %b %Y} (inclusive)",
    )
    x = [46, 280, 354, 430, 547]
    y = h - 146
    c.setFillColor(ink)
    c.rect(36, y - 10, w - 72, 28, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(x[0], y, "Class / Vehicle")
    for i, t in enumerate(["Pending", "Completed", "Cancelled", "Total"], 1):
        c.drawRightString(x[i], y, t)
    for i, r in enumerate([*rows, dict(totals, code="", vehicle="All classes")]):
        y -= 30
        c.setFillColor(
            HexColor(
                "#e5edf4" if i == len(rows) else "#f1f5f8" if i % 2 == 0 else "#ffffff"
            )
        )
        c.rect(36, y - 10, w - 72, 30, fill=1, stroke=0)
        c.setFont("Helvetica-Bold" if i == len(rows) else "Helvetica", 11)
        c.setFillColor(ink)
        c.drawString(x[0], y, (r["code"] + "  " + r["vehicle"]).strip())
        for j, k in enumerate(("pending", "completed", "cancelled", "total"), 1):
            c.drawRightString(x[j], y, str(r[k]))
    c.setFillColor(muted)
    c.setFont("Helvetica", 9)
    c.drawString(36, 36, "SBTU Computer Engineering | DVLD")
    c.drawRightString(w - 36, 36, "1")
    c.save()
    return out.getvalue()
