"""Assemble cal/p*.json into calendrier.md and calendrier.ics at the repo root."""
import json, datetime as dt, pathlib, sys, uuid

SCR = pathlib.Path(__file__).parent
REPO = pathlib.Path(sys.argv[1])
GH = "https://github.com/zakaria-lahyani/certification/blob/main/"

CERTS = {
    "01": ("DE Associate", "01-databricks-de-associate"),
    "03": ("FOCP", "03-finops-practitioner"),
    "04": ("AZ-104", "04-az-104"),
    "02": ("DE Pro", "02-databricks-de-professional"),
    "07": ("DP-750", "07-dp-750"),
    "05": ("AZ-305", "05-az-305"),
    "06": ("FCE", "06-finops-engineer"),
    "tampon": ("Tampon", None),
}
TYPES = {"admin": "Logistique", "diagnostic": "Diagnostic", "lecture": "Lecture", "lab": "Lab",
         "exercices": "Exercices", "revision": "Révision", "examen-blanc": "Examen blanc",
         "examen": "EXAMEN", "repos": "Repos", "ferie": "Férié"}
JOURS = ["Lun.", "Mar.", "Mer.", "Jeu.", "Ven.", "Sam.", "Dim."]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
MOIS_LONG = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]

days, weeks = {}, {}
errors = []
for f in sorted((SCR / "cal").glob("p*.json")):
    data = json.loads(f.read_text(encoding="utf-8"))
    for w in data["semaines"]:
        weeks[w["lundi"]] = w
    for d in data["jours"]:
        if d["date"] in days:
            errors.append(f"doublon {d['date']} ({f.name})")
        days[d["date"]] = d

start, end = dt.date(2027, 1, 4), dt.date(2027, 12, 31)
cur = start
while cur <= end:
    k = cur.isoformat()
    if k not in days:
        errors.append(f"jour manquant {k}")
    else:
        d = days[k]
        if d["type"] not in TYPES:
            errors.append(f"type inconnu {k}: {d['type']}")
        if d["cert"] not in CERTS:
            errors.append(f"cert inconnue {k}: {d['cert']}")
        for l in d.get("liens", []):
            if not (REPO / l).exists():
                errors.append(f"lien cassé {k}: {l}")
    cur += dt.timedelta(1)
if errors:
    print("\n".join(errors)); print(f"{len(errors)} erreurs"); sys.exit(1)

def fdate(d):
    return f"{JOURS[d.weekday()]} {d.day}{'er' if d.day == 1 else ''} {MOIS[d.month-1]}"

def fdur(m):
    if not m: return "—"
    h, mm = divmod(m, 60)
    return f"{h} h {mm:02d}" if h and mm else (f"{h} h" if h else f"{mm} min")

def link(l):
    name = pathlib.Path(l).stem
    folder = l.split("/")[0]
    lab = name if name not in ("README", "todo", "suivi", "checklist-examen", "examen-blanc", "fiche-synthese", "glossaire", "revision-express", "stickers") else f"{name} {CERTS.get(folder[:2], ('',))[0]}".strip()
    return f"[{lab}]({l})"

# ---------- Markdown ----------
md = []
md.append("# Calendrier 2027 — jour par jour\n")
md.append("> Le plan des 7 certifications, jour par jour : quoi faire, combien de temps, avec le lien vers la fiche. "
          "Généré à partir des `todo.md` de chaque dossier (ils font foi en cas d'écart). "
          "Version agenda : importe [calendrier.ics](calendrier.ics) dans Outlook ou Google Agenda (créneaux 19 h en semaine, 9 h le samedi, à déplacer librement).\n")
md.append("## Comment l'utiliser\n")
md.append("- **Rythme** : 45 à 75 min du lundi au vendredi, un bloc de 2 h 30 à 3 h 30 le samedi, dimanche libre (ou 15–20 min de questions flash).")
md.append("- **Un jour raté** : ne décale pas tout. Rattrape la tâche le samedi suivant ; si la semaine entière saute, supprime d'abord les sections « (approfondissement) » et garde labs, questions et examens blancs.")
md.append("- **Chaque jour** : coche la ligne dans le `todo.md` de la certification, note les erreurs dans `suivi.md`.")
md.append("- **Répétition espacée** : les questions flash d'une fiche se refont à J+1, J+3 et J+7 de sa première lecture (indiqué dans les tâches).\n")
md.append("## Vue d'ensemble\n")
md.append("| # | Certification | Du | Au | Examen |")
md.append("|---|---|---|---|---|")
order = []
for k in sorted(days):
    c = days[k]["cert"]
    if not order or order[-1][0] != c:
        order.append([c, k, k])
    else:
        order[-1][2] = k
n = 0
for c, a, b in order:
    exam = None if c == "tampon" else next((x for x in sorted(days) if a <= x <= b and days[x]["type"] == "examen"), None)
    name, folder = CERTS[c]
    label = f"[{name}]({folder}/README.md)" if folder else name
    n_txt = "—" if c == "tampon" else str(n := n + 1)
    md.append(f"| {n_txt} | {label} | {fdate(dt.date.fromisoformat(a))} | {fdate(dt.date.fromisoformat(b))} | "
              f"{'**' + fdate(dt.date.fromisoformat(exam)) + '**' if exam else '—'} |")
