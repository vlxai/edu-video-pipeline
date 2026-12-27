import json
import os

import numpy as np
from manim import *


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "content", "recommendation-algorithms.json"), encoding="utf-8") as f:
    CONTENT = json.load(f)
with open(os.path.join(ROOT, "out", "timing.json"), encoding="utf-8") as f:
    TIMING = json.load(f)

FONT = "Noto Sans Arabic"
BG = "#0B1020"
PANEL = "#121C33"
PANEL2 = "#182642"
WHITE = "#F5F7FA"
MUTED = "#9FB3C8"
ACCENT = "#FFC857"
CYAN = "#4CC9F0"
GREEN = "#52D273"
RED = "#FF6B6B"
CENTER = np.array([0.0, -0.25, 0.0])
TOTAL_SECTIONS = len(CONTENT["sections"])


def T(txt, size=30, color=WHITE, weight="NORMAL"):
    return Text(txt, font=FONT, font_size=size, color=color, weight=weight, line_spacing=1.22)


def fit(mob, maxw=11.2, maxh=4.4):
    if mob.width > maxw:
        mob.scale(maxw / mob.width)
    if mob.height > maxh:
        mob.scale(maxh / mob.height)
    return mob


def panel(width, height, color=PANEL, stroke=MUTED, stroke_width=1.5, radius=0.18):
    return RoundedRectangle(
        width=width,
        height=height,
        corner_radius=radius,
        fill_color=color,
        fill_opacity=1.0,
        stroke_color=stroke,
        stroke_width=stroke_width,
    )


def build_statement(s):
    heading = fit(T(s.get("heading", ""), 54, WHITE, "BOLD"), 11.4, 3.2)
    sub = fit(T(s.get("sub", ""), 30, CYAN), 10.6, 1.4)
    allg = VGroup(heading, sub).arrange(DOWN, buff=0.55)
    allg.move_to(CENTER)
    line = Rectangle(width=1.1, height=0.055, fill_color=ACCENT, fill_opacity=1, stroke_width=0)
    line.next_to(heading, DOWN, buff=0.28).shift(DOWN * 0.18)
    # place underline between heading and sub
    allg = VGroup(heading, line, sub).arrange(DOWN, buff=0.32)
    allg.move_to(CENTER)
    return [[heading], [line, sub]], heading, [heading, line, sub]


def build_bullets(s):
    heading = fit(T(s.get("heading", ""), 42, ACCENT, "BOLD"), 11.0)
    heading.move_to(CENTER + UP * 1.55)
    rows = []
    stage_mobs = [heading]
    stages = [[heading]]
    for b in s.get("bullets", []):
        txt = fit(T(b, 30, WHITE), 9.8, 1.0)
        dot = Dot(radius=0.065, color=CYAN)
        row = VGroup(txt, dot).arrange(RIGHT, buff=0.28)
        rows.append(row)
    if rows:
        stack = VGroup(*rows).arrange(DOWN, buff=0.34, aligned_edge=RIGHT)
        stack.next_to(heading, DOWN, buff=0.55)
        if stack.get_bottom()[1] < -3.35:
            stack.scale((stack.get_top()[1] + 3.35) / stack.height)
            stack.next_to(heading, DOWN, buff=0.4)
        for row in rows:
            stages.append([row])
            stage_mobs.append(row)
    return stages, heading, stage_mobs


def build_signals(s):
    center_label = fit(T(s.get("center", "أنت"), 38, WHITE, "BOLD"), 1.6, 0.8)
    circle = Circle(radius=1.0, color=ACCENT, fill_color=PANEL2, fill_opacity=1, stroke_width=3)
    circle.move_to(CENTER + UP * 0.1)
    center_label.move_to(circle.get_center())
    center = VGroup(circle, center_label)

    labels = s.get("labels", [])
    positions = [
        (-4.6, 1.55), (0.0, 1.95), (4.6, 1.55),
        (-4.7, -0.85), (4.7, -0.85), (0.0, -2.05),
    ]
    pairs = []
    for i, lab in enumerate(labels):
        x, y = positions[i % len(positions)]
        pos = CENTER + np.array([x, y, 0.0])
        txt = fit(T(lab, 24, WHITE), 3.3, 0.7)
        box = panel(max(2.1, txt.width + 0.55), 0.72, PANEL2, CYAN, 1.8, 0.2)
        pair = VGroup(box, txt)
        pair.move_to(pos)
        line = DashedLine(
            circle.get_center() + (pos - circle.get_center()) / np.linalg.norm(pos - circle.get_center()) * 1.02,
            pos - (pos - circle.get_center()) / np.linalg.norm(pos - circle.get_center()) * 0.45,
            color=MUTED,
            stroke_width=2,
            dash_length=0.09,
        )
        line.set_z_index(-2)
        pair.set_z_index(1)
        pairs.append(VGroup(line, pair))

    stages = [[center]]
    all_mobs = [center]
    for i in range(0, len(pairs), 2):
        group = VGroup(*pairs[i:i + 2])
        stages.append([group])
        all_mobs.append(group)
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 22, MUTED), 10.5)
        note.to_edge(DOWN, buff=0.45)
        stages.append([note])
        all_mobs.append(note)
    return stages, center, all_mobs


