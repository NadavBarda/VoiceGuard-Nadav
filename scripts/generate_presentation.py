"""Generate VoiceGuard MIL Scam-Window Detector presentations (.pptx + standalone .html)."""

from __future__ import annotations

import base64
import html
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "docs" / "figures"
OUT_PPTX = ROOT / "docs" / "VoiceGuard_Presentation.pptx"
OUT_HTML = ROOT / "docs" / "VoiceGuard_Presentation.html"

# VoiceGuard visual identity (matched to AegisVoice / VoiceGuard ML Project Proposal)
C_NAVY = RGBColor(0x0F, 0x17, 0x2A)       # Deep Midnight Navy (cover/closing & dark headers)
C_SLATE_900 = RGBColor(0x1E, 0x29, 0x3B)  # Body primary dark
C_SLATE_600 = RGBColor(0x47, 0x55, 0x69)  # Muted body text
C_SLATE_300 = RGBColor(0xCB, 0xD5, 0xE1)  # Subtitle on dark / subtle borders
C_BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)   # Light slide canvas
C_CARD = RGBColor(0xF1, 0xF5, 0xF9)       # Neutral card fill
C_BLUE_BG = RGBColor(0xEF, 0xF6, 0xFF)    # Soft blue tint card
C_AMBER_BG = RGBColor(0xFF, 0xF7, 0xED)   # Soft amber tint card
C_GREEN_BG = RGBColor(0xEC, 0xFD, 0xF5)   # Soft emerald tint card
C_RED_BG = RGBColor(0xFE, 0xF2, 0xF2)     # Soft red tint card
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_BLUE = RGBColor(0x02, 0x84, 0xC7)       # Primary brand cyan-blue kicker
C_BLUE_DARK = RGBColor(0x1D, 0x4E, 0xD8)
C_ORANGE = RGBColor(0xD9, 0x77, 0x06)     # Signature amber-orange accent bar
C_GREEN = RGBColor(0x05, 0x96, 0x69)
C_RED = RGBColor(0xDC, 0x26, 0x26)

FONT_MAIN = "Calibri"


def _set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def _add_notes(slide, notes: str) -> None:
    notes_slide = slide.notes_slide
    tf = notes_slide.notes_text_frame
    tf.text = notes.strip()


def _add_textbox(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    text: str,
    font_size: int = 16,
    bold: bool = False,
    color: RGBColor = C_SLATE_900,
    align: PP_ALIGN = PP_ALIGN.LEFT,
) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_MAIN
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color


def _add_bullets(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    items: list[tuple[str, str]],
    font_size: int = 14,
    text_color: RGBColor = C_SLATE_900,
    lead_color: RGBColor = C_NAVY,
    space_after: int = 8,
) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r_dot = p.add_run()
        r_dot.text = "▸ "
        r_dot.font.name = FONT_MAIN
        r_dot.font.size = Pt(font_size)
        r_dot.font.bold = True
        r_dot.font.color.rgb = C_BLUE
        if lead:
            r_lead = p.add_run()
            r_lead.text = lead + " "
            r_lead.font.name = FONT_MAIN
            r_lead.font.size = Pt(font_size)
            r_lead.font.bold = True
            r_lead.font.color.rgb = lead_color
        r_body = p.add_run()
        r_body.text = body
        r_body.font.name = FONT_MAIN
        r_body.font.size = Pt(font_size)
        r_body.font.color.rgb = text_color


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_color: RGBColor = C_CARD,
    border_color: RGBColor | None = C_SLATE_300,
    accent_top: RGBColor | None = None,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(0.75)
    else:
        shape.line.fill.background()

    if accent_top is not None:
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(left + 0.08),
            Inches(top),
            Inches(width - 0.16),
            Inches(0.06),
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent_top
        bar.line.fill.background()
    return shape


def _add_header(slide, kicker: str, title: str, slide_num: int, total: int = 12) -> None:
    _set_bg(slide, C_BG_LIGHT)
    _add_textbox(slide, 0.65, 0.35, 9.5, 0.30, kicker, font_size=12, bold=True, color=C_BLUE)
    _add_textbox(slide, 0.65, 0.62, 11.8, 0.55, title, font_size=26, bold=True, color=C_NAVY)
    # Subtle footer
    _add_textbox(
        slide,
        0.65,
        7.12,
        8.0,
        0.25,
        "VoiceGuard — Local MIL Scam-Window Detector (DeBERTa-v3-small + ONNX INT8)",
        font_size=9.5,
        color=C_SLATE_600,
    )
    _add_textbox(
        slide,
        11.6,
        7.12,
        1.1,
        0.25,
        f"{slide_num} / {total}",
        font_size=9.5,
        bold=True,
        color=C_SLATE_600,
        align=PP_ALIGN.RIGHT,
    )