md.append("")
md.append("Le tampon contient le renouvellement gratuit de l'AZ-104 (sam. 27 nov.), un repassage éventuel (créneaux marqués « conditionnel »), la mise à jour du profil et le bilan de l'année.\n")
tot_h = sum(x["minutes"] for x in days.values()) / 60
md.append(f"**Volume total planifié : {tot_h:.0f} h.** Heures par certification : " + " · ".join(
    f"{CERTS[c][0]} {sum(x['minutes'] for x in days.values() if x['cert']==c)/60:.0f} h" for c in CERTS) + "\n")
md.append("Mois : " + " · ".join(f"[{MOIS_LONG[m-1]}](#{MOIS_LONG[m-1].lower()}-2027)" for m in range(1, 13)) + "\n")

month = None
cur = start
while cur <= end:
    if cur.month != month:
        month = cur.month
        md.append(f"## {MOIS_LONG[month-1]} 2027\n")
    monday = cur - dt.timedelta(cur.weekday())
    w = weeks.get(monday.isoformat())
    wdays = [monday + dt.timedelta(i) for i in range(7)]
    wdays = [d for d in wdays if start <= d <= end and (d >= cur)]
    # split a week across months only at the header level: keep whole week under the month of its Monday
    tot = sum(days[d.isoformat()]["minutes"] for d in wdays)
    certs = []
    for d in wdays:
        c = CERTS[days[d.isoformat()]["cert"]][0]
        if c not in certs: certs.append(c)
    title = f"### Semaine du {fdate(wdays[0])} — {' → '.join(certs)}"
    if w and w.get("semaine"): title += f" {w['semaine']}"
    title += f" · {fdur(tot)}"
    md.append(title)
    if w and w.get("objectif"):
        md.append(f"> Objectif : {w['objectif']}")
    md.append("")
    md.append("| Jour | Durée | Type | À faire |")
    md.append("|---|---|---|---|")
    for d in wdays:
        x = days[d.isoformat()]
        t = TYPES[x["type"]]
        t = f"**{t}**" if x["type"] in ("examen", "examen-blanc") else t
        parts = [f"**{x['titre']}**"] + [s.replace("|", "\\|") for s in x.get("taches", [])]
        if x.get("liens"):
            parts.append("→ " + ", ".join(link(l) for l in x["liens"]))
        md.append(f"| {fdate(d)} | {fdur(x['minutes'])} | {t} | {'<br>'.join(parts)} |")
    md.append("")
    cur = wdays[-1] + dt.timedelta(1)

(REPO / "calendrier.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")

# ---------- ICS ----------
def esc(s):
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

def fold(line):
    b = line.encode("utf-8")
    out = []
    while len(b) > 75:
        cut = 75
        while (b[cut] & 0xC0) == 0x80:
            cut -= 1
        out.append(b[:cut].decode("utf-8"))
        b = b" " + b[cut:]
    out.append(b.decode("utf-8"))
    return "\r\n".join(out)

L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//certification-2027//calendrier//FR", "CALSCALE:GREGORIAN",
     "X-WR-CALNAME:Certifications 2027", "X-WR-TIMEZONE:Europe/Paris",
     "BEGIN:VTIMEZONE", "TZID:Europe/Paris",
     "BEGIN:DAYLIGHT", "TZOFFSETFROM:+0100", "TZOFFSETTO:+0200", "TZNAME:CEST", "DTSTART:19700329T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU", "END:DAYLIGHT",
     "BEGIN:STANDARD", "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "TZNAME:CET", "DTSTART:19701025T030000", "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU", "END:STANDARD",
     "END:VTIMEZONE"]
stamp = "20261222T000000Z"
nev = 0
for k in sorted(days):
    x = days[k]
    if not x["minutes"]:
        continue
    d = dt.date.fromisoformat(k)
    if x["type"] == "examen":
        h = 9
    elif d.weekday() == 5 or x["type"] == "ferie":
        h = 9
    elif d.weekday() == 6:
        h = 18
    else:
        h = 19
    s = dt.datetime(d.year, d.month, d.day, h, 0)
    e = s + dt.timedelta(minutes=x["minutes"])
    name = CERTS[x["cert"]][0]
    desc = "\n".join(["- " + t for t in x.get("taches", [])] + [GH + l for l in x.get("liens", [])])
    if x["type"] == "examen":
        desc = "Heure réelle : celle de ta réservation.\n" + desc
    L += ["BEGIN:VEVENT", f"UID:{k}-{x['cert']}@certification-2027", f"DTSTAMP:{stamp}",
          f"DTSTART;TZID=Europe/Paris:{s:%Y%m%dT%H%M%S}", f"DTEND;TZID=Europe/Paris:{e:%Y%m%dT%H%M%S}",
          fold(f"SUMMARY:{esc(f'[{name}] {TYPES[x['type']]} — {x['titre']}')}"),
          fold(f"DESCRIPTION:{esc(desc)}"),
          f"CATEGORIES:{esc(name)}", "TRANSP:OPAQUE"]
    if x["type"] in ("examen", "examen-blanc"):
        L += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{esc(x['titre'])}", "TRIGGER:-P1D", "END:VALARM"]
    L.append("END:VEVENT")
    nev += 1
L.append("END:VCALENDAR")
(REPO / "calendrier.ics").write_bytes(("\r\n".join(L) + "\r\n").encode("utf-8"))
print(f"OK: {len(days)} jours, {nev} événements, calendrier.md {len(md)} lignes")