def build_compare(s):
    left = s.get("left", {})
    right = s.get("right", {})
    cards = []
    for item, x in ((left, -2.9), (right, 2.9)):
        title = fit(T(item.get("title", ""), 32, ACCENT, "BOLD"), 3.8)
        lines = [fit(T(l, 26, WHITE), 3.9) for l in item.get("lines", [])]
        body = VGroup(title, *lines).arrange(DOWN, buff=0.3)
        box = panel(4.6, 2.9, PANEL, CYAN, 2)
        body.move_to(box.get_center())
        card = VGroup(box, body)
        card.move_to(CENTER + np.array([x, 0.35, 0.0]))
        cards.append(card)
    result_txt = s.get("result")
    result = None
    stages = [cards]
    all_mobs = list(cards)
    if result_txt:
        result = fit(T(result_txt, 30, GREEN, "BOLD"), 11.0)
        result.move_to(CENTER + DOWN * 1.95)
        stages.append([result])
        all_mobs.append(result)
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 21, MUTED), 10.8)
        note.move_to(CENTER + DOWN * 2.9)
        stages.append([note])
        all_mobs.append(note)
    return stages, result or cards[0], all_mobs


def build_matrix(s):
    cols = s.get("cols", ["1", "2", "3", "4", "5"])
    rows = s.get("rows", [])
    ncols = len(cols)
    cell = 0.78
    gap = 0.14
    grid_w = ncols * cell + (ncols - 1) * gap
    x_positions = [grid_w / 2 - cell / 2 - i * (cell + gap) for i in range(ncols)]
    y_positions = [0.85 - j * (cell + gap + 0.15) for j in range(len(rows))]

    labels = []
    row_labels = []
    all_rects = []
    fills_by_row = []
    for i, c in enumerate(cols):
        lab = T(c, 24, MUTED)
        lab.move_to(CENTER + np.array([x_positions[i], y_positions[0] + 0.8, 0.0]))
        labels.append(lab)
    for j, row in enumerate(rows):
        y = y_positions[j]
        row_lab = T(row.get("label", ""), 32, ACCENT, "BOLD")
        row_lab.move_to(CENTER + np.array([grid_w / 2 + 0.8, y, 0.0]))
        row_labels.append(row_lab)
        rects = []
        fills = []
        for i, val in enumerate(row.get("cells", [])[:ncols]):
            rect = RoundedRectangle(
                width=cell, height=cell, corner_radius=0.1,
                fill_color=PANEL, fill_opacity=1, stroke_color=MUTED, stroke_width=1.5,
            )
            rect.move_to(CENTER + np.array([x_positions[i], y, 0.0]))
            rects.append(rect)
            all_rects.append(rect)
            if val:
                fill = RoundedRectangle(
                    width=cell - 0.12, height=cell - 0.12, corner_radius=0.08,
                    fill_color=GREEN if j == 0 else CYAN, fill_opacity=0.78, stroke_width=0,
                )
                fill.move_to(rect.get_center())
                fills.append(fill)
            else:
                fills.append(None)
        fills_by_row.append((rects, fills))
    base = VGroup(*labels, *row_labels, *all_rects)
    stages = [[base]]
    all_mobs = [base]
    for rects, fills in fills_by_row:
        active = [f for f in fills if f is not None]
        if active:
            stages.append(active)
            all_mobs.extend(active)
    note_txt = s.get("note")
    key = base
    if note_txt:
        note = fit(T(note_txt, 22, MUTED), 10.6)
        note.move_to(CENTER + DOWN * 2.55)
        stages.append([note])
        all_mobs.append(note)
        key = note
    return stages, key, all_mobs

