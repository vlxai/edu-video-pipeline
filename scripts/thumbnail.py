from manim import *

FONT = "Noto Sans Arabic"
BG = "#0B1020"
ACCENT = "#FFC857"
CYAN = "#4CC9F0"
MUTED = "#9FB3C8"
WHITE = "#F5F7FA"
PANEL = "#121C33"
PANEL2 = "#182642"


def T(txt, size, color, weight="NORMAL"):
    return Text(txt, font=FONT, font_size=size, color=color, weight=weight, line_spacing=1.12)


class Thumbnail(Scene):
    def construct(self):
        self.camera.background_color = BG

        c1 = Circle(radius=4.8, fill_color="#16233F", fill_opacity=0.55, stroke_width=0).move_to([5.8, 3.2, 0])
        c2 = Circle(radius=3.4, fill_color="#101B33", fill_opacity=0.7, stroke_width=0).move_to([-6.0, -3.2, 0])
        c1.set_z_index(-3)
        c2.set_z_index(-3)
        self.add(c1, c2)

        # phone
        phone = RoundedRectangle(
            width=3.9, height=6.1, corner_radius=0.45,
            fill_color=PANEL, fill_opacity=1, stroke_color=MUTED, stroke_width=4,
        ).move_to([-4.35, -0.15, 0])
        notch = RoundedRectangle(width=1.25, height=0.16, corner_radius=0.08, fill_color=MUTED, fill_opacity=0.75, stroke_width=0)
        notch.move_to([-4.35, 2.62, 0])

        cards = []
        ys = [1.45, 0.0, -1.45]
        for i, y in enumerate(ys):
            active = (i == 1)
            card = RoundedRectangle(
                width=3.15, height=1.08, corner_radius=0.16,
                fill_color=ACCENT if active else PANEL2, fill_opacity=0.28 if active else 1,
                stroke_color=ACCENT if active else CYAN, stroke_width=5 if active else 3,
            ).move_to([-4.35, y, 0])
            cards.append(card)
            bar1 = RoundedRectangle(width=1.6, height=0.12, corner_radius=0.06, fill_color=WHITE if active else MUTED,
                                    fill_opacity=0.9 if active else 0.6, stroke_width=0).move_to([-4.75, y + 0.18, 0])
            bar2 = RoundedRectangle(width=1.05, height=0.1, corner_radius=0.05, fill_color=WHITE if active else MUTED,
                                    fill_opacity=0.75 if active else 0.45, stroke_width=0).move_to([-5.02, y - 0.14, 0])
            self.add(card, bar1, bar2)
        self.add(phone, notch)
        # redraw cards above phone body
        self.bring_to_front(*cards)

        # left/right accent dots around phone
        for pos, col in [([-2.0, 2.45, 0], CYAN), ([-2.15, -2.35, 0], ACCENT), ([-6.45, 2.05, 0], ACCENT)]:
            self.add(Dot(point=pos, radius=0.09, color=col))

        t1 = T("تقرر", 118, WHITE, "BOLD")
        t2 = T("ما تشاهد", 108, ACCENT, "BOLD")
        t1.move_to([2.85, 1.55, 0])
        t2.move_to([2.25, -0.05, 0])
        if t2.width > 7.0:
            t2.scale(7.0 / t2.width)
        if t1.width > 5.0:
            t1.scale(5.0 / t1.width)
        sub = T("خوارزميات التوصية", 38, CYAN, "BOLD")
        sub.move_to([2.85, -2.0, 0])
        line = Line([0.15, -1.45, 0], [6.0, -1.45, 0], color=ACCENT, stroke_width=6)
        line.set_z_index(2)

        self.add(t1, t2, line, sub)