def _add_picture_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    from PIL import Image

    with Image.open(img_path) as im:
        iw, ih = im.size
    aspect = iw / ih
    box_aspect = max_w / max_h
    if aspect > box_aspect:
        w = max_w
        h = max_w / aspect
        x = left
        y = top + (max_h - h) / 2.0
    else:
        h = max_h
        w = max_h * aspect
        x = left + (max_w - w) / 2.0
        y = top
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def build_pptx() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # SLIDE 1 — Cover (Midnight Navy, matched to VoiceGuard proposal)
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank_layout)
    _set_bg(s1, C_NAVY)
    _add_textbox(s1, 0.9, 1.55, 10.5, 0.4, "Machine Learning Project — Stage 1 Fast-Path Results", font_size=15, bold=True, color=C_BLUE)
    _add_textbox(s1, 0.9, 2.05, 11.4, 1.1, "VoiceGuard: Local MIL Scam-Window Detector", font_size=40, bold=True, color=C_WHITE)
    _add_textbox(
        s1,
        0.9,
        3.25,
        10.2,
        0.9,
        "Pinpointing X-word scam signals in live phone streams using Multiple Instance Learning,\n"
        "DeBERTa-v3-small, and 9.24 ms CPU ONNX INT8 inference — trained only on full-call labels.",
        font_size=19,
        color=C_SLATE_300,
    )
    bar = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.9), Inches(4.55), Inches(1.15), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_ORANGE
    bar.line.fill.background()

    _add_textbox(
        s1,
        0.9,
        5.15,
        11.0,
        0.4,
        "Nadav Barda   |   github.com/NadavBarda/VoiceGuard   |   Dataset: BothBosu/scam-dialogue   |   RTX 3070 & CPU ONNX",
        font_size=13,
        color=C_SLATE_300,
    )
    _add_notes(
        s1,
        "Welcome everyone. Today I'm presenting the completed Stage 1 Fast-Path ML engine for VoiceGuard: "
        "a 100% local, privacy-preserving scam-window detector. Our key technical goal was to detect the exact "
        "X-word window where a phone scammer attempts coercion—in under 50 milliseconds on local hardware—while "
        "training strictly from weak conversation-level labels.",
    )

    # ------------------------------------------------------------------
    # SLIDE 2 — Problem & Motivation (Weak Supervision Dilemma)
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank_layout)
    _add_header(s2, "Part 1: Problem Statement & Motivation", "The Live Detection Challenge: Full-Call Labels, Real-Time Windows", 2)

    _add_card(s2, 0.65, 1.40, 12.0, 1.15, fill_color=C_BLUE_BG, border_color=C_BLUE)
    _add_textbox(s2, 0.90, 1.52, 11.5, 0.32, "VoiceGuard Requirement (Stage 1 Fast-Path Shield)", font_size=15, bold=True, color=C_BLUE_DARK)
    _add_textbox(
        s2,
        0.90,
        1.85,
        11.5,
        0.60,
        "Alert seniors within seconds—before sharing an OTP, SSN, or gift card—using 100% local sub-50 ms screening. "
        "However, public scam corpora (BothBosu/scam-dialogue: 1,280 train / 320 test across 8 scenario types) only label entire calls (Y ∈ {0, 1}), not individual windows.",
        font_size=14,
        color=C_SLATE_900,
    )

    cards_s2 = [
        (
            "Naive Full-Call Classifier",
            C_RED_BG,
            C_RED,
            [
                ("Too Late:", "Must wait for the full call to finish before classifying."),
                ("Length Shift:", "Fails when fed short 30–50 word streaming chunks."),
                ("No Localization:", "Cannot highlight which exact sentence triggered suspicion."),
            ],
        ),
        (
            "Keyword / Regex Rules",
            C_AMBER_BG,
            C_ORANGE,
            [
                ("High False Alarms:", "Triggers when a victim asks 'Is this a scam?' in a real call."),
                ("Brittle:", "Easily bypassed by paraphrased social-engineering scripts."),
                ("Context Blind:", "Cannot distinguish legitimate billing from coercive urgency."),
            ],
        ),
        (
            "Multiple Instance Learning (Ours)",
            C_GREEN_BG,
            C_GREEN,
            [
                ("Bag-to-Window Learning:", "Trains on full-call labels, learns sharp window scores."),
                ("Clean Streaming Discard:", "Drop pooling layer at inference; score X-word chunks live."),
                ("Parameterized X:", "Configurable window size X (15–100 words) & stride."),
            ],
        ),
    ]
    for i, (ctitle, bgc, acc, items) in enumerate(cards_s2):
        x = 0.65 + i * 4.10
        _add_card(s2, x, 2.85, 3.85, 3.85, fill_color=bgc, border_color=C_SLATE_300, accent_top=acc)
        _add_textbox(s2, x + 0.18, 3.05, 3.5, 0.4, ctitle, font_size=16, bold=True, color=C_NAVY)
        _add_bullets(s2, x + 0.16, 3.55, 3.52, 3.0, items, font_size=13.5, space_after=10)

    _add_notes(
        s2,
        "In our VoiceGuard proposal, we need real-time local alerts before sensitive information is disclosed. "
        "The core ML bottleneck is supervision granularity: we have 1,280 training conversations labeled only at the "
        "call level, with zero timestamps for where the scam happens. A full-call classifier waits too long, and "
        "keyword rules misfire when someone legitimately discusses scams. Multiple Instance Learning solves this directly.",
    )

    # ------------------------------------------------------------------
    # SLIDE 3 — MIL Architecture & Mathematical Formulation
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank_layout)
    _add_header(s3, "Part 2: Methodology", "Instance-Space MIL Architecture & Regularized Loss", 3)

    # Top flow diagram (5 connected boxes)
    steps = [
        ("1. Conversation Bag", "Full call (Y ∈ {0,1})\nTurn parser +\n35% tag dropout", C_CARD, C_SLATE_600),
        ("2. X-Word Slicer", "Overlapping X words\n(default X=50, s=20)\n±20% train jitter", C_CARD, C_BLUE),
        ("3. Window Classifier", "DeBERTa-v3-small +\nMasked Mean Pool +\nLinear Head → z_i", C_BLUE_BG, C_BLUE_DARK),
        ("4. Instance Pooling", "Smooth LogSumExp\n(τ=3.0, bag-size\nnormalized) → Z_bag", C_AMBER_BG, C_ORANGE),
        ("5. Composite Loss", "Bag BCE +\n0.30 Neg Window BCE\n+ 0.05 Pos Sparsity", C_GREEN_BG, C_GREEN),
    ]
    for i, (stitle, sbody, sbg, sacc) in enumerate(steps):
        x = 0.55 + i * 2.48
        _add_card(s3, x, 1.40, 2.24, 1.75, fill_color=sbg, border_color=sacc, accent_top=sacc)
        _add_textbox(s3, x + 0.10, 1.54, 2.04, 0.35, stitle, font_size=13.5, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
        _add_textbox(s3, x + 0.10, 1.94, 2.04, 1.10, sbody, font_size=12, color=C_SLATE_900, align=PP_ALIGN.CENTER)
        if i < len(steps) - 1:
            _add_textbox(s3, x + 2.23, 2.05, 0.28, 0.4, "→", font_size=20, bold=True, color=C_BLUE, align=PP_ALIGN.CENTER)

    # Left bottom card: Mathematical formulation
    _add_card(s3, 0.55, 3.45, 7.15, 3.35, fill_color=C_WHITE, border_color=C_SLATE_300, accent_top=C_BLUE_DARK)
    _add_textbox(s3, 0.80, 3.62, 6.7, 0.35, "Why Instance-Space LSE + Anti-Collapse Regularization?", font_size=16, bold=True, color=C_NAVY)
    _add_bullets(
        s3,
        0.78,
        4.05,
        6.72,
        2.65,
        [
            ("Bag-Size Normalized LSE:", "Z_bag = (1/τ)·(log Σ exp(τ·z_i) − log N). Strictly positive gradients prevent hard-max dead neurons and stop long benign calls from drifting upward."),
            ("Strict Negative Law (λ_neg = 0.30):", "When Y = 0, every window is strictly non-scam (y_i = 0). Supervising all negative windows directly eliminates hidden false-positive phrases."),
            ("Positive Sparsity (λ_sparse = 0.05):", "Penalizes mean window probability in Y = 1 bags so benign greetings ('Hello, is this John?') stay near 0 instead of saturating to 1."),
        ],
        font_size=13,
        space_after=8,
    )

    # Right bottom card: Inference discard
    _add_card(s3, 7.95, 3.45, 4.83, 3.35, fill_color=C_NAVY, border_color=C_NAVY, accent_top=C_ORANGE)
    _add_textbox(s3, 8.20, 3.65, 4.35, 0.40, "Clean Streaming Deployment", font_size=17, bold=True, color=C_WHITE)
    _add_textbox(
        s3,
        8.20,
        4.12,
        4.35,
        1.15,
        "At inference & ONNX export, Step 4 (MIL Pooling) is completely discarded!\n\n"
        "Only Step 3 (WindowScamClassifier) is deployed on a rolling X-word buffer.",
        font_size=13.5,
        color=C_SLATE_300,
    )
    _add_card(s3, 8.20, 5.45, 4.35, 1.05, fill_color=C_SLATE_900, border_color=C_BLUE)
    _add_textbox(
        s3,
        8.35,
        5.55,
        4.05,
        0.85,
        "Hysteresis Alert Engine:\n• Immediate spike: p_t ≥ 0.60\n• Sustained cue: 2 windows ≥ 0.44 (+ cooldown)",
        font_size=12.5,
        bold=True,
        color=C_WHITE,
    )

    _add_notes(
        s3,
        "A subtle pitfall with standard Attention-MIL is that embedding-space attention weights require normalizing "
        "across an entire bag, so you can't cleanly drop pooling for single-window streaming. Instead, we score every "
        "window independently in logit space and aggregate with bag-size-normalized LogSumExp. Adding direct negative-bag "
        "window BCE and light positive-bag sparsity prevents collapse—and lets us discard pooling completely at deployment.",
    )

    # ------------------------------------------------------------------
    # SLIDE 4 — Engineering Safeguards & Anti-Shortcut Design
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank_layout)
    _add_header(s4, "Part 2: Methodology & Engineering", "4 Critical Safeguards That Prevented Shortcut Learning & Failures", 4)

    quads = [
        (
            "1. Speaker-Tag Dropout & Invariant Counting",
            C_BLUE_BG,
            C_BLUE,
            [
                ("Problem:", "Dataset has inline caller:/receiver: tags, but live Whisper STT is often un-diarized."),
                ("Solution:", "35% random tag dropout during training; X always counts spoken content words."),
                ("Result:", "Raw ASR (no tags) achieves 1.0000 PR-AUC and 0.9938 F1."),
            ],
        ),
        (
            "2. Turn-Boundary Stitching + Negative Controls",
            C_GREEN_BG,
            C_GREEN,
            [
                ("Problem:", "No ground-truth window labels exist, and naive splicing lets models cheat on topic-shift seams."),
                ("Solution:", "Splice scam turns into benign calls (Y=1) AND splice benign+benign controls (Y=0)."),
                ("Result:", "Zero seam cheating (0.31% benign-control FPR) + exact localization metrics."),
            ],
        ),
        (
            "3. Parameterized X with ±20% Training Jitter",
            C_AMBER_BG,
            C_ORANGE,
            [
                ("Problem:", "Real calls have variable chunk sizes and important scam cues near the end of calls."),
                ("Solution:", "Right-aligned tail windows (zero dropped words) + ±20% window-size jitter."),
                ("Result:", "One X=50 checkpoint generalizes smoothly across X=35 to X=100 without retraining."),
            ],
        ),
        (
            "4. RTX 3070 8 GB Memory & Precision Hardening",
            C_CARD,
            C_SLATE_900,
            [
                ("Bug Caught:", "transformers 5.24 loads DeBERTa-v3 in fp16 by default → NaN on AdamW step 1."),
                ("Solution:", "Enforced fp32 master weights + Ampere bf16 autocast + chunked window encoding (≤32)."),
                ("Result:", "Zero NaNs, peak 5.9 GB VRAM, 50% smaller bf16 checkpoints (270 MB)."),
            ],
        ),
    ]
    positions = [(0.65, 1.38), (6.80, 1.38), (0.65, 4.22), (6.80, 4.22)]
    for (qtitle, qbg, qacc, qitems), (qx, qy) in zip(quads, positions):
        _add_card(s4, qx, qy, 5.90, 2.60, fill_color=qbg, border_color=C_SLATE_300, accent_top=qacc)
        _add_textbox(s4, qx + 0.20, qy + 0.16, 5.5, 0.35, qtitle, font_size=15, bold=True, color=C_NAVY)
        _add_bullets(s4, qx + 0.18, qy + 0.58, 5.55, 1.95, qitems, font_size=12.8, space_after=6)

    _add_notes(
        s4,
        "Four practical engineering decisions separated a brittle toy prototype from a production-ready local detector. "
        "Especially notable: adding matched benign-in-benign spliced negative controls prevented the model from cheating on "
        "topic-shift boundaries, and catching transformers 5.24's default fp16 weight loading fixed an immediate NaN failure.",
    )

    # ------------------------------------------------------------------
    # SLIDE 5 — Headline Results KPI Hero Slide
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank_layout)
    _add_header(s5, "Part 3: Core Results (Held-Out Test Set)", "VoiceGuard Stage 1 Beats Every Accuracy & Latency Target", 5)

    kpis = [
        ("1.000", "Test Bag ROC-AUC", "320 held-out calls\n100% Scam Recall (0 FN)\n0.9907–1.0000 F1", C_BLUE, C_BLUE_BG),
        ("0.983", "Needle Window AUC", "3,080 held-out windows\n99.3%–100% Top-1 Hit\n0.31% Benign-Ctrl FPR", C_GREEN, C_GREEN_BG),
        ("141×", "Signal-to-Control SNR", "0.7854 scam windows vs.\n0.0056 spliced benign\nZero seam cheating", C_ORANGE, C_AMBER_BG),
        ("9.24 ms", "CPU Streaming Latency", "ONNX INT8 (163.7 MB)\n5.4× faster than <50 ms\n4.4× faster than PT CPU", C_BLUE_DARK, C_CARD),
    ]
    for i, (num, lbl, desc, col, bgc) in enumerate(kpis):
        x = 0.65 + i * 3.08
        _add_card(s5, x, 1.65, 2.86, 3.65, fill_color=bgc, border_color=C_SLATE_300, accent_top=col)
        _add_textbox(s5, x + 0.12, 2.05, 2.62, 0.85, num, font_size=44, bold=True, color=col, align=PP_ALIGN.CENTER)
        _add_textbox(s5, x + 0.12, 3.00, 2.62, 0.40, lbl, font_size=15.5, bold=True, color=C_NAVY, align=PP_ALIGN.CENTER)
        _add_textbox(s5, x + 0.15, 3.55, 2.56, 1.50, desc, font_size=13, color=C_SLATE_600, align=PP_ALIGN.CENTER)

    _add_card(s5, 0.65, 5.65, 12.05, 1.15, fill_color=C_NAVY, border_color=C_NAVY)
    _add_textbox(
        s5,
        0.95,
        5.82,
        11.45,
        0.82,
        "All test evaluations run strictly on the standalone WindowScamClassifier (MIL pooling discarded) using the untouched "
        "320-call Hugging Face test split + 300 held-out stitched calls. Automated test suite: 23/23 unit & integration tests passing.",
        font_size=14,
        color=C_WHITE,
    )

    _add_notes(
        s5,
        "Here is the executive summary of our held-out test results—strictly after discarding the pooling layer. "
        "We achieved 1.000 conversation ROC-AUC with zero false negatives, 0.983 window-level localization AUC, "
        "a 141x separation between scam needles and benign controls, and 9.24 ms single-window CPU latency—over 5x "
        "faster than our original 50 ms target.",
    )

    # ------------------------------------------------------------------
    # SLIDE 6 — Training Dynamics Graph
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank_layout)
    _add_header(s6, "Part 3: Core Results", "Training Dynamics: Why Composite Localization Checkpointing Matters", 6)
    _add_picture_fit(s6, FIG_DIR / "01_training_dynamics.png", 0.55, 1.25, 12.23, 4.55)

    _add_card(s6, 0.55, 5.90, 12.23, 1.05, fill_color=C_CARD, border_color=C_SLATE_300)
    _add_bullets(
        s6,
        0.75,
        5.97,
        11.85,
        0.92,
        [
            ("Neg-Bag Loss Collapsed 248×:", "0.2680 → 0.0011 across 8 epochs while positive-bag mean probability stabilized at ~0.58 (no collapse)."),
            ("Composite Selection Beat Bag-Only Early Stopping:", "Val Bag PR-AUC saturated at 1.00 on Epoch 1, yet window localization sharpened from 0.874 → 0.9832 by Epoch 6."),
        ],
        font_size=12.5,
        space_after=4,
    )
    _add_notes(
        s6,
        "Looking at Panel B is a major practical lesson for MIL: conversation-level PR-AUC hits 1.000 on the very first epoch. "
        "If you stop early based on conversation accuracy, you leave over 10 points of window localization AUC on the table. "
        "Using our held-out validation needle benchmark let the model continue sharpening from 0.874 to 0.9832 at Epoch 6.",
    )

    # ------------------------------------------------------------------
    # SLIDE 7 — Multi-Window-Size Comparison Graph (4-panel centerpiece)
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank_layout)
    _add_header(s7, "Part 4: Window-Size (X) Study", "11-Variant Benchmark: Runtime Resizing vs. Dedicated Training", 7)
    _add_picture_fit(s7, FIG_DIR / "02_window_size_tradeoffs.png", 0.45, 1.18, 8.75, 5.82)

    _add_card(s7, 9.35, 1.25, 3.45, 5.65, fill_color=C_WHITE, border_color=C_SLATE_300, accent_top=C_ORANGE)
    _add_textbox(s7, 9.52, 1.42, 3.12, 0.40, "Key Discoveries", font_size=16, bold=True, color=C_NAVY)
    _add_bullets(
        s7,
        9.50,
        1.88,
        3.15,
        4.95,
        [
            ("Zero False Negatives:", "FN = 0 across all 11 variants (100% scam recall)."),
            ("Short Windows (X=15–25):", "Dedicated X=25 cuts FPs 3.2–3.6× (16→5 at X=25; 43→12 at X=15) with 0.27% ctrl FPR."),
            ("Surprise Winner at X=80:", "Evaluating the X=50 model at X=80 reaches 1.0000 Bag F1 (0 FP, 0 FN), 0.990 WinAUC, 100% Top-1 Hit & 0.717 IoU—beating dedicated X=80!"),
            ("Why?", "50-word MIL training forces sharper phrase discrimination; 80-word inference adds context without losing sharpness."),
        ],
        font_size=12.5,
        space_after=8,
    )
    _add_notes(
        s7,
        "We evaluated 11 configurations across X from 15 to 100 words, comparing zero-retrain runtime resizing of our X=50 "
        "model against dedicated models trained at X=25 and X=80. Two actionable discoveries emerged: below X=35, dedicated "
        "X=25 training cuts false positives over 3x; above X=50, our X=50 model evaluated at X=80 actually outperforms dedicated "
        "X=80 with zero false positives and 0.717 Top-1 IoU.",
    )

    # ------------------------------------------------------------------
    # SLIDE 8 — Decision Matrix Table for Choosing X
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank_layout)
    _add_header(s8, "Part 4: Window-Size (X) Study", "Operational Trade-Off Table: Selecting X for Deployment", 8)

    headers = ["Use Case / Preset", "Model Checkpoint", "Eval X / Stride", "Bag F1 (FP)", "Raw-ASR F1", "Needle WinAUC", "Top-1 Hit / IoU", "Ctrl FPR", "Words→Alert"]
    rows_data = [
        ["Ultra-Fast Alert", "x25_dedicated (.safetensors)", "15 / 6", "0.9639 (12)", "0.9846", "0.8840", "96.0% / 0.192", "0.33%", "26.1w"],
        ["Fast Live Shield", "x25_dedicated (.safetensors)", "25 / 10", "0.9846 (5)", "0.9938", "0.9255", "98.0% / 0.323", "0.27%", "33.4w"],
        ["Balanced Default ★", "x50_trained (ONNX INT8)", "50 / 20", "0.9907 (3)", "0.9938", "0.9830", "99.3% / 0.577", "0.31%", "41.0w"],
        ["Max Precision ★", "x50_trained (.safetensors)", "80 / 32", "1.0000 (0)", "1.0000", "0.9900", "100% / 0.717", "0.11%", "56.9w"],
        ["Zero-FPR Audit", "x50_trained (.safetensors)", "100 / 40", "1.0000 (0)", "1.0000", "0.9938", "99.3% / 0.659", "0.00%", "70.0w"],
    ]

    tbl_shape = s8.shapes.add_table(len(rows_data) + 1, len(headers), Inches(0.55), Inches(1.42), Inches(12.23), Inches(3.55))
    tbl = tbl_shape.table
    col_widths = [1.75, 2.35, 1.15, 1.18, 1.05, 1.18, 1.40, 0.97, 1.20]
    for ci, cw in enumerate(col_widths):
        tbl.columns[ci].width = Inches(cw)

    for ci, h in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = C_NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER if ci >= 2 else PP_ALIGN.LEFT
        run = p.add_run()
        run.text = h
        run.font.name = FONT_MAIN
        run.font.size = Pt(11.5)
        run.font.bold = True
        run.font.color.rgb = C_WHITE

    for ri, rdata in enumerate(rows_data, start=1):
        is_highlight = ri in (3, 4)
        for ci, val in enumerate(rdata):
            cell = tbl.cell(ri, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = C_BLUE_BG if is_highlight else (C_WHITE if ri % 2 == 1 else C_CARD)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if ci >= 2 else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = val
            run.font.name = FONT_MAIN
            run.font.size = Pt(11.5)
            run.font.bold = (ci == 0) or is_highlight
            run.font.color.rgb = C_BLUE_DARK if (is_highlight and ci in (0, 3, 5)) else C_SLATE_900

    _add_card(s8, 0.55, 5.25, 12.23, 1.55, fill_color=C_AMBER_BG, border_color=C_ORANGE)
    _add_textbox(s8, 0.80, 5.38, 11.7, 0.35, "Recommended VoiceGuard Two-Tier Cascade Strategy", font_size=15, bold=True, color=C_NAVY)
    _add_textbox(
        s8,
        0.80,
        5.75,
        11.7,
        0.95,
        "Run the single X=50 ONNX INT8 model on CPU at X=50 (stride 20) for real-time sub-10 ms streaming alerts (~15 sec of speech), "
        "or swap in the saved X=25 checkpoint if ultra-early 10-second interruption is prioritized. Escalate borderline spikes to Stage 2/3 RAG+LLM.",
        font_size=13.5,
        color=C_SLATE_900,
    )
    _add_notes(
        s8,
        "This decision table lets any product or security team pick their exact operating point along the speed-vs-precision Pareto curve. "
        "At average conversational speech rates of ~150 words per minute, 33 words is about 13 seconds and 41 words is ~16 seconds—meeting "
        "VoiceGuard's 20-second early-warning goal from the proposal.",
    )

    # ------------------------------------------------------------------
    # SLIDE 9 — Per-Scenario Breakdown & Anti-Shortcut Proof
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank_layout)
    _add_header(s9, "Part 5: Localization & Anti-Shortcut Proof", "Per-Scenario Breakdown & 141× Signal-to-Control Separation", 9)
    _add_picture_fit(s9, FIG_DIR / "03_per_scenario_and_separation.png", 0.55, 1.25, 12.23, 4.55)

    _add_card(s9, 0.55, 5.90, 12.23, 1.05, fill_color=C_CARD, border_color=C_SLATE_300)
    _add_bullets(
        s9,
        0.75,
        5.97,
        11.85,
        0.92,
        [
            ("7/8 Scenarios at 100.0% Accuracy:", "All 4 scam types (ssn, refund, support, reward) hit 100% recall (p=0.9999); only 3 telemarketing FPs at X=50 (0 at X=80)."),
            ("Anti-Shortcut Verified:", "Benign+Benign spliced controls average p=0.0056 (0.31% FPR) vs. 0.7854 on true scam needles—proving zero seam cheating."),
        ],
        font_size=12.5,
        space_after=4,
    )
    _add_notes(
        s9,
        "Panel A breaks down all 8 scenario categories on the 320 held-out test calls. Telemarketing is naturally the hardest benign class "
        "because pushy promotional pitches share urgency cues with reward scams, accounting for the only 3 false positives at X=50. "
        "Panel B proves our model is not cheating on splice seams: benign-in-benign controls stay at p=0.0056—141x below scam needles.",
    )

    # ------------------------------------------------------------------
    # SLIDE 10 — Causal Faithfulness Verification
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank_layout)
    _add_header(s10, "Part 5: Localization & Faithfulness", "Causal Deletion Faithfulness: Top Windows Truly Drive Predictions", 10)
    _add_picture_fit(s10, FIG_DIR / "04_deletion_faithfulness.png", 0.55, 1.25, 12.23, 4.55)

    _add_card(s10, 0.55, 5.90, 12.23, 1.05, fill_color=C_CARD, border_color=C_SLATE_300)
    _add_bullets(
        s10,
        0.75,
        5.97,
        11.85,
        0.92,
        [
            ("Sharp Signal Collapse on Realistic Calls:", "Deleting the top-5 windows drops bag probability from 0.943 → 0.090 vs. 0.829 for random deletion (+0.3881 gap)."),
            ("Methodological Insight:", "Short ~250w synthetic scam calls contain scam pitches across most turns—stitched needle benchmarks are essential to verify true MIL localization."),
        ],
        font_size=12.5,
        space_after=4,
    )
    _add_notes(
        s10,
        "To prove causality rather than correlation, we ran deletion faithfulness curves. On realistic stitched calls, removing the top-5 "
        "predicted windows collapses the conversation scam probability from 94.3% down to 9.0%, whereas deleting 5 random windows leaves it at 82.9%.",
    )

    # ------------------------------------------------------------------
    # SLIDE 11 — Live Streaming & ONNX CPU Deployment
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank_layout)
    _add_header(s11, "Part 6: Real-Time Deployment", "Live Streaming Pulse & 9.24 ms ONNX INT8 CPU Inference", 11)
    _add_picture_fit(s11, FIG_DIR / "05_live_streaming_pulse.png", 0.45, 1.22, 6.45, 4.70)
    _add_picture_fit(s11, FIG_DIR / "06_deployment_latency_footprint.png", 7.00, 1.22, 5.88, 4.70)

    _add_card(s11, 0.45, 6.02, 6.45, 0.95, fill_color=C_GREEN_BG, border_color=C_GREEN)
    _add_textbox(
        s11,
        0.62,
        6.10,
        6.15,
        0.80,
        "Streaming Proof: Rectangular spike (0.0009 → 0.9999 → 0.0014) locked to words 116–199. "
        "Benign call #200 stays silent (p=0.003) even when 'scam' is spoken!",
        font_size=11.8,
        bold=True,
        color=C_NAVY,
    )

    _add_card(s11, 7.00, 6.02, 5.88, 0.95, fill_color=C_BLUE_BG, border_color=C_BLUE)
    _add_textbox(
        s11,
        7.16,
        6.10,
        5.58,
        0.80,
        "Deployment Proof: ONNX INT8 (163.7 MB) hits 9.24 ms/window on CPU (4.4× faster than PyTorch CPU) "
        "with 1.0000 ROC-AUC & 0.9936 Needle WinAUC.",
        font_size=11.8,
        bold=True,
        color=C_NAVY,
    )
    _add_notes(
        s11,
        "On the left, we feed a live mixed call word-by-word into our ONNX INT8 streaming detector with pooling discarded. "
        "Probability jumps from 0.0009 to 0.9999 strictly inside the ground-truth scam span and drops straight back to 0.0014. "
        "Below it, on benign call #200, the receiver literally asks if it is a scam to get personal information—and the model scores 0.003! "
        "On the right, ONNX INT8 achieves 9.24 ms per window on CPU—faster single-window latency than even GPU launch overhead.",
    )

    # ------------------------------------------------------------------
    # SLIDE 12 — Summary, Next Steps & Closing (Midnight Navy)
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank_layout)
    _set_bg(s12, C_NAVY)
    _add_textbox(s12, 0.85, 0.70, 10.0, 0.35, "Project Summary & Roadmap", font_size=14, bold=True, color=C_BLUE)
    _add_textbox(s12, 0.85, 1.05, 11.5, 0.75, "VoiceGuard Stage 1 Complete — Ready for Full Pipeline Integration", font_size=30, bold=True, color=C_WHITE)

    _add_card(s12, 0.85, 2.05, 5.65, 3.65, fill_color=C_SLATE_900, border_color=C_BLUE, accent_top=C_GREEN)
    _add_textbox(s12, 1.10, 2.22, 5.15, 0.38, "Delivered & Verified", font_size=17, bold=True, color=C_WHITE)
    _add_bullets(
        s12,
        1.08,
        2.68,
        5.20,
        2.90,
        [
            ("End-to-End Package:", "Modular scam-mil CLI (train, eval, sweep, save-weights, export-onnx, compare-windows, infer) + 23/23 passing tests."),
            ("Standalone Artifacts:", "Saved .safetensors/.pt (x25, x50, x80, 0.00e+00 parity), 163.7 MB ONNX INT8, and interactive HTML heatmaps."),
            ("Repository & Docs:", "Published to github.com/NadavBarda/VoiceGuard with full illustrated results report."),
        ],
        font_size=13,
        text_color=C_SLATE_300,
        lead_color=C_WHITE,
        space_after=10,
    )

    _add_card(s12, 6.80, 2.05, 5.65, 3.65, fill_color=C_SLATE_900, border_color=C_ORANGE, accent_top=C_ORANGE)
    _add_textbox(s12, 7.05, 2.22, 5.15, 0.38, "Next Steps (Full VoiceGuard System)", font_size=17, bold=True, color=C_WHITE)
    _add_bullets(
        s12,
        7.03,
        2.68,
        5.20,
        2.90,
        [
            ("Unseen-Scam Generalization:", "Run built-in Leave-One-Scam-Type-Out (LOTO) sweep & add real-world scam corpora."),
            ("Whisper ASR Robustness:", "Add lowercase, dropped-punctuation, and telephony WER noise augmentation."),
            ("Stage 2 & 3 Cascade:", "Connect 9.24 ms ONNX Fast-Path spikes into Qdrant BGE-M3 RAG & local Qwen3-8B reasoning + episodic memory."),
        ],
        font_size=13,
        text_color=C_SLATE_300,
        lead_color=C_WHITE,
        space_after=10,
    )

    bar12 = s12.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.85), Inches(6.05), Inches(1.15), Inches(0.08))
    bar12.fill.solid()
    bar12.fill.fore_color.rgb = C_ORANGE
    bar12.line.fill.background()
    _add_textbox(s12, 0.85, 6.28, 11.5, 0.45, "Thank you for listening — Questions & Feedback Welcome!", font_size=18, bold=True, color=C_SLATE_300)

    _add_notes(
        s12,
        "To wrap up: we delivered a fully tested, locally trained, 9.24 ms CPU-ready Stage 1 Fast-Path scam-window "
        "detector with 100% recall, 0.983–0.994 localization AUC, and complete open documentation on GitHub. "
        "Next, we will run LOTO generalization benchmarks, add Whisper ASR noise augmentation, and plug Stage 1 "
        "directly into VoiceGuard's Qdrant RAG and local LLM cascade. Thank you—happy to take questions!",
    )

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    return OUT_PPTX


