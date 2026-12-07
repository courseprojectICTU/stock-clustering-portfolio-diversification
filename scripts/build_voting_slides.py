"""
Tạo bộ slide PowerPoint 10 trang (16:9), siêu ngắn gọn theo khung 5W2H:
1. Trang bìa (5W2H tổng quan)
2. WHY & WHAT: 3 phương pháp kết hợp mô hình tiêu biểu
3. WHAT & WHY: Voting / Consensus Clustering trong phân cụm
4. HOW - Bước 1: Chạy 5 thuật toán khác loại trên cùng dữ liệu
5. HOW - Bước 2: So sánh từng cặp & tính mức đồng thuận C_ij (dữ liệu thật)
6. HOW - Bước 3: Ma trận đồng thuận N x N (kèm hình thực nghiệm)
7. HOW - Bước 4: Chuyển khoảng cách & phân cụm lần cuối
8. HOW MUCH: Kết quả 10 cụm cuối cùng từ Consensus Clustering
9. HOW WELL: So sánh luồng cũ (Mốc 2 / Bagging) vs Voting / Consensus Clustering
10. SO WHAT & WHEN: Tổng kết 5W2H & bài học rút ra
"""

from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

OUT_PATH = Path("reports/Voting_Consensus_Clustering_10_Slides.pptx")
IMG_CONS = Path("docs/report/images/hinh_voting_consensus_matrix.png")

# Bảng màu thống nhất (Modern Navy & Slate)
NAVY = RGBColor(15, 23, 42)        # #0F172A
BLUE = RGBColor(37, 99, 235)       # #2563EB
INDIGO = RGBColor(79, 70, 229)     # #4F46E5
EMERALD = RGBColor(5, 150, 105)    # #059669
AMBER = RGBColor(217, 119, 6)      # #D97706
RED = RGBColor(220, 38, 38)        # #DC2626
SLATE = RGBColor(71, 85, 105)      # #475569
LIGHT_BG = RGBColor(248, 250, 252) # #F8FAFC
CARD_BG = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)   # #CBD5E1
BLUE_SOFT = RGBColor(239, 246, 255)
EMERALD_SOFT = RGBColor(236, 253, 245)
AMBER_SOFT = RGBColor(255, 251, 235)
INDIGO_SOFT = RGBColor(238, 242, 255)
WHITE = RGBColor(255, 255, 255)

FONT_MAIN = "Segoe UI"


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, badge_text, title_text, slide_num, badge_color=BLUE):
    # Top thin accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = badge_color
    bar.line.fill.background()

    # 5W2H pill badge
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(0.26), Inches(2.55), Inches(0.36))
    pill.fill.solid()
    pill.fill.fore_color.rgb = badge_color
    pill.line.fill.background()
    tf = pill.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = badge_text
    r.font.name = FONT_MAIN
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = WHITE

    # Slide title
    tb = slide.shapes.add_textbox(Inches(3.25), Inches(0.20), Inches(8.8), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = Inches(0)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    r.font.name = FONT_MAIN
    r.font.size = Pt(22)
    r.font.bold = True
    r.font.color.rgb = NAVY

    # Slide number
    nb = slide.shapes.add_textbox(Inches(12.0), Inches(0.24), Inches(0.8), Inches(0.4))
    p = nb.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = f"{slide_num:02d}/10"
    r.font.name = FONT_MAIN
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = SLATE

    # Divider line
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.55), Inches(0.82), Inches(12.23), Inches(0.02))
    line.fill.solid()
    line.fill.fore_color.rgb = BORDER
    line.line.fill.background()


