p = "scripts/scene.py"
s = open(p, encoding="utf-8").read()
s = s.replace("m.set_width(w, stretch=True)", "m.stretch_to_fit_width(w)")
s = s.replace("    mob.set_z_index(10)\n", "")
s = s.replace("        line.set_z_index(-2)\n", "")
open(p, "w", encoding="utf-8").write(s)