def build_vectors(s):
    stages = []
    all_mobs = []
    groups = []
    for idx, key in enumerate(("top", "bottom")):
        item = s.get(key, {})
        label = fit(T(item.get("label", ""), 26, ACCENT, "BOLD"), 4.0)
        label.move_to(CENTER + np.array([0.0, 1.65 - idx * 1.55, 0.0]))
        boxes = []
        vals = item.get("values", [])
        total_w = len(vals) * 1.32 + max(0, len(vals) - 1) * 0.18
        start_x = total_w / 2 - 0.66
        for i, v in enumerate(vals):
            box = panel(1.32, 0.82, PANEL2, CYAN, 1.6, 0.15)
            box.move_to(CENTER + np.array([start_x - i * 1.5, 1.0 - idx * 1.55, 0.0]))
            val = T(str(v), 28, WHITE, "BOLD")
            val.move_to(box.get_center())
            boxes.append(VGroup(box, val))
        group = VGroup(label, *boxes)
        stages.append([group])
        all_mobs.append(group)
        groups.append(group)

    result_txt = s.get("result")
    result_group = None
    if result_txt:
        rlab = T(s.get("result_label", ""), 26, MUTED)
        rval = T(result_txt, 54, GREEN, "BOLD")
        result_group = VGroup(rlab, rval).arrange(RIGHT, buff=0.35)
        result_group.move_to(CENTER + DOWN * 1.25)
        stages.append([result_group])
        all_mobs.append(result_group)
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 22, MUTED), 10.8)
        note.move_to(CENTER + DOWN * 2.5)
        stages.append([note])
        all_mobs.append(note)
    return stages, result_group or groups[0], all_mobs


def build_funnel(s):
    levels = s.get("levels", [])
    widths = [11.6, 8.4, 5.4, 4.2]
    heights = 1.15
    ys = [1.65, 0.25, -1.15, -2.2]
    stages = []
    all_mobs = []
    key = None
    for i, lv in enumerate(levels[:3]):
        box = panel(widths[min(i, len(widths) - 1)], heights, PANEL2 if i < 2 else PANEL, CYAN if i < 2 else ACCENT, 2.2, 0.22)
        box.move_to(CENTER + np.array([0.0, ys[i], 0.0]))
        count = T(lv.get("count", ""), 34, WHITE, "BOLD")
        label = T(lv.get("label", ""), 22, MUTED)
        count.move_to(box.get_left() + RIGHT * 1.35)
        label.move_to(box.get_right() + LEFT * 1.65)
        if count.width + label.width > box.width - 0.5:
            label.scale(0.85)
            count.scale(0.9)
        grp = VGroup(box, count, label)
        if i > 0:
            arrow = Arrow(
                CENTER + np.array([0.0, ys[i - 1] - heights / 2 - 0.03, 0.0]),
                CENTER + np.array([0.0, ys[i] + heights / 2 + 0.03, 0.0]),
                buff=0.02, color=MUTED, stroke_width=3, max_tip_length_to_length_ratio=0.35,
            )
            stages.append([arrow, grp])
            all_mobs.extend([arrow, grp])
        else:
            stages.append([grp])
            all_mobs.append(grp)
        key = count
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 21, MUTED), 10.6)
        note.move_to(CENTER + DOWN * 2.95)
        stages.append([note])
        all_mobs.append(note)
    return stages, key, all_mobs


