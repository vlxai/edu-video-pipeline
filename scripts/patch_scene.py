p = "scripts/scene.py"
s = open(p, encoding="utf-8").read()
s = s.replace("m.set_width(w, stretch=True)", "m.stretch_to_fit_width(w)")
s = s.replace("    mob.set_z_index(10)\n", "")
s = s.replace("        line.set_z_index(-2)\n", "")
s = s.replace(
    'mob = Text(txt, font=FONT, font_size=size, color=color, weight=weight, line_spacing=1.22)',
    'mob = MarkupText(str(txt).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), font=FONT, font_size=size, color=color, weight=weight, line_spacing=1.22)')
s = s.replace(
    'mob = Text(str(txt), font=FONT, font_size=size, color=color, weight=weight, line_spacing=1.22)',
    'mob = MarkupText(str(txt).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), font=FONT, font_size=size, color=color, weight=weight, line_spacing=1.22)')
open(p, "w", encoding="utf-8").write(s)
