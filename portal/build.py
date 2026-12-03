"""Builds portal/data.json from the official 2027 schedule and per-subject research files.

Usage: python3 portal/build.py <research_dir>
Each research file is <id>.json (see SUBJECTS below for ids).
"""
import json, sys, pathlib, datetime, re

HERE = pathlib.Path(__file__).parent
RES = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "subjects"

SUBJECTS = [  # id, short label, colour
    ("math3", "מתמטיקה", "#2457c5"),
    ("english4", "אנגלית", "#0b7f70"),
    ("tanach", "תנ\"ך", "#6d3fc6"),
    ("talmud", "תלמוד / תושבע\"פ", "#a14a07"),
    ("lashon", "לשון", "#0c6a82"),
    ("history", "היסטוריה", "#4b6f12"),
    ("sifrut", "ספרות", "#b8360f"),
    ("ezrachut", "אזרחות", "#4a5568"),
    ("machshevet", "מחשבת ישראל", "#a8185a"),
]

# Regular track (מתווה רגיל) — the grade-11 external questionnaire per subject.
MY_CODE = dict(math3="35371", english4="16382", tanach="2381", talmud="6381", lashon="11281",
               history="29281", sifrut="9181", ezrachut="34271", machshevet="38181")

# Official Ministry schedule: winter final (21.10.2026), summer draft (29.11.2026).
# (date, time, subject, session, label, note)
SCHEDULE = [
    ("2026-12-28", "13:00", "machshevet", "winter", "מחשבת ישראל דתי", ""),
    ("2027-01-04", "", "lashon", "winter", "לשון (עברית ליהודים)", ""),
    ("2027-01-11", "", "math3", "winter", "מתמטיקה", ""),
    ("2027-01-14", "13:00", "talmud", "winter", "תושבע\"פ (משנה/גמרא)", "רק למסלול תושבע\"פ. במסלול תלמוד (6381) הבחינה בקיץ"),
    ("2027-01-18", "", "ezrachut", "winter", "אזרחות", ""),
    ("2027-01-21", "", "english4", "winter", "אנגלית — Module C", ""),
    ("2027-01-25", "", "tanach", "winter", "תנ\"ך דתי", ""),
    ("2027-02-01", "", "history", "winter", "היסטוריה דתי", ""),
    ("2027-02-04", "13:00", "sifrut", "winter", "ספרות דתי", ""),
    ("2027-05-09", "", "talmud", "summer", "תלמוד ותושבע\"פ", "בדף המקצוע באתר המשרד מופיע 14.6 — לפי הלוח הרשמי העדכני (29.11.2026) 9.5. לוודא מול הישיבה"),
    ("2027-05-17", "", "lashon", "summer", "לשון (עברית ליהודים)", ""),
    ("2027-05-20", "", "tanach", "summer", "תנ\"ך", ""),
    ("2027-05-26", "", "math3", "summer", "מתמטיקה", ""),
    ("2027-05-31", "", "english4", "summer", "אנגלית — Module C", "שאלוני אנגלית מתחלקים בין 31.5 ל־1.6 — לוודא את היום של שאלון 16382 בלוח הסופי"),
    ("2027-06-06", "", "history", "summer", "היסטוריה", ""),
    ("2027-06-09", "", "machshevet", "summer", "מחשבת ישראל דתי", ""),
    ("2027-06-17", "", "sifrut", "summer", "ספרות", ""),
    ("2027-06-24", "", "ezrachut", "summer", "אזרחות", ""),
    ("2027-07-05", "", "lashon", "moedB", "מועד ב׳ — שפת אם (עברית)", ""),
    ("2027-07-07", "", "english4", "moedB", "מועד ב׳ — אנגלית", ""),
    ("2027-07-08", "", "math3", "moedB", "מועד ב׳ — מתמטיקה", ""),
]


