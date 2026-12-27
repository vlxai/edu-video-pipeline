p = "scripts/scene.py"
s = open(p, encoding="utf-8").read()
s = s.replace("m.set_width(w, stretch=True)", "m.stretch_to_fit_width(w)")
open(p, "w", encoding="utf-8").write(s)