def build_bars(s):
    pairs = s.get("pairs", [])
    n = len(pairs)
    stages = []
    all_mobs = []
    base_elems = []
    bars = []
    y_top = 1.15 if n > 2 else 0.85
    spacing = 1.75
    for i, p in enumerate(pairs):
        y = y_top - i * spacing
        label = fit(T(p.get("label", ""), 24, WHITE), 8.8)
        label.move_to(CENTER + np.array([0.0, y + 0.5, 0.0]))
        label.align_to(CENTER + np.array([5.2, 0, 0]), RIGHT)
        val = p.get("value", 0)
        mx = p.get("max", 100) or 100
        unit = p.get("unit", "")
        value_txt = T(f"{val}{(' ' + unit) if unit else ''}", 24, ACCENT, "BOLD")
        value_txt.move_to(CENTER + np.array([-4.6, y + 0.5, 0.0]))
        track = RoundedRectangle(
            width=10.4, height=0.5, corner_radius=0.12,
            fill_color=PANEL, fill_opacity=1, stroke_color=MUTED, stroke_width=1,
        )
        track.move_to(CENTER + np.array([0.0, y, 0.0]))
        width = max(0.15, 10.4 * min(1.0, float(val) / float(mx)))
        bar = RoundedRectangle(
            width=width, height=0.42, corner_radius=0.1,
            fill_color=ACCENT if i == 0 else CYAN, fill_opacity=0.95, stroke_width=0,
        )
        bar.move_to([track.get_center()[0] + 5.2 - width / 2, track.get_center()[1], 0])
        base_elems.extend([label, value_txt, track])
        bars.append(bar)
    base = VGroup(*base_elems)
    stages.append([base])
    all_mobs.append(base)
    for bar in bars:
        stages.append([bar])
        all_mobs.append(bar)
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 20, MUTED), 10.8)
        note.move_to(CENTER + np.array([0.0, y_top - (n - 1) * spacing - 1.35, 0.0]))
        stages.append([note])
        all_mobs.append(note)
    return stages, bars[0] if bars else base, all_mobs


def build_formula(s):
    expr = fit(T(s.get("expression", ""), 42, ACCENT, "BOLD"), 11.2)
    expr.move_to(CENTER + UP * 0.95)
    example = fit(T(s.get("example", ""), 34, WHITE), 11.0)
    example.move_to(CENTER + DOWN * 0.45)
    ex_box = panel(max(6.0, example.width + 0.9), 1.15, PANEL, CYAN, 1.6, 0.18)
    ex_box.move_to(example.get_center())
    ex_group = VGroup(ex_box, example)
    stages = [[expr], [ex_group]]
    all_mobs = [expr, ex_group]
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 22, MUTED), 10.5)
        note.move_to(CENTER + DOWN * 2.1)
        stages.append([note])
        all_mobs.append(note)
    return stages, expr, all_mobs


def build_loop(s):
    steps = s.get("steps", [])
    n = len(steps)
    xs = [4.55, 1.55, -1.45, -4.45]
    boxes = []
    for i, st in enumerate(steps[:4]):
        txt = fit(T(st, 25, WHITE, "BOLD"), 2.5)
        box = panel(2.65, 1.15, PANEL2, CYAN, 2, 0.2)
        txt.move_to(box.get_center())
        grp = VGroup(box, txt)
        grp.move_to(CENTER + np.array([xs[i % 4], 0.3, 0.0]))
        boxes.append(grp)
    stages = []
    all_mobs = []
    if len(boxes) >= 2:
        stages.append([boxes[0], boxes[1]])
        all_mobs.extend([boxes[0], boxes[1]])
    if len(boxes) >= 4:
        stages.append([boxes[2], boxes[3]])
        all_mobs.extend([boxes[2], boxes[3]])
    arrows = []
    for i in range(len(boxes) - 1):
        arr = Arrow(
            boxes[i].get_left() + DOWN * 0.0,
            boxes[i + 1].get_right() + DOWN * 0.0,
            buff=0.12, color=ACCENT, stroke_width=4, max_tip_length_to_length_ratio=0.22,
        )
        arrows.append(arr)
    if arrows:
        stages.append(arrows)
        all_mobs.extend(arrows)
    if len(boxes) >= 4:
        back = Arrow(
            boxes[3].get_bottom() + np.array([0.2, -0.75, 0.0]),
            boxes[0].get_bottom() + np.array([-0.2, -0.75, 0.0]),
            buff=0.1, color=MUTED, stroke_width=3, max_tip_length_to_length_ratio=0.15,
        )
        stages.append([back])
        all_mobs.append(back)
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 22, MUTED), 10.4)
        note.move_to(CENTER + DOWN * 2.65)
        stages.append([note])
        all_mobs.append(note)
    return stages, boxes[0] if boxes else None, all_mobs