def main():
    subjects = []
    for sid, short, color in SUBJECTS:
        f = RES / f"{sid}.json"
        if f.exists():
            s = json.loads(f.read_text())
        else:
            print("missing", f)
            s = dict(name=short, overview="התוכן למקצוע הזה עדיין בהכנה ויתווסף בקרוב.",
                     questionnaires=[], mikud={}, past_exams=[], study=[], practice=[])
        s.update(id=sid, short=short, color=color, my_code=MY_CODE[sid])
        ex = RES / f"extra_{sid}.json"
        if ex.exists():
            x = json.loads(ex.read_text())
            s["practice"] = s.get("practice", []) + x.get("practice_more", [])
            s["hot_topics"] = x.get("hot_topics", [])
            s["glossary"] = sorted(x.get("glossary", []), key=lambda g: g["term"].lower())
        subjects.append(s)
    keys = {}
    for f in sorted(RES.glob("keys_*.json")):
        keys.update(json.loads(f.read_text()))
    for s in subjects:
        for e in s.get("past_exams", []):
            if not e.get("answers_url") and keys.get(e.get("url")):
                e["answers_url"] = keys[e["url"]]
    sols = {}
    for f in sorted(RES.glob("sol_*.json")):
        sols.update(json.loads(f.read_text()))
    for s in subjects:
        for e in s.get("past_exams", []):
            if e.get("url") in sols:
                e["solution"] = sols[e["url"]]
    for s in subjects:
        if s["id"] == "machshevet":
            s["solution_note"] = ("בחינות חורף תשפ\"ו (38181) וקיץ תשפ\"ה (38115) נבדקו מול התשובונים הרשמיים של הפיקוח ומסומנות ✓. "
                                  "בשאר הבחינות אין עדיין תשובון רשמי — התשובות לדוגמה, ובכל מקום שמסומן 'הערה לתלמיד' יש לבדוק מול החוברת או המורה.")
    have = {s["id"] for s in subjects}
    sched = []
    for date, time, sid, session, label, note in SCHEDULE:
        if sid not in have:
            continue
        s = next(x for x in subjects if x["id"] == sid)
        key = {"winter": "winter", "summer": "summer", "moedB": "moedB"}[session]
        codes, times = [], []
        for q in s.get("questionnaires", []):
            v = q.get(key) or ""
            if str(q.get("code")) == MY_CODE[sid] and v.startswith(date):
                codes.append(str(q["code"]))
                if re.fullmatch(r"\d\d:\d\d", v[11:16]):
                    times.append(v[11:16])
        sched.append(dict(date=date, time=time or (min(times) if times else ""), subject=sid,
                          session=session, label=label, note=note,
                          codes=", ".join(codes)))
    data = dict(
        updated=datetime.date.today().strftime("%d.%m.%Y"),
        range=["2026-12-01", "2027-07-15"],
        summerStart="2027-05-01", winterEnd="2027-02-10",
        labels=dict(winter="2027-01-18", summer="2027-05-28", moedB="2027-07-06"),
        track="מסלול רגיל",
        pdf=(HERE / "dist" / "pdf").is_dir(),
        disclaimer="לוח החורף סופי (21.10.2026); לוח הקיץ טיוטה (29.11.2026).",
        sources=[
            dict(t="לוח חורף תשפ\"ז", url="https://meyda.education.gov.il/files/Exams/LuachWinExams2027HOURS.xlsx"),
            dict(t="לוח קיץ תשפ\"ז (טיוטה)", url="https://meyda.education.gov.il/files/Exams/LuachSumExams2027Tyota.pdf"),
            dict(t="פורטל הורים", url="https://parents.education.gov.il/gov-education/school/matriculation/dates"),
        ],
        schedule=sched,
        subjects=subjects,
    )
    out = HERE / "data.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    page = (HERE / "index.html").read_text()
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    marker = '<script type="application/json" id="data">{}</script>'
    assert marker in page
    dist = HERE / "dist"; dist.mkdir(exist_ok=True)
    (dist / "index.html").write_text(page.replace(marker, marker.replace("{}", blob)))
    print("wrote", out, len(subjects), "subjects", len(sched), "events", out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
