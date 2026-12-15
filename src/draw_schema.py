"""Ulduz sxeminin kodla çəkilmiş variantı (`docs/schema.png`).

`docs/schema.md` faylında eyni sxem Mermaid `erDiagram` kimi də var.
Bu skript sxemi Pillow ilə çəkir ki, şəkil repoda (git-də) saxlanıla bilsin —
tapşırığın tələb etdiyi **əl ilə çəkilmiş** variant isə ayrıca fotoşəkil kimi
əlavə olunmalıdır (bax: `docs/schema.md`).

İstifadə:  python src/draw_schema.py
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config import DOCS, STUDENT_GROUP, STUDENT_NAME, sid_str

W, H = 1500, 950
BG = (247, 248, 250)
INK = (26, 32, 44)
MUTED = (96, 106, 122)

FACT_FILL = (255, 236, 210)
FACT_EDGE = (214, 138, 38)
DIM_FILL = (223, 238, 255)
DIM_EDGE = (40, 110, 190)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    names = ("segoeuib.ttf", "segoeui.ttf") if bold else ("segoeui.ttf", "segoeuib.ttf")
    for name in names:
        for base in (Path("C:/Windows/Fonts"), Path.home() / "AppData/Local/Microsoft/Windows/Fonts"):
            p = base / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


F_TITLE = font(34, True)
F_BOX = font(20, True)
F_COL = font(16)
F_NOTE = font(15)


def box(d: ImageDraw.ImageDraw, xy, title: str, cols: list[str], fill, edge) -> None:
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=10, fill=fill, outline=edge, width=3)
    d.text((x0 + 14, y0 + 10), title, font=F_BOX, fill=INK)
    y = y0 + 40
    for c in cols:
        d.text((x0 + 14, y), c, font=F_COL, fill=INK if not c.startswith("  ") else MUTED)
        y += 22


def line(d: ImageDraw.ImageDraw, p1, p2, label: str = "", dash: bool = False) -> None:
    if dash:
        # sadə tireli xətt
        import math
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        dist = math.hypot(dx, dy)
        n = max(1, int(dist // 12))
        for i in range(n):
            if i % 2:
                continue
            a = (p1[0] + dx * i / n, p1[1] + dy * i / n)
            b = (p1[0] + dx * (i + 1) / n, p1[1] + dy * (i + 1) / n)
            d.line([a, b], fill=MUTED, width=2)
    else:
        d.line([p1, p2], fill=MUTED, width=2)
    if label:
        mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
        d.text((mx - 34, my - 24), label, font=F_NOTE, fill=MUTED)


def main() -> int:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.text((40, 28), "Ulduz sxemi — kinoteatr (DuckDB)", font=F_TITLE, fill=INK)
    d.text((40, 74),
           "Fakt dənəvərliyi: BİR SƏTİR = BİR BİLET SATIŞI (event_id).  "
           "Ölçülər: dim_date, dim_branch, dim_item, dim_person (SCD 2).",
           font=F_NOTE, fill=MUTED)

    fact = (560, 330, 940, 610)
    box(d, fact, "fact_event  (FAKT)", [
        "PK  event_id",
        "FK  date_key     → dim_date",
        "FK  person_sk    → dim_person",
        "FK  item_sk      → dim_item",
        "FK  branch_sk    → dim_branch",
        "     quantity     CHECK 1..20",
        "     unit_price   CHECK > 0",
        "     revenue      CHECK >= 0",
    ], FACT_FILL, FACT_EDGE)

    dim_date = (60, 130, 460, 330)
    box(d, dim_date, "dim_date", [
        "PK  date_key",
        "     year, quarter, month",
        "     month_name, day_of_month",
        "     day_of_week, day_name",
        "     is_weekend, year_month",
    ], DIM_FILL, DIM_EDGE)

    dim_branch = (60, 380, 460, 520)
    box(d, dim_branch, "dim_branch", [
        "PK  branch_sk",
        "UQ  branch_name",
        "     city",
    ], DIM_FILL, DIM_EDGE)

    dim_item = (60, 570, 460, 790)
    box(d, dim_item, "dim_item  (SCD 1)", [
        "PK  item_sk",
        "UQ  item_id",
        "     title",
        "     category  CHECK A..D",
        "     price     CHECK > 0",
    ], DIM_FILL, DIM_EDGE)

    dim_person = (1040, 300, 1440, 640)
    box(d, dim_person, "dim_person  (SCD 2)", [
        "PK  person_sk",
        "     person_id  (natural key)",
        "     name",
        "FK  branch_sk → dim_branch",
        "     plan  CHECK standart|premium",
        "     valid_from, valid_to",
        "     is_current",
        "UQ  (person_id, valid_from)",
        "CK  interval kəsişmir",
    ], DIM_FILL, DIM_EDGE)

    # əlaqələr: 1 ölçü → N fakt
    line(d, (460, 230), (560, 380), "1 : N")
    line(d, (460, 450), (560, 450), "1 : N")
    line(d, (460, 660), (560, 560), "1 : N")
    line(d, (940, 450), (1040, 450), "1 : N")

    note_y = 830
    d.line([(40, note_y - 16), (W - 40, note_y - 16)], fill=(210, 214, 220), width=2)
    d.text((40, note_y),
           "SCD 2: hər dəyişiklik (filial / plan) yeni versiya yaradır; fakt sətri HADİSƏ ANINDAKI versiyaya "
           "(person_sk) bağlanır.", font=F_NOTE, fill=MUTED)
    d.text((40, note_y + 26),
           "Buna görə eyni şəxsin keçmiş satışı sonradan başqa filiala \"köçmür\" — SCD 1 ilə müqayisə: "
           "queries/05_scd2_vs_scd1_branch_revenue.sql", font=F_NOTE, fill=MUTED)

    stamp = f"{STUDENT_NAME} · ID {sid_str()} · qrup {STUDENT_GROUP} · {date.today().isoformat()}"
    d.text((W - 40 - d.textlength(stamp, font=F_NOTE), H - 30), stamp, font=F_NOTE, fill=MUTED)

    DOCS.mkdir(parents=True, exist_ok=True)
    target = DOCS / "schema.png"
    img.save(target)
    print(f"[yazıldı] {target}  ({W}×{H})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
