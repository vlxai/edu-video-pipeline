import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_content():
    path = os.path.join(ROOT, "content", "recommendation-algorithms.json")
    with open(path, encoding="utf-8") as f:
        C = json.load(f)
    pp = os.path.join(ROOT, "scripts", "content_patch.json")
    P = {}
    if os.path.exists(pp):
        with open(pp, encoding="utf-8") as f:
            P = json.load(f)
    for sec in C["sections"]:
        if sec["id"] == "s1":
            for b in sec["beats"]:
                b["narration"] = b["narration"].replace(
                    "الجهاز، واللغة، والموقع، والوقت من اليوم، ونوع الجهاز.",
                    "الجهاز، واللغة، والموقع، والوقت من اليوم.")
        if sec["id"] == "s7":
            for b in sec["beats"]:
                b["narration"] = b["narration"].replace("وإعادة ضبط تغذية «لك»", "وتحديث خلاصة «لك»")
                b["narration"] = b["narration"].replace("إعادة ضبط تغذية «لك»", "تحديث خلاصة «لك»")
                sc = b.get("screen", {})
                if sc.get("layout") == "controls":
                    sc["buttons"] = ["«لا تهتم»", "«لا توصِ بهذه القناة»", "مسح أو إيقاف سجل المشاهدة"]
                if sc.get("layout") == "bullets" and sc.get("heading") == "تيك توك أيضاً":
                    sc["bullets"] = ["«غير مهتم»", "تحديث خلاصة «لك»", "إدارة المواضيع", "فلترة كلمات معينة"]
        if sec["id"] == "s8":
            for b in sec["beats"]:
                sc = b.get("screen", {})
                if sc.get("layout") == "bullets":
                    sc["bullets"] = ["إشارات كثيرة عنك", "ملايين ← مئات ← عشرات", "ترتيب: جذب، تفاعل، رضا", "حلقة تتغذى من سلوكك"]
    newsec = P.get("new_section")
    if newsec and not any(s["id"] == newsec["id"] for s in C["sections"]):
        idx = next(i for i, s in enumerate(C["sections"]) if s["id"] == P.get("insert_before", "s8"))
        C["sections"].insert(idx, newsec)
    return C
