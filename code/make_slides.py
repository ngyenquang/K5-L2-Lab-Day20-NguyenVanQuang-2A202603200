#!/usr/bin/env python3
"""Generate 5-slide Lab Day 20 presentation (present.pdf) using matplotlib."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

plt.rcParams["font.sans-serif"] = ["Segoe UI", "Arial", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

BG = "#F8FAFC"
NAVY = "#0F172A"
SLATE = "#334155"
MUTED = "#64748B"
BORDER = "#CBD5E1"
WHITE = "#FFFFFF"
BLUE = "#2563EB"
BLUE_LIGHT = "#DBEAFE"
GREEN = "#059669"
GREEN_LIGHT = "#D1FAE5"
AMBER = "#D97706"
AMBER_LIGHT = "#FEF3C7"
RED = "#E11D48"
RED_LIGHT = "#FFE4E6"


def new_slide(title: str, subtitle: str, page_num: int):
    fig = plt.figure(figsize=(13.333, 7.5), facecolor=BG)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Top header bar
    ax.add_patch(FancyBboxPatch((0, 88), 100, 12, boxstyle="square,pad=0", facecolor=NAVY, edgecolor="none"))
    ax.text(3.2, 95.0, title, color=WHITE, fontsize=20, fontweight="bold", va="center")
    ax.text(3.2, 90.8, subtitle, color="#94A3B8", fontsize=11, va="center")
    ax.text(96.8, 93.0, f"Slide {page_num}/5", color="#CBD5E1", fontsize=11, fontweight="bold", ha="right", va="center")

    # Footer
    ax.text(3.2, 2.2, "Lab Day 20 — Xưởng nhãn video Road / SVM (Nhóm Q — K5)", color=MUTED, fontsize=9, va="center")
    ax.text(96.8, 2.2, "AI20K K5 L2–L3", color=MUTED, fontsize=9, ha="right", va="center")
    return fig, ax


def draw_card(ax, x, y, w, h, facecolor=WHITE, edgecolor=BORDER, lw=1.2):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.3,rounding_size=1.2",
        facecolor=facecolor, edgecolor=edgecolor, linewidth=lw,
    )
    ax.add_patch(patch)


def slide_1() -> plt.Figure:
    fig, ax = new_slide(
        "Tổng quan dự án & Phân công nhóm (5 thành viên)",
        "Dataset Road Elements: 10 video giao thông Việt Nam · 5 FPS · 1280×720 · CVAT Video 1.1",
        1,
    )

    kpis = [
        ("10 / 10", "Clip hoàn thành", "200 frames (20f/clip)", BLUE, BLUE_LIGHT),
        ("5 lớp", "Road Elements", "lane, drivable, light, sign, crosswalk", GREEN, GREEN_LIGHT),
        ("78 / 60", "Mẫu kiểm QC2", "Vượt ngưỡng 60 mẫu (9 clip)", BLUE, BLUE_LIGHT),
        ("HOLD", "Quyết định Đợt 3", "4/8 lỗi đã sửa · 4 open nhỏ", AMBER, AMBER_LIGHT),
    ]
    for i, (val, lbl, sub, col, bg) in enumerate(kpis):
        x = 3.2 + i * 24.1
        draw_card(ax, x, 71, 21.8, 13.5, facecolor=WHITE, edgecolor=BORDER)
        ax.add_patch(FancyBboxPatch((x, 82.8), 21.8, 1.7, boxstyle="square,pad=0", facecolor=col, edgecolor="none"))
        ax.text(x + 1.4, 78.2, val, color=col, fontsize=20, fontweight="bold", va="center")
        ax.text(x + 1.4, 74.5, lbl, color=NAVY, fontsize=11, fontweight="bold", va="center")
        ax.text(x + 1.4, 72.1, sub, color=MUTED, fontsize=8.8, va="center")

    draw_card(ax, 3.2, 6.5, 93.6, 61.0, facecolor=WHITE, edgecolor=BORDER)
    ax.text(5.0, 64.2, "Bảng phân công vai trò & khối lượng đồng đều (Round 1 & Round 2)", color=NAVY, fontsize=13.5, fontweight="bold", va="center")

    headers = ["Thành viên", "MSSV", "Vai trò chính", "Clip phân công (R1)", "Sản phẩm đầu ra chính"]
    col_x = [5.0, 23.0, 34.0, 54.0, 72.0]
    ax.add_patch(FancyBboxPatch((4.5, 56.5), 91.0, 4.8, boxstyle="square,pad=0", facecolor="#E2E8F0", edgecolor="none"))
    for cx, h in zip(col_x, headers):
        ax.text(cx, 58.9, h, color=NAVY, fontsize=10.5, fontweight="bold", va="center")

    rows = [
        ("Lê Việt Long", "2A202603043", "Data Lead + Annotator", "c01, c02 (overlap), c03, c04", "sources.csv, scripts, c01–c04 XML"),
        ("Phạm Tiến Phát", "2A202603063", "AI Pre-label + Annotator", "c01, c02 (overlap), c05, c06", "prelabel v1/v2, prelabel_report.md, XML"),
        ("Phạm Hữu Hưng", "2A202603087", "IAA Engineer + Annotator", "c01, c02 (overlap), c07, c08", "iaa_video.py, iaa_report.md, XML"),
        ("Nguyễn Thành Tài", "2A202603038", "Guideline Owner + Annotator", "c09 (riêng, 20f)", "guideline_v0/v1.pdf, edge_cases, changelog"),
        ("Nguyễn Văn Quang", "2A202603200", "QC Reviewer + Annotator", "c10 (riêng, 20f)", "qc_checklist, qc2_sheet, team_gold, decision, slides"),
    ]
    for idx, r in enumerate(rows):
        ry = 50.5 - idx * 9.0
        bg_row = "#F8FAFC" if idx % 2 == 1 else WHITE
        ax.add_patch(FancyBboxPatch((4.5, ry - 3.6), 91.0, 7.6, boxstyle="square,pad=0", facecolor=bg_row, edgecolor="#E2E8F0", linewidth=0.8))
        for cx, cell in zip(col_x, r):
            weight = "bold" if cx == 5.0 else "normal"
            ax.text(cx, ry + 0.2, cell, color=SLATE, fontsize=9.8, fontweight=weight, va="center")

    return fig


def slide_2() -> plt.Figure:
    fig, ax = new_slide(
        "Quy trình phối hợp & Hiệu quả AI Pre-label (Vòng 1 → Vòng 2)",
        "Nâng cấp từ YOLO26m (2 lớp) lên YOLO26m + YOLOP + Mask2Former (đủ 5 lớp)",
        2,
    )

    # Top flow card
    draw_card(ax, 3.2, 68.5, 93.6, 16.0, facecolor=WHITE, edgecolor=BORDER)
    ax.text(5.0, 81.3, "Quy trình 12 bước của nhóm", color=NAVY, fontsize=12.5, fontweight="bold", va="center")
    steps = [
        "1. Thu thập\n(Long)", "2. Guideline v0\n(Tài)", "3. Pre-label\n(Phát)", "4. Round 1\n(Cả nhóm)",
        "5. IAA v0\n(Hưng)", "6. Edge Case\n& CR (Tài)", "7. Round 2\n(Cả nhóm)", "8. QC & Gold\n(Quang)",
    ]
    for i, st in enumerate(steps):
        bx = 4.8 + i * 11.4
        fill = BLUE_LIGHT if i in (2, 7) else "#F1F5F9"
        edge = BLUE if i in (2, 7) else BORDER
        ax.add_patch(FancyBboxPatch((bx, 71.0), 10.2, 7.2, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor=fill, edgecolor=edge, lw=1.0))
        ax.text(bx + 5.1, 74.6, st, color=NAVY, fontsize=8.3, fontweight="bold", ha="center", va="center")
        if i < len(steps) - 1:
            ax.annotate("", xy=(bx + 11.3, 74.6), xytext=(bx + 10.3, 74.6), arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.3))

    # Left chart: Prelabel acceptance c03
    draw_card(ax, 3.2, 7.0, 48.0, 58.0, facecolor=WHITE, edgecolor=BORDER)
    ax.text(5.0, 61.5, "Đánh giá Pre-label trên clip c03 (CVAT)", color=NAVY, fontsize=12.5, fontweight="bold", va="center")
    chart_ax = fig.add_axes([0.075, 0.14, 0.40, 0.41], facecolor=WHITE)
    cats = ["Giữ nguyên (%)", "Phải sửa (%)", "Xoá (%)"]
    v1 = [38, 62, 0]
    v2 = [67, 0, 33]
    x = [0, 1, 2]
    w = 0.34
    b1 = chart_ax.bar([i - w/2 for i in x], v1, width=w, color="#94A3B8", label="Vòng 1 (13 tracks, ID switch: 2)")
    b2 = chart_ax.bar([i + w/2 for i in x], v2, width=w, color=BLUE, label="Vòng 2 (12 tracks, ID switch: 0)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            chart_ax.text(bar.get_x() + bar.get_width()/2, h + 1.8, f"{int(h)}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
    chart_ax.set_xticks(x)
    chart_ax.set_xticklabels(cats, fontsize=10, color=SLATE)
    chart_ax.set_ylim(0, 82)
    chart_ax.spines["top"].set_visible(False)
    chart_ax.spines["right"].set_visible(False)
    chart_ax.grid(axis="y", linestyle="--", alpha=0.4)
    chart_ax.legend(loc="upper right", frameon=True, fontsize=8.5)

    # Right summary card
    draw_card(ax, 53.2, 7.0, 43.6, 58.0, facecolor=WHITE, edgecolor=BORDER)
    ax.text(55.2, 61.5, "Cải tiến chính từ Vòng 1 → Vòng 2", color=NAVY, fontsize=12.5, fontweight="bold", va="center")
    bullets = [
        ("Phủ đủ 5/5 lớp:", "YOLO26m (đèn/biển) + YOLOP (drivable, lane) + Mask2Former (crosswalk, biển VN)."),
        ("Giảm sửa thuộc tính 62% → 0%:", "Nhận diện màu đèn khử nhấp nháy LED và đoán nhóm biển QCVN 41 theo màu/hình."),
        ("Giảm ID switch 2 → 0:", "Kết hợp IoU ≥ 0.3 và khoảng cách tâm theo chiều cao box."),
        ("Chống lỗi vùng cấm:", "Cắt bỏ phần capo/logo tại c06 (y ≤ 530 px) và c08 (y ≤ 665 px)."),
        ("Tốc độ xử lý:", "YOLO + YOLOP ~1 s/frame; Mask2Former ~16 s/frame (CPU Ryzen 7 5800U)."),
    ]
    for i, (head, desc) in enumerate(bullets):
        by = 53.5 - i * 9.5
        ax.add_patch(FancyBboxPatch((55.0, by - 3.6), 40.0, 7.8, boxstyle="round,pad=0.2,rounding_size=0.8", facecolor="#F8FAFC", edgecolor="#E2E8F0", lw=0.8))
        ax.text(56.2, by + 1.7, head, color=BLUE, fontsize=10, fontweight="bold", va="center")
        ax.text(56.2, by - 1.3, desc, color=SLATE, fontsize=8.8, va="center")

    return fig


def slide_3() -> plt.Figure:
    fig, ax = new_slide(
        "Đo đồng thuận (IAA v0/v1) & Cập nhật Guideline v1",
        "Đo trên 2 overlap clip c01, c02 (code/iaa_video.py) và chốt 3 đề xuất CR-01..CR-03",
        3,
    )

    draw_card(ax, 3.2, 7.0, 50.0, 77.5, facecolor=WHITE, edgecolor=BORDER)
    ax.text(5.0, 81.0, "F1-score & Cohen's Kappa theo cặp annotator", color=NAVY, fontsize=12.5, fontweight="bold", va="center")
    ax.text(5.0, 77.6, "Kappa thuộc tính đạt 1.000 ở cả v0 & v1 | 0 flicker trên bản độc lập", color=GREEN, fontsize=10, fontweight="bold", va="center")

    chart_ax = fig.add_axes([0.075, 0.14, 0.42, 0.56], facecolor=WHITE)
    labels = ["c01\nhung-phat\n(v0)", "c01\nhung-phat\n(v1)", "c02\nhung-phat\n(v0)", "c01\nlong_ast\n-hung", "c02\nlong_ast\n-hung"]
    vals = [0.678, 0.688, 0.747, 0.429, 0.514]
    colors = [BLUE, GREEN, BLUE, "#94A3B8", "#94A3B8"]
    bars = chart_ax.bar(range(len(labels)), vals, width=0.55, color=colors)
    for bar, v in zip(bars, vals):
        chart_ax.text(bar.get_x() + bar.get_width()/2, v + 0.02, f"{v:.3f}", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
    chart_ax.axhline(0.85, color=AMBER, linestyle="--", linewidth=1.3, label="Ngưỡng mục tiêu F1 = 0.85")
    chart_ax.set_xticks(range(len(labels)))
    chart_ax.set_xticklabels(labels, fontsize=8.8, color=SLATE)
    chart_ax.set_ylim(0, 1.0)
    chart_ax.spines["top"].set_visible(False)
    chart_ax.spines["right"].set_visible(False)
    chart_ax.grid(axis="y", linestyle="--", alpha=0.4)
    chart_ax.legend(loc="upper right", fontsize=8.8)

    draw_card(ax, 55.2, 7.0, 41.6, 77.5, facecolor=WHITE, edgecolor=BORDER)
    ax.text(57.0, 81.0, "3 thay đổi Guideline v1 đã chốt (CR-01..03)", color=NAVY, fontsize=12.5, fontweight="bold", va="center")

    crs = [
        ("CR-01 · EC-01, EC-06 (Đã chốt)", BLUE, BLUE_LIGHT,
         "Cấm gán mặt sau biển báo (c03), cấm đèn quay lưng/ngang\n(không dùng color=off) và cấm NESTED_BOX (1 box/cụm đèn)."),
        ("CR-02 · EC-03 (Đã chốt)", GREEN, GREEN_LIGHT,
         "Chống flicker LED: tối 1–3f giữ màu cũ; đổi màu ≥ 3f; off ≥ 6f.\nKhông tách đồng hồ đếm ngược; thêm group=supplementary."),
        ("CR-03 · EC-02, EC-04, EC-05 (Đã chốt)", AMBER, AMBER_LIGHT,
         "drivable: 1 polygon liên thông cắt vòng bánh xe gần nhất.\nlane: chỉ gán vạch sơn thật; cắt đáy c06 (y≤530), c08 (y≤665)."),
    ]
    for i, (title_cr, col, bg_cr, body) in enumerate(crs):
        cy = 58.0 - i * 22.5
        draw_card(ax, 57.0, cy, 38.0, 18.5, facecolor=bg_cr, edgecolor=col, lw=1.2)
        ax.text(58.5, cy + 14.5, title_cr, color=col, fontsize=10.5, fontweight="bold", va="center")
        ax.text(58.5, cy + 7.2, body, color=NAVY, fontsize=9.2, va="center", linespacing=1.45)

    return fig


def slide_4() -> plt.Figure:
    fig, ax = new_slide(
        "Kiểm tra chất lượng QC2 (78 mẫu) & Chốt Team-Gold",
        "Đánh giá khách quan 9/10 clip (c01–c09; loại trừ c10 tự gán) bằng code/check_tracks.py",
        4,
    )

    draw_card(ax, 3.2, 7.0, 54.0, 77.5, facecolor=WHITE, edgecolor=BORDER)
    ax.text(5.0, 81.0, "Phân bố 78 mẫu kiểm QC2 theo từng clip", color=NAVY, fontsize=12.5, fontweight="bold", va="center")
    ax.text(5.0, 77.6, "Pass: 70 (89.7%) · Đã sửa (Fixed): 4 · Còn mở (Open): 4 | Critical: 0 · Major: 3.8%", color=SLATE, fontsize=9.5, va="center")

    chart_ax = fig.add_axes([0.075, 0.14, 0.46, 0.56], facecolor=WHITE)
    clips = ["c01", "c02", "c03", "c04", "c05", "c06", "c07", "c08", "c09"]
    passed = [5, 3, 10, 9, 10, 6, 12, 10, 5]
    fixed =  [1, 1,  0, 0,  0, 0,  0,  2, 0]
    opened = [0, 0,  2, 1,  0, 0,  0,  0, 1]
    x = range(len(clips))
    chart_ax.bar(x, passed, width=0.58, color=GREEN, label="Pass (70)")
    chart_ax.bar(x, fixed, bottom=passed, width=0.58, color=BLUE, label="Fixed ở v1/gold (4)")
    bot2 = [p + f for p, f in zip(passed, fixed)]
    chart_ax.bar(x, opened, bottom=bot2, width=0.58, color=RED, label="Open cần sửa (4)")
    for i, (p, f, o) in enumerate(zip(passed, fixed, opened)):
        tot = p + f + o
        chart_ax.text(i, tot + 0.3, str(tot), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
    chart_ax.set_xticks(list(x))
    chart_ax.set_xticklabels(clips, fontsize=10, color=SLATE)
    chart_ax.set_ylim(0, 16.5)
    chart_ax.spines["top"].set_visible(False)
    chart_ax.spines["right"].set_visible(False)
    chart_ax.grid(axis="y", linestyle="--", alpha=0.4)
    chart_ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.03), ncol=3, fontsize=8.8, frameon=True)

    draw_card(ax, 59.2, 7.0, 37.6, 77.5, facecolor=WHITE, edgecolor=BORDER)
    ax.text(61.0, 81.0, "Chốt Team-Gold & Sửa lỗi v1", color=NAVY, fontsize=12.5, fontweight="bold", va="center")

    cards_r = [
        ("teamQ_c01_gold.xml (Đã chốt)", GREEN, GREEN_LIGHT,
         "• 10 tracks phủ đủ 5 lớp (drivable, lane,\n  crosswalk, 6 traffic_light, traffic_sign).\n• 0 flicker, 0 NESTED_BOX, 0 track rác."),
        ("teamQ_c02_gold.xml (Đã chốt)", GREEN, GREEN_LIGHT,
         "• 5 tracks (drivable, lane f03–19, 2 đèn, 1 biển).\n• Khắc phục triệt để lỗi thiếu lane của bản v0."),
        ("Kiểm tra tự động check_tracks.py", BLUE, BLUE_LIGHT,
         "• c05 (7 tracks) & c06 (4 tracks): 0 cảnh báo.\n• v1/c08: kẹp drivable y ≤ 665 (0 lỗi QC2-14).\n• v1/c01: xoá track rác 1-frame t7 (0 QCV-24)."),
    ]
    for i, (t, col, bg, body) in enumerate(cards_r):
        cy = 57.5 - i * 23.0
        draw_card(ax, 61.0, cy, 34.0, 19.5, facecolor=bg, edgecolor=col, lw=1.2)
        ax.text(62.4, cy + 15.8, t, color=col, fontsize=10.3, fontweight="bold", va="center")
        ax.text(62.4, cy + 7.5, body, color=NAVY, fontsize=8.8, va="center", linespacing=1.45)

    return fig


def slide_5() -> plt.Figure:
    fig, ax = new_slide(
        "Quyết định QA (HOLD) & Kế hoạch chuyển sang RELEASE",
        "Tổng hợp từ decision.md (Đợt 3) sau khi đủ 10/10 clip và 78 mẫu kiểm QC2",
        5,
    )

    # Banner
    draw_card(ax, 3.2, 69.0, 93.6, 15.5, facecolor=AMBER_LIGHT, edgecolor=AMBER, lw=1.8)
    ax.text(5.2, 79.8, "QUYẾT ĐỊNH HIỆN TẠI: HOLD (Đạt 78/60 mẫu · Major 3.8% ≤ 5% · Critical = 0)", color="#92400E", fontsize=14.5, fontweight="bold", va="center")
    ax.text(5.2, 73.5, "10/10 clip đã có XML, CR-01..03 và team-gold c01/c02 đã chốt. Chỉ còn 4 mục open nhỏ & 9 ngày recorded_date để chuyển RELEASE.", color=NAVY, fontsize=10.5, va="center")

    # Left: Done
    draw_card(ax, 3.2, 7.5, 45.5, 58.0, facecolor=WHITE, edgecolor=GREEN, lw=1.4)
    ax.text(5.2, 61.8, "Đã hoàn thành & đạt chuẩn", color=GREEN, fontsize=13, fontweight="bold", va="center")
    done_items = [
        "10/10 clip (c01–c10) đã có file XML CVAT Video 1.1.",
        "Guideline v0 & v1 + CR-01..CR-03 + 6 edge case đã chốt.",
        "Pre-label v2 nâng tỷ lệ giữ nguyên c03 từ 38% → 67%.",
        "IAA v0 chạy đủ 6 cặp (Kappa 1.000); v1 c01 F1 tăng 0.688.",
        "QC2 đạt 78/60 mẫu (70 Pass, 4/8 lỗi đã sửa ở v1/gold).",
        "Chốt teamQ_c01_gold.xml và teamQ_c02_gold.xml.",
    ]
    for i, item in enumerate(done_items):
        ax.text(5.5, 54.5 - i * 7.6, f"[OK]  {item}", color=SLATE, fontsize=10, va="center")

    # Right: Remaining to Release
    draw_card(ax, 51.3, 7.5, 45.5, 58.0, facecolor=WHITE, edgecolor=AMBER, lw=1.4)
    ax.text(53.3, 61.8, "4 việc nhỏ cần chốt để chuyển RELEASE", color=AMBER, fontsize=13, fontweight="bold", va="center")
    todo_items = [
        ("1. Clip c04 (Long):", "Bổ sung polygon lớp drivable (đang 0 track — QC1-02)."),
        ("2. Clip c03 (Long):", "Rà & xử lý 2 track đèn ngắn 2-frame (t6, t10 — QCV-24)."),
        ("3. Clip c09 (Tài):", "Làm mượt số đỉnh polygon drivable (QCV-23)."),
        ("4. Nguồn dữ liệu:", "Điền nốt 9 recorded_date trống trong sources.csv."),
        ("5. Tùy chọn IAA v1:", "Hưng đẩy v1 cho c02 để đo nốt cặp IAA v1 trên c02."),
    ]
    for i, (h, d) in enumerate(todo_items):
        yy = 54.0 - i * 9.0
        ax.text(53.5, yy + 1.5, h, color=NAVY, fontsize=10, fontweight="bold", va="center")
        ax.text(53.5, yy - 1.7, d, color=SLATE, fontsize=9.2, va="center")

    return fig


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate present.pdf (5 slides) for Lab Day 20.")
    parser.add_argument("--out", type=Path, default=Path("present.pdf"), help="Output PDF path")
    parser.add_argument("--preview-dir", type=Path, default=None, help="Optional directory for PNG previews")
    args = parser.parse_args()

    builders = [slide_1, slide_2, slide_3, slide_4, slide_5]
    if args.preview_dir is not None:
        args.preview_dir.mkdir(parents=True, exist_ok=True)

    with PdfPages(args.out) as pdf:
        for idx, fn in enumerate(builders, start=1):
            fig = fn()
            pdf.savefig(fig, dpi=150)
            if args.preview_dir is not None:
                fig.savefig(args.preview_dir / f"slide_{idx}.png", dpi=150)
            plt.close(fig)

    print(f"Generated {args.out} ({args.out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
