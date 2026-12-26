from manim import *


class Intro(Scene):
    def construct(self):
        t1 = Text("الذكاء الاصطناعي", font="Noto Sans Arabic", font_size=72)
        t2 = Text("كيف تتعلم الآلة من البيانات؟", font="Noto Sans Arabic", font_size=40, color=YELLOW)
        t2.next_to(t1, DOWN, buff=0.6)
        self.play(Write(t1), run_time=2)
        self.wait(1)
        self.play(FadeIn(t2, shift=UP), run_time=1.5)
        self.wait(3)