def add_card(slide, left, top, width, height, title=None, bullets=None, fill_color=CARD_BG, accent_color=BLUE, title_size=15, body_size=13):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.04
    card.fill.solid()
    card.fill.fore_color.rgb = fill_color
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    # Left/Top accent strip
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(0.07))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent_color
    strip.line.fill.background()

    tf = card.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.18)
    tf.margin_bottom = Inches(0.10)

    first = True
    if title:
        p = tf.paragraphs[0]
        first = False
        p.space_after = Pt(6)
        r = p.add_run()
        r.text = title
        r.font.name = FONT_MAIN
        r.font.size = Pt(title_size)
        r.font.bold = True
        r.font.color.rgb = accent_color

    if bullets:
        for b in bullets:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.space_after = Pt(5)
            if isinstance(b, tuple):
                lead, rest = b
                r1 = p.add_run()
                r1.text = lead
                r1.font.name = FONT_MAIN
                r1.font.size = Pt(body_size)
                r1.font.bold = True
                r1.font.color.rgb = NAVY
                r2 = p.add_run()
                r2.text = rest
                r2.font.name = FONT_MAIN
                r2.font.size = Pt(body_size)
                r2.font.color.rgb = SLATE
            else:
                r = p.add_run()
                r.text = b
                r.font.name = FONT_MAIN
                r.font.size = Pt(body_size)
                r.font.color.rgb = NAVY
    return card