def _img_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def build_html_deck() -> Path:
    """Build a self-contained browser-presentable HTML slide deck with speaker notes & print-to-PDF."""
    imgs = {name: _img_data_uri(FIG_DIR / name) for name in (
        "01_training_dynamics.png",
        "02_window_size_tradeoffs.png",
        "03_per_scenario_and_separation.png",
        "04_deletion_faithfulness.png",
        "05_live_streaming_pulse.png",
        "06_deployment_latency_footprint.png",
    )}

    slides_html = [
        # 1. Cover
        f"""
        <section class="slide dark cover" data-notes="Welcome everyone. Today I'm presenting the completed Stage 1 Fast-Path ML engine for VoiceGuard: a 100% local, privacy-preserving scam-window detector trained strictly from weak conversation-level labels.">
          <div class="kicker">Machine Learning Project — Stage 1 Fast-Path Results</div>
          <h1>VoiceGuard: Local MIL Scam-Window Detector</h1>
          <p class="subtitle">Pinpointing X-word scam signals in live phone streams using Multiple Instance Learning,<br/>DeBERTa-v3-small, and 9.24 ms CPU ONNX INT8 inference — trained only on full-call labels.</p>
          <div class="accent-bar"></div>
          <div class="meta-line">Nadav Barda &nbsp;|&nbsp; github.com/NadavBarda/VoiceGuard &nbsp;|&nbsp; Dataset: BothBosu/scam-dialogue &nbsp;|&nbsp; RTX 3070 &amp; CPU ONNX</div>
        </section>""",

        # 2. Problem
        """
        <section class="slide light" data-notes="VoiceGuard must alert seniors within seconds using 100% local sub-50ms screening, but training datasets only provide full-call labels. Multiple Instance Learning bridges full-call labels to live X-word streaming windows.">
          <div class="kicker">Part 1: Problem Statement &amp; Motivation</div>
          <h2>The Live Detection Challenge: Full-Call Labels, Real-Time Windows</h2>
          <div class="banner blue">
            <strong>VoiceGuard Stage 1 Goal:</strong> Alert seniors within seconds—before sharing an OTP, SSN, or gift card—using 100% local &lt;50 ms screening. Yet <code>BothBosu/scam-dialogue</code> (1,280 train / 320 test, 8 scenario types) labels only <em>entire calls</em> (Y ∈ {0,1}), not per-window spans.
          </div>
          <div class="grid-3">
            <div class="card top-red">
              <h3>Naive Full-Call Classifier</h3>
              <ul><li><strong>Too Late:</strong> Waits until call completion.</li><li><strong>Length Shift:</strong> Degrades on short 30–50w chunks.</li><li><strong>No Localization:</strong> Cannot pinpoint scam phrases.</li></ul>
            </div>
            <div class="card top-orange">
              <h3>Keyword / Regex Rules</h3>
              <ul><li><strong>False Alarms:</strong> Fires when victims ask "Is this a scam?".</li><li><strong>Brittle:</strong> Broken by paraphrased scripts.</li><li><strong>Context Blind:</strong> Confuses urgent sales with fraud.</li></ul>
            </div>
            <div class="card top-green">
              <h3>Multiple Instance Learning (Ours)</h3>
              <ul><li><strong>Weak Supervision:</strong> Full-call labels → sharp window scores.</li><li><strong>Clean Discard:</strong> Drop pooling layer for live streaming.</li><li><strong>Parameterized X:</strong> Configurable window length X &amp; stride.</li></ul>
            </div>
          </div>
        </section>""",

        # 3. Method
        """
        <section class="slide light" data-notes="We use instance-space LogSumExp pooling so each window is scored independently and pooling can be discarded cleanly at deployment. Strict negative-bag window supervision and light positive-bag sparsity prevent collapse.">
          <div class="kicker">Part 2: Methodology</div>
          <h2>Instance-Space MIL Architecture &amp; Regularized Loss</h2>
          <div class="pipeline">
            <div class="pbox"><strong>1. Conversation Bag</strong><span>Call (Y ∈ {0,1}) + 35% tag dropout</span></div><div class="arr">→</div>
            <div class="pbox"><strong>2. X-Word Slicer</strong><span>Overlapping X=50, s=20 (±20% jitter)</span></div><div class="arr">→</div>
            <div class="pbox pblue"><strong>3. Window Classifier</strong><span>DeBERTa-v3-small + Mean Pool → z<sub>i</sub></span></div><div class="arr">→</div>
            <div class="pbox pamber"><strong>4. LSE Pooling</strong><span>(1/τ)(log Σ e<sup>τz<sub>i</sub></sup> − log N) → Z<sub>bag</sub></span></div><div class="arr">→</div>
            <div class="pbox pgreen"><strong>5. Composite Loss</strong><span>Bag BCE + 0.30 Neg BCE + 0.05 Sparsity</span></div>
          </div>
          <div class="grid-2">
            <div class="card top-blue">
              <h3>Anti-Collapse Formulation</h3>
              <ul>
                <li><strong>Bag-Size Normalized LSE (τ=3.0):</strong> Smooth positive gradients eliminate hard-max cold-start collapse and prevent upward drift on long negative bags.</li>
                <li><strong>Strict Negative Law (λ<sub>neg</sub>=0.30):</strong> Supervises every window of Y=0 calls to 0, suppressing false-positive phrases.</li>
                <li><strong>Positive Sparsity (λ<sub>sparse</sub>=0.05):</strong> Keeps benign greetings inside scam calls near 0.</li>
              </ul>
            </div>
            <div class="card dark-card top-orange">
              <h3>Clean Streaming Deployment</h3>
              <p>At inference &amp; ONNX export, <strong>Step 4 (MIL Pooling) is completely discarded</strong>. Only Step 3 (<code>WindowScamClassifier</code>) scores live X-word chunks.</p>
              <div class="inner-box"><strong>Hysteresis Alert Engine:</strong><br/>• Immediate spike: p<sub>t</sub> ≥ 0.60<br/>• Sustained cue: 2 consecutive windows ≥ 0.44 (+ cooldown)</div>
            </div>
          </div>
        </section>""",

        # 4. Safeguards
        """
        <section class="slide light" data-notes="Four practical safeguards prevented shortcut learning and training instability, including matched benign-in-benign spliced negative controls and fixing transformers 5.24 default fp16 weight loading.">
          <div class="kicker">Part 2: Methodology &amp; Engineering</div>
          <h2>4 Critical Safeguards Against Shortcut Learning &amp; Failures</h2>
          <div class="grid-2">
            <div class="card top-blue"><h3>1. Speaker-Tag Dropout &amp; Invariant Counting</h3><ul><li>35% random tag dropout during training; X counts spoken words regardless of <code>caller:</code>/<code>receiver:</code> tags.</li><li><strong>Result:</strong> Raw ASR (no tags) achieves <strong>1.0000 PR-AUC / 0.9938 F1</strong>.</li></ul></div>
            <div class="card top-green"><h3>2. Turn-Boundary Stitching + Negative Controls</h3><ul><li>Splice scam turns into benign calls (Y=1) <em>and</em> benign+benign controls (Y=0).</li><li><strong>Result:</strong> Zero seam cheating (<strong>0.31%</strong> ctrl FPR) + exact localization metrics.</li></ul></div>
            <div class="card top-orange"><h3>3. Parameterized X + ±20% Jitter + Tail Align</h3><ul><li>Right-aligned final window drops zero end-of-call words; ±20% jitter adds length robustness.</li><li><strong>Result:</strong> One X=50 checkpoint generalizes across X=35–100 with zero retraining.</li></ul></div>
            <div class="card top-dark"><h3>4. RTX 3070 8 GB Memory &amp; Precision Hardening</h3><ul><li>Fixed <code>transformers 5.24</code> default fp16 load bug by enforcing fp32 master weights + Ampere bf16 + chunked forward (≤32).</li><li><strong>Result:</strong> Zero NaNs, peak <strong>5.9 GB VRAM</strong>, compact <strong>270 MB</strong> bf16 checkpoints.</li></ul></div>
          </div>
        </section>""",

        # 5. Headline KPIs
        """
        <section class="slide light" data-notes="Executive summary on the untouched 320-call HF test split + 300 stitched calls with pooling discarded: 1.000 ROC-AUC, 0 false negatives, 0.983 window AUC, 141x SNR, and 9.24 ms CPU latency.">
          <div class="kicker">Part 3: Core Results (Held-Out Test Set)</div>
          <h2>VoiceGuard Stage 1 Beats Every Accuracy &amp; Latency Target</h2>
          <div class="grid-4">
            <div class="kpi top-blue"><div class="num blue">1.000</div><div class="klbl">Test Bag ROC-AUC</div><p>320 held-out calls<br/>100% Recall (0 FN)<br/>0.9907–1.0000 F1</p></div>
            <div class="kpi top-green"><div class="num green">0.983</div><div class="klbl">Needle Window AUC</div><p>3,080 held-out windows<br/>99.3%–100% Top-1 Hit<br/>0.31% Benign-Ctrl FPR</p></div>
            <div class="kpi top-orange"><div class="num orange">141×</div><div class="klbl">Signal-to-Control SNR</div><p>0.7854 scam windows vs.<br/>0.0056 spliced benign<br/>Zero seam cheating</p></div>
            <div class="kpi top-dark"><div class="num darkblue">9.24 ms</div><div class="klbl">CPU Streaming Latency</div><p>ONNX INT8 (163.7 MB)<br/>5.4× faster than &lt;50 ms<br/>4.4× faster than PT CPU</p></div>
          </div>
          <div class="banner dark-banner">All evaluations run strictly on standalone <code>WindowScamClassifier</code> (MIL pooling discarded) on the untouched 320-call HF test split + 300 stitched calls. Automated suite: <strong>23/23 tests passing</strong>.</div>
        </section>""",

        # 6. Training Dynamics
        f"""
        <section class="slide light" data-notes="Conversation-level PR-AUC saturates at 1.000 on Epoch 1, so composite checkpointing with validation needle localization was critical to sharpen window AUC from 0.874 to 0.9832 at Epoch 6.">
          <div class="kicker">Part 3: Core Results</div>
          <h2>Training Dynamics: Composite Checkpointing vs. Bag-Only Saturation</h2>
          <div class="fig-wrap"><img src="{imgs['01_training_dynamics.png']}" alt="Training dynamics"/></div>
          <div class="takeaway"><strong>Key Takeaway:</strong> Neg-bag window loss collapsed <strong>248×</strong> (0.268 → 0.001). Because Val Bag PR-AUC saturated at 1.00 on Epoch 1, composite selection (<code>0.5·Bag PR-AUC + 0.5·Needle WinAUC</code>) continued sharpening localization from <strong>0.874 → 0.9832</strong> (Epoch 6).</div>
        </section>""",

        # 7. Window-Size Study Graph
        f"""
        <section class="slide light" data-notes="Comparing 11 configurations reveals two major findings: below X=35, dedicated X=25 training cuts FPs 3.2-3.6x; at X=80, evaluating our X=50 checkpoint achieves 1.0000 Bag F1 (0 FP, 0 FN) and 0.717 IoU, beating dedicated X=80.">
          <div class="kicker">Part 4: Window-Size (X) Study</div>
          <h2>11-Variant Benchmark: Runtime Resizing vs. Dedicated Training</h2>
          <div class="split-fig">
            <div class="fig-left"><img src="{imgs['02_window_size_tradeoffs.png']}" alt="Window size tradeoffs"/></div>
            <div class="card top-orange side-notes">
              <h3>Key Discoveries</h3>
              <ul>
                <li><strong>0 False Negatives</strong> across all 11 settings (100% recall).</li>
                <li><strong>Short X (15–25):</strong> Dedicated X=25 cuts FPs <strong>3.2–3.6×</strong> (16→5, 43→12) with 0.27% ctrl FPR.</li>
                <li><strong>Surprise Winner (X=80):</strong> Evaluating X=50 at X=80 hits <strong>1.0000 Bag F1 (0 FP)</strong>, 0.990 WinAUC, 100% Top-1 &amp; 0.717 IoU—beating dedicated X=80.</li>
                <li><strong>Why?</strong> Tighter 50w MIL training teaches sharper phrase cues; 80w inference adds context cleanly.</li>
              </ul>
            </div>
          </div>
        </section>""",

        # 8. Selection Table
        """
        <section class="slide light" data-notes="Teams can choose their exact point on the latency-vs-precision curve: X=25 for ~13s alerts, X=50 ONNX INT8 as the balanced CPU default, or X=80 for zero-FP audit precision.">
          <div class="kicker">Part 4: Window-Size (X) Study</div>
          <h2>Operational Trade-Off Table: Selecting X for Deployment</h2>
          <table>
            <thead><tr><th>Use Case</th><th>Model Weights</th><th>Eval X / Stride</th><th>Bag F1 (FP)</th><th>Raw-ASR F1</th><th>Needle WinAUC</th><th>Top-1 Hit / IoU</th><th>Ctrl FPR</th><th>Words→Alert</th></tr></thead>
            <tbody>
              <tr><td>Ultra-Fast Alert</td><td><code>x25_dedicated</code></td><td>15 / 6</td><td>0.9639 (12)</td><td>0.9846</td><td>0.8840</td><td>96.0% / 0.192</td><td>0.33%</td><td><strong>26.1w</strong></td></tr>
              <tr><td>Fast Live Shield</td><td><code>x25_dedicated</code></td><td>25 / 10</td><td>0.9846 (5)</td><td>0.9938</td><td>0.9255</td><td>98.0% / 0.323</td><td>0.27%</td><td>33.4w</td></tr>
              <tr class="hl"><td><strong>Balanced Default ★</strong></td><td><code>x50 ONNX INT8</code></td><td><strong>50 / 20</strong></td><td><strong>0.9907 (3)</strong></td><td><strong>0.9938</strong></td><td><strong>0.9830</strong></td><td><strong>99.3% / 0.577</strong></td><td><strong>0.31%</strong></td><td><strong>41.0w</strong></td></tr>
              <tr class="hl"><td><strong>Max Precision ★</strong></td><td><code>x50_trained</code></td><td><strong>80 / 32</strong></td><td><strong>1.0000 (0)</strong></td><td><strong>1.0000</strong></td><td><strong>0.9900</strong></td><td><strong>100% / 0.717</strong></td><td><strong>0.11%</strong></td><td><strong>56.9w</strong></td></tr>
              <tr><td>Zero-FPR Audit</td><td><code>x50_trained</code></td><td>100 / 40</td><td>1.0000 (0)</td><td>1.0000</td><td><strong>0.9938</strong></td><td>99.3% / 0.659</td><td><strong>0.00%</strong></td><td>70.0w</td></tr>
            </tbody>
          </table>
          <div class="banner amber"><strong>VoiceGuard Recommendation:</strong> Deploy the single <strong>X=50 ONNX INT8</strong> model on CPU at X=50 (9.24 ms/win, ~15s alert) or swap in <strong>X=25</strong> for ~12s early interruption; escalate borderline scores to Stage 2/3 RAG+LLM.</div>
        </section>""",

        # 9. Scenario & Separation
        f"""
        <section class="slide light" data-notes="7 of 8 scenario types achieve 100% test accuracy at X=50 (only 3 telemarketing FPs, 0 at X=80), and matched benign-in-benign controls prove a 141x separation ratio with zero seam cheating.">
          <div class="kicker">Part 5: Localization &amp; Anti-Shortcut Proof</div>
          <h2>Per-Scenario Breakdown &amp; 141× Signal-to-Control Separation</h2>
          <div class="fig-wrap"><img src="{imgs['03_per_scenario_and_separation.png']}" alt="Scenario breakdown"/></div>
          <div class="takeaway"><strong>Key Takeaway:</strong> 7/8 scenarios hit <strong>100%</strong> accuracy at X=50 (only 3 borderline <code>telemarketing</code> FPs, eliminated at X=80). Matched benign+benign controls stay at <strong>p=0.0056</strong> (0.31% FPR) vs. <strong>0.7854</strong> on scam needles.</div>
        </section>""",

        # 10. Deletion Faithfulness
        f"""
        <section class="slide light" data-notes="Deleting the top-5 highest-scoring windows drops stitched bag probability from 0.943 down to 0.090 compared to 0.829 for random removal (+0.3881 faithfulness gap), proving causal localization.">
          <div class="kicker">Part 5: Localization &amp; Faithfulness</div>
          <h2>Causal Deletion Faithfulness: Top Windows Drive the Verdict</h2>
          <div class="fig-wrap"><img src="{imgs['04_deletion_faithfulness.png']}" alt="Deletion faithfulness"/></div>
          <div class="takeaway"><strong>Key Takeaway:</strong> Deleting top-5 windows collapses realistic stitched bag probability <strong>0.943 → 0.090</strong> vs. <strong>0.829</strong> for random removal (<strong>+0.3881 gap</strong>), confirming true localized signal concentration.</div>
        </section>""",

        # 11. Live Streaming & ONNX
        f"""
        <section class="slide light" data-notes="Live ONNX INT8 CPU streaming produces a sharp rectangular pulse locked to words 116-199, stays silent (p=0.003) when the word scam is spoken in a benign insurance call, and runs in 9.24 ms/window.">
          <div class="kicker">Part 6: Real-Time Deployment</div>
          <h2>Live Streaming Pulse &amp; 9.24 ms ONNX INT8 CPU Inference</h2>
          <div class="grid-2 fig-pair">
            <div><img src="{imgs['05_live_streaming_pulse.png']}" alt="Streaming pulse"/><div class="caption green-c"><strong>Streaming Proof:</strong> Sharp pulse (0.0009 → 0.9999 → 0.0014) locked to words 116–199; benign call #200 stays at <strong>p=0.003</strong> even when "scam" is spoken.</div></div>
            <div><img src="{imgs['06_deployment_latency_footprint.png']}" alt="Deployment latency"/><div class="caption blue-c"><strong>Deployment Proof:</strong> ONNX INT8 (163.7 MB) hits <strong>9.24 ms/win</strong> on CPU (4.4× faster than PyTorch CPU) with 1.0000 ROC-AUC &amp; 0.9936 WinAUC.</div></div>
          </div>
        </section>""",

        # 12. Closing
        """
        <section class="slide dark" data-notes="Stage 1 is complete, verified with 23/23 tests, documented, and pushed to GitHub. Next steps are LOTO cross-scenario testing, Whisper ASR noise augmentation, and Stage 2/3 Qdrant RAG + Qwen3 integration. Questions welcome!">
          <div class="kicker">Project Summary &amp; Roadmap</div>
          <h2 class="white-h2">VoiceGuard Stage 1 Complete — Ready for Full Pipeline Integration</h2>
          <div class="grid-2">
            <div class="card dark-card top-green">
              <h3>Delivered &amp; Verified</h3>
              <ul>
                <li><strong>Modular Package:</strong> <code>scam-mil</code> CLI (train, eval, sweep, save-weights, export-onnx, compare-windows, infer) + <strong>23/23 tests</strong>.</li>
                <li><strong>Standalone Weights:</strong> Saved <code>.safetensors</code>/<code>.pt</code> (x25, x50, x80, 0.00e+00 parity), 163.7 MB ONNX INT8, interactive HTML heatmaps.</li>
                <li><strong>Repository:</strong> Published at <code>github.com/NadavBarda/VoiceGuard</code>.</li>
              </ul>
            </div>
            <div class="card dark-card top-orange">
              <h3>Next Steps (Full VoiceGuard System)</h3>
              <ul>
                <li><strong>Unseen-Scam Generalization:</strong> Run built-in LOTO sweep &amp; incorporate additional real-world scam datasets.</li>
                <li><strong>Whisper ASR Noise:</strong> Add lowercase, no-punctuation, and telephony WER augmentation.</li>
                <li><strong>Stage 2 &amp; 3 Cascade:</strong> Route 9.24 ms ONNX spikes into Qdrant BGE-M3 RAG + local Qwen3-8B reasoning &amp; episodic memory.</li>
              </ul>
            </div>
          </div>
          <div class="accent-bar" style="margin-top:24px;"></div>
          <div class="thanks">Thank you for listening — Questions &amp; Feedback Welcome!</div>
        </section>""",
    ]

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>VoiceGuard — Local MIL Scam-Window Detector Presentation</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #020617; font-family: system-ui, -apple-system, 'Segoe UI', sans-serif; overflow: hidden; }}
  .deck {{ width: 100vw; height: 100vh; display: flex; align-items: center; justify-content: center; }}
  .slide {{ display: none; width: min(96vw, calc(96vh * 16 / 9)); height: min(96vh, calc(96vw * 9 / 16)); border-radius: 12px; padding: 34px 48px 36px; position: relative; box-shadow: 0 24px 60px rgba(0,0,0,.55); flex-direction: column; overflow: hidden; }}
  .slide.active {{ display: flex; }}
  .slide.dark {{ background: #0f172a; color: #f8fafc; }}
  .slide.light {{ background: #f8fafc; color: #0f172a; }}
  .cover {{ justify-content: center; padding-left: 72px; }}
  .kicker {{ font-size: 14px; font-weight: 700; color: #0284c7; letter-spacing: .03em; margin-bottom: 6px; text-transform: uppercase; }}
  h1 {{ font-size: 46px; margin: 4px 0 14px; line-height: 1.12; color: #ffffff; }}
  h2 {{ font-size: 28px; margin: 0 0 16px; color: #0f172a; line-height: 1.2; }}
  .white-h2 {{ color: #ffffff; }}
  h3 {{ font-size: 16px; margin: 0 0 8px; color: #0f172a; }}
  .subtitle {{ font-size: 20px; color: #cbd5e1; line-height: 1.45; max-width: 920px; margin: 0 0 26px; }}
  .accent-bar {{ width: 96px; height: 6px; background: #d97706; border-radius: 3px; }}
  .meta-line {{ margin-top: 34px; font-size: 14px; color: #94a3b8; }}
  .thanks {{ margin-top: 14px; font-size: 20px; font-weight: 700; color: #cbd5e1; }}
  .banner {{ padding: 12px 16px; border-radius: 10px; font-size: 14px; line-height: 1.45; margin-bottom: 16px; }}
  .banner.blue {{ background: #eff6ff; border: 1px solid #93c5fd; color: #1e293b; }}
  .banner.amber {{ background: #fff7ed; border: 1px solid #fdba74; color: #1e293b; margin-top: 16px; }}
  .banner.dark-banner {{ background: #0f172a; color: #f8fafc; margin-top: 18px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; flex: 1; }}
  .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; flex: 1; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-top: 8px; }}
  .card {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 16px 18px; }}
  .dark-card {{ background: #1e293b; border-color: #334155; color: #cbd5e1; }}
  .dark-card h3 {{ color: #ffffff; }}
  .inner-box {{ background: #0f172a; border: 1px solid #0284c7; border-radius: 8px; padding: 10px 12px; font-size: 13px; color: #f8fafc; margin-top: 12px; }}
  .top-blue {{ border-top: 4px solid #0284c7; }}
  .top-green {{ border-top: 4px solid #059669; }}
  .top-orange {{ border-top: 4px solid #d97706; }}
  .top-red {{ border-top: 4px solid #dc2626; }}
  .top-dark {{ border-top: 4px solid #1e293b; }}
  ul {{ margin: 0; padding-left: 18px; font-size: 13.5px; line-height: 1.5; }}
  li {{ margin-bottom: 7px; }}
  .pipeline {{ display: flex; align-items: center; gap: 6px; margin-bottom: 18px; }}
  .pbox {{ flex: 1; background: #f1f5f9; border: 1px solid #94a3b8; border-radius: 9px; padding: 11px 10px; text-align: center; font-size: 12.5px; }}
  .pbox strong {{ display: block; margin-bottom: 4px; color: #0f172a; font-size: 13px; }}
  .pblue {{ background: #eff6ff; border-color: #1d4ed8; }}
  .pamber {{ background: #fff7ed; border-color: #d97706; }}
  .pgreen {{ background: #ecfdf5; border-color: #059669; }}
  .arr {{ font-size: 22px; font-weight: 700; color: #0284c7; }}
  .kpi {{ background: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 22px 14px; text-align: center; }}
  .kpi .num {{ font-size: 46px; font-weight: 800; line-height: 1.05; }}
  .kpi .num.blue {{ color: #0284c7; }} .kpi .num.green {{ color: #059669; }} .kpi .num.orange {{ color: #d97706; }} .kpi .num.darkblue {{ color: #1d4ed8; }}
  .kpi .klbl {{ font-size: 15px; font-weight: 700; margin: 10px 0 8px; color: #0f172a; }}
  .kpi p {{ font-size: 13px; color: #475569; margin: 0; line-height: 1.45; }}
  .fig-wrap {{ flex: 1; display: flex; align-items: center; justify-content: center; min-height: 0; }}
  .fig-wrap img {{ max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 6px; }}
  .takeaway {{ margin-top: 10px; background: #f1f5f9; border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px 14px; font-size: 13px; line-height: 1.4; }}
  .split-fig {{ display: grid; grid-template-columns: 2.35fr 1fr; gap: 14px; flex: 1; min-height: 0; }}
  .fig-left {{ display: flex; align-items: center; justify-content: center; min-height: 0; }}
  .fig-left img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
  .side-notes {{ overflow-y: auto; }}
  .fig-pair > div {{ display: flex; flex-direction: column; min-height: 0; }}
  .fig-pair img {{ width: 100%; flex: 1; min-height: 0; object-fit: contain; }}
  .caption {{ margin-top: 8px; padding: 9px 12px; border-radius: 8px; font-size: 12.5px; line-height: 1.38; }}
  .green-c {{ background: #ecfdf5; border: 1px solid #059669; }}
  .blue-c {{ background: #eff6ff; border: 1px solid #0284c7; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; background: #ffffff; border-radius: 8px; overflow: hidden; }}
  th {{ background: #0f172a; color: #ffffff; padding: 10px 8px; text-align: center; }}
  th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) {{ text-align: left; }}
  td {{ padding: 10px 8px; border-bottom: 1px solid #e2e8f0; text-align: center; }}
  tr.hl {{ background: #eff6ff; }}
  code {{ font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.92em; background: rgba(148,163,184,.18); padding: 1px 4px; border-radius: 4px; }}
  .hud {{ position: fixed; bottom: 12px; right: 18px; display: flex; gap: 8px; z-index: 20; }}
  .hud button {{ background: rgba(15,23,42,.85); color: #f8fafc; border: 1px solid #475569; border-radius: 6px; padding: 6px 11px; cursor: pointer; font-size: 12px; }}
  .notes-bar {{ position: fixed; bottom: 52px; left: 50%; transform: translateX(-50%); width: min(900px, 92vw); background: rgba(15,23,42,.95); color: #e2e8f0; border: 1px solid #0284c7; border-radius: 8px; padding: 12px 16px; font-size: 13.5px; line-height: 1.45; display: none; z-index: 25; }}
  .notes-bar.open {{ display: block; }}
  @media print {{
    body {{ background: #fff; overflow: visible; }}
    .hud, .notes-bar {{ display: none !important; }}
    .deck {{ display: block; width: auto; height: auto; }}
    .slide {{ display: flex !important; width: 13.333in; height: 7.5in; page-break-after: always; border-radius: 0; box-shadow: none; }}
  }}
</style>
</head>
<body>
<div class="deck">
{''.join(slides_html)}
</div>
<div class="notes-bar" id="notesBar"></div>
<div class="hud">
  <button onclick="go(-1)">← Prev</button>
  <button id="counter">1 / 12</button>
  <button onclick="go(1)">Next →</button>
  <button onclick="toggleNotes()">Notes (N)</button>
  <button onclick="window.print()">Print / PDF</button>
</div>
<script>
const slides = Array.from(document.querySelectorAll('.slide'));
let cur = 0;
const notesBar = document.getElementById('notesBar');
const counter = document.getElementById('counter');
function render() {{
  slides.forEach((s, i) => s.classList.toggle('active', i === cur));
  counter.textContent = (cur + 1) + ' / ' + slides.length;
  notesBar.textContent = 'Speaker Notes: ' + (slides[cur].dataset.notes || '');
}}
function go(d) {{ cur = Math.max(0, Math.min(slides.length - 1, cur + d)); render(); }}
function toggleNotes() {{ notesBar.classList.toggle('open'); }}
document.addEventListener('keydown', e => {{
  if (['ArrowRight', ' ', 'PageDown'].includes(e.key)) go(1);
  else if (['ArrowLeft', 'PageUp'].includes(e.key)) go(-1);
  else if (e.key.toLowerCase() === 'n') toggleNotes();
}});
render();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html_doc, encoding="utf-8")
    return OUT_HTML


def main() -> None:
    pptx_path = build_pptx()
    html_path = build_html_deck()
    print(f"Generated PPTX: {pptx_path} ({pptx_path.stat().st_size / (1024*1024):.2f} MB)")
    print(f"Generated HTML: {html_path} ({html_path.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
