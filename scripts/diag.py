from manim import *

FONT = "Noto Sans Arabic"
WHITE = "#F5F7FA"

STRINGS = [
    "أنت",
    "الاشتراكات",
    "الإعجاب",
    "عدم الإعجاب",
    "«غير مهتم»",
    "«لا تهتم»",
    "«لا توصِ بهذه القناة»",
    "سجل البحث",
    "تشاهد",
    "إشارة",
    "تحديث النموذج",
    "توصية الغد",
    "أ",
    "ب",
]

for s in STRINGS:
    t = Text(s, font=FONT, font_size=24, color=WHITE)
    print("DIAG", repr(s), "w=%.4f" % t.width, "h=%.4f" % t.height,
          "points=", len(t.family_members_with_points()))