def build_controls(s):
    title = fit(T(s.get("title", ""), 38, ACCENT, "BOLD"), 8.0)
    title.move_to(CENTER + UP * 2.35)
    phone = panel(6.4, 4.35, PANEL, MUTED, 2.2, 0.35)
    phone.move_to(CENTER + DOWN * 0.35)
    buttons = []
    labels = s.get("buttons", [])
    ys = [1.25, 0.35, -0.55, -1.45]
    for i, b in enumerate(labels[:4]):
        txt = fit(T(b, 22, WHITE), 4.9)
        btn = panel(5.1, 0.72, PANEL2, CYAN, 1.6, 0.16)
        txt.move_to(btn.get_center())
        grp = VGroup(btn, txt)
        grp.move_to(CENTER + np.array([0.0, ys[i] - 0.35, 0.0]))
        buttons.append(grp)
    stages = [[title, phone]]
    all_mobs = [title, phone]
    for i in range(0, len(buttons), 2):
        grp = buttons[i:i + 2]
        stages.append(grp)
        all_mobs.extend(grp)
    note_txt = s.get("note")
    if note_txt:
        note = fit(T(note_txt, 20, MUTED), 10.8)
        note.move_to(CENTER + DOWN * 3.05)
        stages.append([note])
        all_mobs.append(note)
    return stages, phone, all_mobs


BUILDERS = {
    "statement": build_statement,
    "bullets": build_bullets,
    "signals": build_signals,
    "compare": build_compare,
    "matrix": build_matrix,
    "vectors": build_vectors,
    "funnel": build_funnel,
    "bars": build_bars,
    "formula": build_formula,
    "loop": build_loop,
    "controls": build_controls,
}


def make_screen(screen):
    builder = BUILDERS.get(screen.get("layout", "statement"), build_statement)
    return builder(screen)


def make_header(section, idx):
    title = fit(T(section.get("title", ""), 28, MUTED, "BOLD"), 9.0)
    title.to_corner(UR, buff=0.45)
    badge = T(f"{idx} / {TOTAL_SECTIONS}", 20, MUTED)
    badge.to_corner(UL, buff=0.5)
    line = Line(
        title.get_left() + LEFT * 0.1 + DOWN * 0.28,
        title.get_right() + DOWN * 0.28,
        color=ACCENT,
        stroke_width=2,
    )
    return VGroup(title, badge, line)


class BaseArabicScene(Scene):
    sid = None

    def wait_until(self, t):
        d = t - self.elapsed
        if d > 0:
            self.wait(d)
            self.elapsed += d

    def construct(self):
        self.camera.background_color = BG
        self.elapsed = 0.0
        sec = next(s for s in CONTENT["sections"] if s["id"] == self.sid)
        idx = CONTENT["sections"].index(sec) + 1
        timing = TIMING["sections"][self.sid]["beats"]
        target = float(TIMING["sections"][self.sid]["target"])

        header = make_header(sec, idx)
        self.play(FadeIn(header, shift=DOWN * 0.15), run_time=0.55)
        self.elapsed += 0.55

        for beat, bt in zip(sec["beats"], timing):
            start = float(bt["start"])
            end = float(bt["end"])
            self.wait_until(start)
            stages, key, all_mobs = make_screen(beat["screen"])
            n = len(stages)
            for si, stage_mobs in enumerate(stages):
                if n <= 1:
                    frac = 0.0
                else:
                    frac = (si / (n - 1)) * 0.78
                stage_t = start + frac * max(0.0, end - start - 0.55)
                self.wait_until(stage_t)
                anims = [FadeIn(m, shift=UP * 0.16) for m in stage_mobs]
                rt = 0.65
                self.play(*anims, run_time=rt)
                self.elapsed += rt
            pulse_t = start + 0.86 * max(0.0, end - start - 0.55)
            if key is not None and pulse_t + 0.55 <= end - 0.42:
                self.wait_until(pulse_t)
                self.play(Indicate(key, color=ACCENT, scale_factor=1.045), run_time=0.55)
                self.elapsed += 0.55
            self.wait_until(max(self.elapsed, end - 0.38))
            self.play(*[FadeOut(m) for m in all_mobs], run_time=0.38)
            self.elapsed += 0.38
            self.wait_until(end)

        self.wait_until(target)


class S0(BaseArabicScene):
    sid = "s0"


class S1(BaseArabicScene):
    sid = "s1"


class S2(BaseArabicScene):
    sid = "s2"


class S3(BaseArabicScene):
    sid = "s3"


class S4(BaseArabicScene):
    sid = "s4"


class S5(BaseArabicScene):
    sid = "s5"


class S6(BaseArabicScene):
    sid = "s6"


class S7(BaseArabicScene):
    sid = "s7"


class S8(BaseArabicScene):
    sid = "s8"
