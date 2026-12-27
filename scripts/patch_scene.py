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
s = s.replace(
    "        count.move_to(box.get_left() + RIGHT * 1.35)\n        label.move_to(box.get_right() + LEFT * 1.65)\n        if count.width + label.width > box.width - 0.5:\n            label.scale(0.85)\n            count.scale(0.9)",
    "        count.move_to(box.get_left() + RIGHT * 1.35)\n        if label.width > box.width * 0.48:\n            label.scale(box.width * 0.48 / label.width)\n        label.move_to(box.get_center() + RIGHT * (box.width / 2 - label.width / 2 - 0.35))\n        if count.width + label.width > box.width - 0.5:\n            label.scale(0.85)\n            count.scale(0.9)\n            label.move_to(box.get_center() + RIGHT * (box.width / 2 - label.width / 2 - 0.35))")
old_rank = """            txt = T(item, 30, WHITE if i < 2 else MUTED, "BOLD")
            txt.move_to(box.get_center())
            grp = VGroup(box, txt)"""
new_rank = """            parts = item.split(" — ")
            rank, _, rest = parts[0].partition(". ")
            if not rest:
                rank, _, rest = parts[0].partition(") ")
            col = WHITE if i < 2 else MUTED
            rank_m = T(rank + ".", 30, ACCENT if i == 0 else CYAN, "BOLD")
            rest_m = T(rest or parts[0], 30, col, "BOLD")
            dash_m = T("—", 30, MUTED)
            score_m = T(parts[1], 30, col, "BOLD") if len(parts) > 1 else T("", 20, MUTED)
            txt = VGroup(rank_m, rest_m, dash_m, score_m).arrange(LEFT, buff=0.32)
            txt.move_to(box.get_center())
            grp = VGroup(box, txt)"""
assert old_rank in s
s = s.replace(old_rank, new_rank)
open(p, "w", encoding="utf-8").write(s)