def style_cell(cell, text, font_size=11.5, bold=False, color=NAVY, bg_color=None, align=PP_ALIGN.CENTER):
    if bg_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.04)
    cell.margin_bottom = Inches(0.04)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_MAIN
    r.font.size = Pt(font_size)
    r.font.bold = bold
    r.font.color.rgb = color


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # SLIDE 1: TRANG BÌA (5W2H TỔNG QUAN)
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)

    # Top accent bar
    b1 = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    b1.fill.solid(); b1.fill.fore_color.rgb = BLUE; b1.line.fill.background()

    # Tag
    tag = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(0.75), Inches(4.4), Inches(0.42))
    tag.fill.solid(); tag.fill.fore_color.rgb = BLUE; tag.line.fill.background()
    p = tag.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "HỌC PHẦN HỌC MÁY • BÀI 9: HỌC TỔ HỢP"
    r.font.name = FONT_MAIN; r.font.size = Pt(12); r.font.bold = True; r.font.color.rgb = WHITE

    # Main Title
    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.45), Inches(11.7), Inches(1.6))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = "VOTING & CONSENSUS CLUSTERING"
    r.font.name = FONT_MAIN; r.font.size = Pt(40); r.font.bold = True; r.font.color.rgb = WHITE
    p2 = tf.add_paragraph(); p2.space_before = Pt(8)
    r2 = p2.add_run(); r2.text = "Phân nhóm cổ phiếu VN100 phục vụ đa dạng hóa danh mục đầu tư"
    r2.font.name = FONT_MAIN; r2.font.size = Pt(20); r2.font.color.rgb = RGBColor(148, 163, 184)

    # 5W2H summary grid at bottom (6 mini cards)
    w_items = [
        ("WHAT", "Kết hợp 5 thuật toán phân cụm khác loại"),
        ("WHY", "Giảm nhiễu biên, ổn định phân hoạch"),
        ("WHERE / WHO", "98 mã VN100 (HOSE) • Nhóm 2 SV ICTU"),
        ("WHEN", "Train 2022–2024 | Test 2025–2026"),
        ("HOW", "4 bước Ma trận đồng thuận + Voting"),
        ("HOW MUCH", "K = 10 cụm • 0 Singleton • Test Δ = +0.1229"),
    ]
    for idx, (k, v) in enumerate(w_items):
        col = idx % 3
        row = idx // 3
        x = 0.8 + col * 4.0
        y = 3.85 + row * 1.45
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(3.75), Inches(1.22))
        card.adjustments[0] = 0.08
        card.fill.solid(); card.fill.fore_color.rgb = RGBColor(30, 41, 59)
        card.line.color.rgb = RGBColor(51, 65, 85); card.line.width = Pt(1)
        ctf = card.text_frame; ctf.word_wrap = True
        ctf.margin_left = Inches(0.18); ctf.margin_top = Inches(0.14)
        cp = ctf.paragraphs[0]
        cr = cp.add_run(); cr.text = k
        cr.font.name = FONT_MAIN; cr.font.size = Pt(11); cr.font.bold = True; cr.font.color.rgb = RGBColor(96, 165, 250)
        cp2 = ctf.add_paragraph(); cp2.space_before = Pt(4)
        cr2 = cp2.add_run(); cr2.text = v
        cr2.font.name = FONT_MAIN; cr2.font.size = Pt(13.5); cr2.font.color.rgb = WHITE

    # =========================================================================
    # SLIDE 2: WHY & WHAT — 3 PHƯƠNG PHÁP KẾT HỢP MÔ HÌNH TIÊU BIỂU
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    set_bg(s2, LIGHT_BG)
    add_header(s2, "WHY & WHAT", "3 Phương pháp kết hợp mô hình tiêu biểu (Học tổ hợp)", 2, BLUE)

    # WHY banner
    add_card(
        s2, 0.55, 1.05, 12.23, 0.95,
        bullets=[("WHY cần kết hợp mô hình? ", "Mô hình đơn lẻ (Ward Raw) nhạy cảm ở vùng biên: 46/98 mã có Silhouette âm, CV ARI chỉ đạt 0.6138.")],
        fill_color=BLUE_SOFT, accent_color=BLUE, body_size=14
    )

    # 3 methods
    methods = [
        ("1. BAGGING", BLUE, BLUE_SOFT, [
            ("Cơ chế: ", "Huấn luyện song song trên mẫu bootstrap"),
            ("Mục tiêu: ", "Giảm phương sai (Variance)"),
            ("Tổng hợp: ", "Bỏ phiếu / Trung bình đều"),
            ("Ví dụ: ", "Random Forest, Consensus Ward"),
        ]),
        ("2. BOOSTING", AMBER, AMBER_SOFT, [
            ("Cơ chế: ", "Huấn luyện tuần tự, sửa lỗi mô hình trước"),
            ("Mục tiêu: ", "Giảm thiên lệch (Bias)"),
            ("Tổng hợp: ", "Tổng có trọng số theo độ chính xác"),
            ("Ví dụ: ", "AdaBoost, Gradient Boosting"),
        ]),
        ("3. STACKING / VOTING", EMERALD, EMERALD_SOFT, [
            ("Cơ chế: ", "Kết hợp nhiều mô hình khác loại"),
            ("Mục tiêu: ", "Tận dụng đa dạng góc nhìn dữ liệu"),
            ("Tổng hợp: ", "Meta-learner hoặc Bỏ phiếu đồng thuận"),
            ("Ví dụ: ", "Hard Voting, Consensus Clustering"),
        ]),
    ]
    for i, (mtitle, mcol, mbg, mbul) in enumerate(methods):
        add_card(s2, 0.55 + i * 4.18, 2.25, 3.88, 4.55, title=mtitle, bullets=mbul, fill_color=CARD_BG, accent_color=mcol, title_size=16, body_size=13.5)

    # =========================================================================
    # SLIDE 3: WHAT & WHY — VOTING / CONSENSUS CLUSTERING
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    set_bg(s3, LIGHT_BG)
    add_header(s3, "WHAT & WHY", "Voting & Consensus Clustering trong bài toán phân cụm", 3, INDIGO)

    add_card(
        s3, 0.55, 1.08, 5.95, 2.75,
        title="WHY không bỏ phiếu nhãn trực tiếp?",
        bullets=[
            ("Hoán vị nhãn tự do: ", "Cụm 1 của Ward có thể là Cụm 4 của K-Means."),
            ("Không có nhãn chuẩn (y): ", "Không thể đếm trực tiếp nhãn giống như phân loại."),
        ],
        fill_color=CARD_BG, accent_color=RED, title_size=15, body_size=13.5
    )
    add_card(
        s3, 6.83, 1.08, 5.95, 2.75,
        title="WHAT — 2 cơ chế bỏ phiếu phân cụm",
        bullets=[
            ("Hard Voting (Hungarian): ", "Căn chỉnh nhãn các mô hình về cùng hệ quy chiếu rồi bỏ phiếu đa số."),
            ("Consensus Clustering: ", "So cặp (i, j) có cùng cụm không → tạo ma trận đồng thuận C_ij."),
        ],
        fill_color=CARD_BG, accent_color=EMERALD, title_size=15, body_size=13.5
    )
    add_card(
        s3, 0.55, 4.10, 12.23, 2.75,
        title="2 điều kiện để Học tổ hợp hiệu quả (Bài 9)",
        bullets=[
            ("1. Chất lượng mô hình cơ sở: ", "Mỗi mô hình thành phần phải tách cụm tốt hơn ngẫu nhiên (Δ_train > 0)."),
            ("2. Độ đa dạng (Diversity): ", "Các mô hình phải khác cơ chế học; trên VN100 đạt ARI trung bình = 0.4585 ± 0.1253."),
        ],
        fill_color=INDIGO_SOFT, accent_color=INDIGO, title_size=15, body_size=14
    )

    # =========================================================================
    # SLIDE 4: HOW — BƯỚC 1: CHẠY NHIỀU THUẬT TOÁN PHÂN CỤM
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    set_bg(s4, LIGHT_BG)
    add_header(s4, "HOW • BƯỚC 1", "Bước 1: Chạy 5 thuật toán khác loại trên cùng dữ liệu", 4, BLUE)

    add_card(
        s4, 0.55, 1.05, 12.23, 0.85,
        bullets=[("Đầu vào chung (WHERE / WHEN): ", "Tập Train VN100 (739 phiên × 98 mã, 2022–2024), chuẩn hóa Ledoit–Wolf (κ = 491.32), K = 10.")],
        fill_color=BLUE_SOFT, accent_color=BLUE, body_size=13.5
    )

    algos = [
        ("1. Ward Linkage", "Phân cấp gộp dần", "Tối thiểu phương sai nội cụm (ESS)", "20.38%", BLUE),
        ("2. Complete Linkage", "Phân cấp gộp dần", "Khoảng cách cực đại liên cụm", "21.11%", INDIGO),
        ("3. K-Means (PCA 5D)", "Phân hoạch tâm cụm", "Tối ưu khoảng cách Euclid 5D", "18.74%", EMERALD),
        ("4. GMM (PCA 5D)", "Mô hình xác suất", "Hỗn hợp Gaussian hiệp phương sai đầy đủ", "22.71%", AMBER),
        ("5. Spectral Clustering", "Phân cụm đồ thị", "Cắt đồ thị ái lực Gaussian Mantegna", "17.06%", RED),
    ]
    for i, (aname, afamily, adesc, awgt, acol) in enumerate(algos):
        x = 0.55 + (i % 3) * 4.18 if i < 3 else 2.64 + (i - 3) * 4.18
        y = 2.15 if i < 3 else 4.55
        add_card(
            s4, x, y, 3.88, 2.15,
            title=aname,
            bullets=[
                ("Họ: ", afamily),
                ("Nguyên lý: ", adesc),
                ("Trọng số Δ: ", awgt),
            ],
            fill_color=CARD_BG, accent_color=acol, title_size=14.5, body_size=12.5
        )

    # =========================================================================
    # SLIDE 5: HOW — BƯỚC 2: SO SÁNH TỪNG CẶP & TÍNH ĐỒNG THUẬN C_ij
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    set_bg(s5, LIGHT_BG)
    add_header(s5, "HOW • BƯỚC 2", "Bước 2: So sánh từng cặp & tính mức đồng thuận C_ij", 5, BLUE)

    add_card(
        s5, 0.55, 1.05, 5.4, 2.1,
        title="Quy tắc & Công thức",
        bullets=[
            ("Quy tắc: ", "Cùng cụm = 1  |  Khác cụm = 0"),
            ("Công thức: ", "C_ij = (1 / M) × Σ I(L_i^(m) = L_j^(m))"),
            ("Với M = 5: ", "C_ij ∈ {0.00, 0.20, 0.40, 0.60, 0.80, 1.00}"),
        ],
        fill_color=BLUE_SOFT, accent_color=BLUE, title_size=15, body_size=13
    )
    add_card(
        s5, 6.2, 1.05, 6.58, 2.1,
        title="Ý nghĩa giá trị đồng thuận",
        bullets=[
            ("C_ij = 1.00: ", "5/5 thuật toán đồng ý xếp chung nhóm (lõi ngành chặt)."),
            ("C_ij = 0.20–0.60: ", "Cặp cổ phiếu vùng ranh giới (thuật toán bất đồng)."),
            ("C_ij = 0.00: ", "0/5 thuật toán xếp chung nhóm (tách biệt hoàn toàn)."),
        ],
        fill_color=CARD_BG, accent_color=EMERALD, title_size=15, body_size=13
    )

    # Real data pair table
    tbl_shape = s5.shapes.add_table(5, 8, Inches(0.55), Inches(3.45), Inches(12.23), Inches(3.3))
    tbl = tbl_shape.table
    widths = [1.85, 1.25, 1.25, 1.25, 1.25, 1.25, 1.4, 2.73]
    for ci, w in enumerate(widths):
        tbl.columns[ci].width = Inches(w)

    headers = ["Cặp cổ phiếu", "Ward", "Complete", "K-Means", "GMM", "Spectral", "C_ij", "Diễn giải thực tế"]
    for ci, h in enumerate(headers):
        style_cell(tbl.cell(0, ci), h, font_size=12, bold=True, color=WHITE, bg_color=NAVY)

    rows_s5 = [
        ("MBB – ACB", "1", "1", "1", "1", "1", "1.00", "Cùng lõi Ngân hàng (5/5)"),
        ("SSI – HPG", "1", "1", "1", "1", "0", "0.80", "Đồng pha High-Beta (4/5)"),
        ("VCB – TCB", "0", "1", "0", "0", "1", "0.40", "Vùng ranh giới (2/5)"),
        ("MBB – VNM", "0", "0", "0", "0", "0", "0.00", "Ngân hàng vs Tiêu dùng (0/5)"),
    ]
    for ri, row in enumerate(rows_s5, start=1):
        bg = WHITE if ri % 2 == 1 else LIGHT_BG
        for ci, val in enumerate(row):
            c_col = EMERALD if (ci == 6 and val in ("1.00", "0.80")) else (AMBER if (ci == 6 and val == "0.40") else (RED if (ci == 6 and val == "0.00") else NAVY))
            style_cell(tbl.cell(ri, ci), val, font_size=12, bold=(ci in (0, 6)), color=c_col, bg_color=bg, align=(PP_ALIGN.LEFT if ci == 7 else PP_ALIGN.CENTER))

    # =========================================================================
    # SLIDE 6: HOW — BƯỚC 3: MA TRẬN ĐỒNG THUẬN N x N
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    set_bg(s6, LIGHT_BG)
    add_header(s6, "HOW • BƯỚC 3", "Bước 3: Xây dựng ma trận đồng thuận 98 × 98", 6, BLUE)

    # 3 short property pills at top
    props = [
        ("Đối xứng (N × N)", "C_ij = C_ji trên 98 × 98 cổ phiếu VN100", BLUE),
        ("Đường chéo = 1.00", "Giá trị trong [0, 1], càng lớn càng đồng thuận", EMERALD),
        ("Đa dạng cơ sở", "ARI 5 mô hình = 0.4585 ± 0.1253", INDIGO),
    ]
    for i, (pt, pd, pcol) in enumerate(props):
        add_card(s6, 0.55 + i * 4.18, 1.00, 3.88, 1.12, title=pt, bullets=[pd], fill_color=CARD_BG, accent_color=pcol, title_size=13.5, body_size=11.5)

    # Embedded real figure
    if IMG_CONS.exists():
        s6.shapes.add_picture(str(IMG_CONS), Inches(0.65), Inches(2.28), width=Inches(12.03))

    # =========================================================================
    # SLIDE 7: HOW — BƯỚC 4: PHÂN CỤM LẦN CUỐI
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    set_bg(s7, LIGHT_BG)
    add_header(s7, "HOW • BƯỚC 4", "Bước 4: Chuyển khoảng cách & phân cụm lần cuối", 7, EMERALD)

    steps4 = [
        ("1. Đổi sang khoảng cách", BLUE, [
            ("Công thức: ", "D_ij = 1 − C_ij"),
            ("Ví dụ: ", "C_ij = 1.00 → D = 0.00 | C_ij = 0.40 → D = 0.60"),
            ("Kiểm chứng: ", "D = 1−C và D = √(1−C) cho kết quả giống hệt (ARI = 1.0)."),
        ]),
        ("2. Gom cụm phân cấp", EMERALD, [
            ("Thuật toán: ", "Agglomerative Clustering"),
            ("Liên kết: ", "Average Linkage trên ma trận D_ij"),
            ("Cắt cụm: ", "Chọn số cụm tối ưu K = 10."),
        ]),
        ("3. Lưu ý toán học", AMBER, [
            ("Tính chất: ", "D_ij = 1 − C_ij không nhất thiết thỏa mọi tiên đề metric."),
            ("Ý nghĩa thực tế: ", "Phản ánh trực tiếp tỷ lệ bất đồng giữa 5 mô hình."),
            ("Kết quả: ", "0 cụm đơn lẻ (0 Singleton), phân bổ cân đối."),
        ]),
    ]
    for i, (st, scol, sbul) in enumerate(steps4):
        add_card(s7, 0.55 + i * 4.18, 1.15, 3.88, 3.95, title=st, bullets=sbul, fill_color=CARD_BG, accent_color=scol, title_size=15, body_size=13)

    add_card(
        s7, 0.55, 5.38, 12.23, 1.42,
        title="Đầu ra của Bước 4",
        bullets=[
            ("Tệp xuất bản: ", "data/processed/train/nb09_consensus_clusters.csv (98 mã × 10 cụm) + 10 đại diện Medoid."),
            ("Chất lượng phân tách: ", "Train Silhouette = 0.0284  |  Train Δ = +0.1603  |  CV ARI = 0.6277 ± 0.1184."),
        ],
        fill_color=EMERALD_SOFT, accent_color=EMERALD, title_size=14, body_size=13
    )

    # =========================================================================
    # SLIDE 8: HOW MUCH — KẾT QUẢ PHÂN CỤM CUỐI CÙNG (10 CỤM)
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    set_bg(s8, LIGHT_BG)
    add_header(s8, "HOW MUCH • KẾT QUẢ", "Kết quả phân cụm cuối cùng: 10 cụm VN100 (Consensus Clustering)", 8, EMERALD)

    # Top KPI strip
    kpis = [
        ("Số cụm", "10 cụm", BLUE),
        ("Singleton", "0 cụm đơn lẻ", EMERALD),
        ("Train Δ", "+0.1603", INDIGO),
        ("CV ARI", "0.6277", AMBER),
    ]
    for i, (kl, kv, kcol) in enumerate(kpis):
        add_card(s8, 0.55 + i * 3.12, 0.98, 2.88, 0.92, title=kl, bullets=[kv], fill_color=CARD_BG, accent_color=kcol, title_size=11.5, body_size=15)

    # Compact 10-cluster table
    tbl8_shape = s8.shapes.add_table(11, 4, Inches(0.55), Inches(2.05), Inches(12.23), Inches(4.95))
    t8 = tbl8_shape.table
    for ci, w in enumerate([0.85, 0.95, 1.15, 9.28]):
        t8.columns[ci].width = Inches(w)

    h8 = ["Cụm", "Số mã", "Medoid", "Danh sách cổ phiếu & đặc trưng nhóm"]
    for ci, h in enumerate(h8):
        style_cell(t8.cell(0, ci), h, font_size=11.5, bold=True, color=WHITE, bg_color=NAVY)

    clusters_10 = [
        ("1", "11", "DCM", "Phân bón – Bán lẻ – Thủy sản: DCM, DPM, DGC, BFC, ANV, VHC, MWG, DGW, CTR, HAH, PET"),
        ("2", "11", "VCI", "Chứng khoán & Thép (High-Beta): SSI, VCI, HCM, VND, BSI, CTS, FTS, VIX, HPG, HSG, NKG"),
        ("3", "17", "PC1", "Điện – Năng lượng – CNTT: PC1, POW, REE, GEG, NT2, VSH, GAS, PLX, PVD, PVT, FPT, CMG..."),
        ("4", "3", "EVF", "Tài chính – Nông nghiệp – Gỗ: EVF, BAF, PTB"),
        ("5", "24", "GVR", "BĐS KCN & Xây dựng: GVR, KBC, SZC, VGC, PHR, DIG, DXG, KDH, NLG, CTD, HHV, CII, GEX..."),
        ("6", "14", "MBB", "Ngân hàng thương mại: MBB, ACB, CTG, BID, TCB, STB, VPB, VIB, HDB, TPB, LPB, MSB, OCB, SHB"),
        ("7", "4", "VNM", "Phòng thủ vốn hóa lớn: VCB, VNM, SAB, VJC"),
        ("8", "4", "VHM", "Hệ sinh thái Vingroup & MSN: VHM, VIC, VRE, MSN"),
        ("9", "5", "SCS", "Logistics & Phòng thủ chọn lọc: SCS, TMS, KDC, KOS, SSB"),
        ("10", "5", "PDR", "BĐS đòn bẩy cao: PDR, NVL, AGG, VPI, EIB"),
    ]
    for ri, row in enumerate(clusters_10, start=1):
        bg = WHITE if ri % 2 == 1 else LIGHT_BG
        for ci, val in enumerate(row):
            style_cell(
                t8.cell(ri, ci), val, font_size=10.5,
                bold=(ci in (0, 2)),
                color=(EMERALD if ci == 2 else NAVY),
                bg_color=bg,
                align=(PP_ALIGN.LEFT if ci == 3 else PP_ALIGN.CENTER)
            )

    # =========================================================================
    # SLIDE 9: HOW WELL — SO SÁNH LUỒNG TRƯỚC VS VOTING / CONSENSUS CLUSTERING
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    set_bg(s9, LIGHT_BG)
    add_header(s9, "HOW WELL • SO SÁNH", "So sánh: Luồng phân cụm trước vs Voting / Consensus Clustering", 9, INDIGO)

    tbl9_shape = s9.shapes.add_table(6, 7, Inches(0.55), Inches(1.08), Inches(12.23), Inches(3.7))
    t9 = tbl9_shape.table
    for ci, w in enumerate([3.55, 1.35, 1.35, 1.45, 1.65, 1.4, 1.48]):
        t9.columns[ci].width = Inches(w)

    h9 = ["Phương pháp (K = 10, Medoid + InvVol)", "CV Δ", "CV ARI", "Test Δ", "OOS Return", "Sharpe", "MDD"]
    for ci, h in enumerate(h9):
        style_cell(t9.cell(0, ci), h, font_size=11.5, bold=True, color=WHITE, bg_color=NAVY)

    rows_s9 = [
        ("VN100 Equal-Weighted (98 mã)", "—", "—", "—", "+9.28%", "0.030", "-21.28%"),
        ("Luồng trước (Mốc 2): Ward Raw", "+0.1487", "0.6138", "+0.1096", "+29.10%", "0.517", "-18.83%"),
        ("Bagging đồng nhất: Consensus Ward LW", "+0.1437", "0.6245", "+0.1142", "+33.07%", "0.610", "-18.07%"),
        ("Voting đa mô hình: Hard Vote Unif LW", "+0.1488", "0.6259", "+0.1229", "+19.47%", "0.279", "-20.91%"),
        ("Consensus Clustering: Cons. Vote Unif LW", "+0.1528", "0.6277", "+0.1038", "+17.40%", "0.222", "-20.15%"),
    ]
    for ri, row in enumerate(rows_s9, start=1):
        bg = EMERALD_SOFT if ri == 3 else (BLUE_SOFT if ri in (4, 5) else (WHITE if ri % 2 == 1 else LIGHT_BG))
        for ci, val in enumerate(row):
            is_best = (ri == 3 and ci in (4, 5, 6)) or (ri == 4 and ci == 3) or (ri == 5 and ci in (1, 2))
            style_cell(
                t9.cell(ri, ci), val, font_size=11.5,
                bold=(ci == 0 or is_best),
                color=(EMERALD if (ri == 3 and is_best) else (BLUE if is_best else NAVY)),
                bg_color=bg,
                align=(PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER)
            )

    add_card(
        s9, 0.55, 5.02, 5.95, 1.85,
        title="Điểm mạnh của Voting / Consensus Clustering",
        bullets=[
            ("Tách tương quan & ổn định CV: ", "Cons. Vote Unif đạt CV Δ (+0.1528) và CV ARI (0.6277) cao nhất nhóm K=10."),
            ("Tổng quát hóa ngoài mẫu: ", "Hard Vote đạt Test Δ = +0.1229, vượt thị trường (+19.47% vs +9.28%)."),
        ],
        fill_color=BLUE_SOFT, accent_color=BLUE, title_size=14, body_size=12.5
    )
    add_card(
        s9, 6.83, 5.02, 5.95, 1.85,
        title="Vì sao Consensus Ward (Bagging) vẫn cao nhất về Sharpe?",
        bullets=[
            ("Lệch đại diện phòng thủ: ", "GMM và Spectral yếu hơn làm đổi mã đại diện (TMS, NVL → SCS, PDR)."),
            ("Khớp Bài 9 (Học tổ hợp): ", "Trộn thêm mô hình yếu không chắc thắng mô hình đơn/Bagging phù hợp nhất."),
        ],
        fill_color=EMERALD_SOFT, accent_color=EMERALD, title_size=14, body_size=12.5
    )

    # =========================================================================
    # SLIDE 10: SO WHAT & WHEN — TỔNG KẾT 5W2H & KHUYẾN NGHỊ
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_bg(s10, LIGHT_BG)
    add_header(s10, "SO WHAT • 5W2H", "Tổng kết 5W2H & Bài học thực tiễn", 10, NAVY)

    summary_5w2h = [
        ("WHAT", "Kết hợp 5 thuật toán khác họ bằng Ma trận đồng thuận C_ij & Hungarian Voting."),
        ("WHY", "Loại bỏ phụ thuộc thứ tự nhãn và giảm nhiễu cục bộ ở các cổ phiếu ranh giới."),
        ("WHO / WHERE", "Áp dụng trên 98 cổ phiếu VN100 (HOSE), đầu vào tương quan Ledoit–Wolf."),
        ("WHEN", "Huấn luyện In-Sample 2022–2024; kiểm thử độc lập Out-of-Sample 2025–2026."),
        ("HOW", "4 bước: Chạy 5 mô hình → Ma trận C_ij (98×98) → D_ij = 1−C_ij → Average Linkage."),
        ("HOW MUCH", "Consensus Clustering: +17.40% | Hard Vote: +19.47% | Consensus Ward: +33.07%."),
    ]
    for i, (sk, sv) in enumerate(summary_5w2h):
        col = i % 2
        row = i // 2
        add_card(
            s10, 0.55 + col * 6.25, 1.05 + row * 1.42, 5.98, 1.25,
            title=sk, bullets=[sv],
            fill_color=CARD_BG, accent_color=(BLUE if col == 0 else INDIGO),
            title_size=12.5, body_size=12.5
        )

    add_card(
        s10, 0.55, 5.35, 12.23, 1.55,
        title="KẾT LUẬN CHỐT (WHEN TO USE)",
        bullets=[
            ("Dùng Consensus Clustering đa mô hình: ", "Khi cần kiểm chứng độ đồng thuận cấu trúc cụm khách quan giữa nhiều thuật toán khác họ."),
            ("Dùng Consensus Ward (Bagging) cho đầu tư thực tế: ", "Khi đã có một họ thuật toán khớp hình học dữ liệu vượt trội (Sharpe 0.610 vs 0.030 VN100)."),
        ],
        fill_color=EMERALD_SOFT, accent_color=EMERALD, title_size=14, body_size=13
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    print(f"Saved 10-slide presentation to: {OUT_PATH} (slides={len(prs.slides)})")


if __name__ == "__main__":
    build_deck()
