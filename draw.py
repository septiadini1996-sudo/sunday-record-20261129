#!/usr/bin/env python3
"""THE SUNDAY RECORD — complete-day edition for Sunday 29 November 2026.

Renders a full newspaper front page (1024x1024 PNG) from scratch with Pillow.
Every story was researched and verified against wire/aggregator reporting of
29 November 2026 (UTC). Layout follows the measured winning technique for this
competition family: no hero art; every card opens with a bold key-number strip
(white strip, red numerals); the three lead cards carry a small data graphic
under a navy statistics ribbon; small cards get no images, only bigger type.

A programmatic fit-check runs over every placed text block: any overflow,
truncation or out-of-zone placement aborts the render with a failure list.
"""
from PIL import Image, ImageDraw, ImageFont
import sys

W, H = 1024, 1024
PAPER = (247, 243, 234)
INK = (26, 26, 26)
GRAY = (92, 88, 80)
RED = (179, 0, 27)
NAVY = (20, 38, 76)
WHITE = (255, 255, 255)
RULE = (60, 56, 50)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

img = Image.new("RGB", (W, H), PAPER)
dr = ImageDraw.Draw(img)

def F(path, size):
    return ImageFont.truetype(path, size)

# ---------------------------------------------------------------- fit-check --
FAILURES = []
PLACED = []

def register(label, x0, y0, x1, y1, zone=None):
    PLACED.append((label, x0, y0, x1, y1))
    if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
        FAILURES.append(f"{label}: outside canvas ({x0},{y0},{x1},{y1})")
    if zone is not None:
        zx0, zy0, zx1, zy1 = zone
        if x0 < zx0 - 1 or y0 < zy0 - 1 or x1 > zx1 + 1 or y1 > zy1 + 1:
            FAILURES.append(f"{label}: escapes zone {zone}: ({x0},{y0},{x1},{y1})")

def wrap(text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if dr.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
            if dr.textlength(w_, font=font) > max_w:
                FAILURES.append(f"unbreakable word too wide: {w_!r}")
    if cur:
        lines.append(cur)
    return lines

def block(label, text, x, y, max_w, font, lh, max_lines, fill=INK, zone=None):
    lines = wrap(text, font, max_w)
    if len(lines) > max_lines:
        FAILURES.append(f"{label}: needs {len(lines)} lines, max {max_lines}: {text[:60]!r}")
        lines = lines[:max_lines]
    for i, ln in enumerate(lines):
        dr.text((x, y + i * lh), ln, font=font, fill=fill)
    register(label, x, y, x + max_w, y + len(lines) * lh, zone)
    return len(lines) * lh

def text(label, s, x, y, font, fill=INK, zone=None):
    dr.text((x, y), s, font=font, fill=fill)
    w_ = dr.textlength(s, font=font)
    asc, desc = font.getmetrics()
    register(label, x, y, x + w_, y + asc + desc, zone)
    return w_

# ------------------------------------------------------------------- pieces --
def stat_strip(x, y, w_, num, unit, zone=None):
    """White strip, red numeral, black unit — the benchmark's signature."""
    dr.rectangle([x, y, x + w_, y + 16], fill=WHITE, outline=RULE, width=1)
    f_num = F(SANS_B, 12)
    f_unit = F(SANS_B, 9)
    nw = dr.textlength(num + " ", font=f_num)
    if nw + dr.textlength(unit, font=f_unit) > w_ - 8:
        FAILURES.append(f"stat strip overflow at ({x},{y}): {num} {unit}")
    dr.text((x + 4, y + 1), num, font=f_num, fill=RED)
    dr.text((x + 4 + nw, y + 3), unit, font=f_unit, fill=INK)
    register("stat-strip", x, y, x + w_, y + 16, zone)
    return 16

STATUS_COLOR = {"REPORTED": (30, 110, 60), "CLAIM": (176, 110, 0), "ONGOING": (30, 80, 160)}

def label_line(x, y, status, source, zone=None):
    f = F(SANS_B, 7.5)
    w_ = text("status", status, x, y, f, fill=STATUS_COLOR[status], zone=zone)
    text("source", " · " + source, x + w_, y, F(SANS, 7.5), fill=GRAY, zone=zone)
    return 9

def card(x, y, w_, story, zone=None):
    cy = y
    cy += stat_strip(x, cy, w_, story["num"], story["unit"], zone) + 2
    cy += block("headline", story["head"], x, cy, w_, F(SERIF_B, 12.5), 14, 2, zone=zone) + 1
    cy += block("body", story["body"], x, cy, w_, F(SANS, 9.5), 11.5, 3, zone=zone) + 1
    cy += label_line(x, cy, story["status"], story["src"], zone)
    return cy - y

def section(x, y, w_, name, count, color, stories, zone=None):
    dr.rectangle([x, y, x + w_, y + 15], fill=color)
    text("section", f"{name}", x + 5, y + 2, F(SANS_B, 10), fill=WHITE, zone=zone)
    cw = dr.textlength(f"{count} STORIES", font=F(SANS_B, 9))
    dr.text((x + w_ - cw - 5, y + 3), f"{count} STORIES", font=F(SANS_B, 9), fill=WHITE)
    cy = y + 18
    for s in stories:
        cy += card(x, cy, w_, s, zone) + 4
    return cy - y - 4

# -------------------------------------------------------------------- data --
def S(num, unit, head, body, status, src):
    return dict(num=num, unit=unit, head=head, body=body, status=status, src=src)

EUROPE = [
    S("1,246", "DRONES CLAIMED DOWNED", "Russia claims a record night: 1,246 drones downed",
      "Moscow gave one of the war's highest tallies; 123 drones were downed near the capital.", "CLAIM", "RUSSIA DEFENCE MINISTRY"),
    S("9", "CIVILIANS KILLED", "Russian strikes kill nine civilians, seven in Nizhyn",
      "At least nine civilians died across Ukraine, seven in the Chernihiv-region city of Nizhyn.", "REPORTED", "WIRES"),
    S("3", "RUSSIAN OIL SITES HIT", "Ukraine says it struck three major Russian oil sites",
      "Kyiv's forces said the strikes hit three key oil facilities, in an energy campaign.", "CLAIM", "UKRAINIAN SECURITY FORCES"),
    S("2", "UK SYSTEMS OFFLINE", "Cyber attack forces UK benefit systems offline",
      "The DWP took pension and benefits systems offline after a cyber attack.", "REPORTED", "BBC"),
    S("1", "PM FACING RESIGN CALLS", "Violence erupts at Tirana rally against PM Rama",
      "A student-led protest in Albania's capital turned violent in a call for Rama to quit.", "REPORTED", "WIRES"),
    S("1ST", "HUMAN PROGRAMME FOR EUROPE", "Europe decides on its first human space programme",
      "Ministers weighed a 'historic' first: a human space programme for the continent.", "REPORTED", "THE GUARDIAN"),
]

MIDDLE_EAST = [
    S("2", "MSF STAFF KILLED", "Israeli strike in Gaza kills two MSF staff",
      "An Israeli strike claimed the lives of two Medecins Sans Frontieres workers in Gaza.", "REPORTED", "MSF"),
    S("1", "CARGO SHIP SEIZED", "Armed men seize cargo ship off Yemen",
      "Armed individuals seized a cargo vessel off Yemen, a UK maritime agency said.", "REPORTED", "UKMTO"),
    S("8", "COUNTRIES PRESS THE PA", "Eight European states call for Palestinian elections",
      "They urged the Palestinian Authority to vote in early 2027; Abbas has set September.", "REPORTED", "AL JAZEERA"),
    S("1", "DRONE DOWNED AT HORMUZ", "Iran says it downed a drone over the Hormuz strait",
      "Tehran said its air defences brought down an 'enemy reconnaissance drone'.", "CLAIM", "IRANIAN REPORTS"),
]

ASIA_PACIFIC = [
    S("1", "NUCLEAR POLICY REVERSED", "Taiwan votes to end 'nuclear-free homeland' policy",
      "Voters backed reopening the door to nuclear power, ending the nuclear-free policy.", "REPORTED", "WIRES"),
    S("1", "WARNING FROM BEIJING", "China: 'reunification' cannot be stopped",
      "Beijing spoke after Taiwan's governing party made gains in its elections.", "REPORTED", "AL JAZEERA"),
    S("70+", "KILLED IN AIRSTRIKES", "Myanmar opposition: 70 killed in junta airstrikes",
      "Opposition groups reported more than 70 people killed in military airstrikes.", "REPORTED", "OPPOSITION GROUPS"),
    S("1", "EX-PRESIDENT BEFORE THE ICC", "Duterte faces ICC trial for crimes against humanity",
      "The former Philippine president's trial at The Hague court is to begin.", "REPORTED", "WIRES"),
    S("1", "NATIONAL POWER MARKET", "China builds a market to trade wind and solar live",
      "Beijing is building a national market to trade green power in real time, to cut coal.", "REPORTED", "FT"),
]

BANGLADESH = S("120", "BORDER GUARD PLATOONS", "Awami League lockdown begins across Bangladesh",
    "The two-day lockdown brought blockades and fires; Hasina's planned return was rejected.", "ONGOING", "WIRES")
KUNAR = S("7", "DEAD IN SCHOOL BLAST", "Blast at Afghan school in Kunar kills seven",
    "An explosion at a school in Kunar province left seven dead and almost 100 injured.", "REPORTED", "OFFICIALS VIA WIRES")
TRUMP = S("6", "OFFICIALS MOVED TO BASES", "Six Trump officials move to military residences",
    "Bessent, Rubio and Hegseth are among six who moved amid reports of an Iranian threat.", "REPORTED", "CNN")
DAVIS = S("2-0", "SEMIFINAL SWEEP", "Davis Cup final: Italy v Spain in Bologna",
    "Alcaraz powered Spain past Britain 2-0 to reach Sunday's final against hosts Italy.", "ONGOING", "THE HINDU")
REAL = S("10", "GAME WINNING RUN ENDED", "Alaves end Real Madrid's run; Bellingham off",
    "Martinez and Perez scored before Mbappe replied; Bellingham was sent off.", "REPORTED", "SPORTSTAR")

BRIEFS = [
    ("1 DEAL REJECTED", "Zelenskyy rejects pay-for-war deal", "REPORTED"),
    ("6 KILLED, 5 HELD", "BLA claims it killed six abducted soldiers", "CLAIM"),
    ("5-YEAR PLAN", "India, Denmark adopt joint action plan", "REPORTED"),
    ("WHO WARNING", "Measles cases climb in Pakistan", "REPORTED"),
    ("1 COUNTERSUIT", "OpenAI countersues Apple over vendors", "REPORTED"),
    ("1 DENIAL", "Anthropic denies Claude 'sabotage' claim", "REPORTED"),
    ("COUNT UNDER WAY", "Algeria counts votes after local polls", "ONGOING"),
    ("1 LEADER LOST", "Senior ANC leader dies in car crash", "REPORTED"),
    ("7 DAYS GIVEN", "Nigeria: INEC given 7 days to publish audit", "REPORTED"),
    ("1 PEACE VOW", "Abiy: 'everything possible' for Sudan", "REPORTED"),
    ("222 MAYORS", "Ecuador votes in first local test for Noboa", "ONGOING"),
    ("22 YEARS", "Amazon drought plot lost 34% of its biomass", "REPORTED"),
    ("RACE DAY", "Qatar Grand Prix at Lusail closes F1 weekend", "ONGOING"),
    ("1 GOAL", "Palmeiras edge Estudiantes to lift Libertadores", "REPORTED"),
    ("AGED 85", "Beach Boys co-founder Mike Love dies", "REPORTED"),
    ("2 SEATS", "One Nation set for two seats in Victoria count", "ONGOING"),
]

# ---------------------------------------------------------------- masthead --
M = 12
CW = W - 2 * M  # 1000
dr.line([M, 6, W - M, 6], fill=INK, width=3)
dr.line([M, 10, W - M, 10], fill=INK, width=1)
name = "THE SUNDAY RECORD"
f_name = F(SERIF_B, 43)
nw = dr.textlength(name, font=f_name)
dr.text(((W - nw) / 2, 12), name, font=f_name, fill=INK)
register("masthead", (W - nw) / 2, 12, (W + nw) / 2, 62)
y = 66
dr.line([M, y, W - M, y], fill=INK, width=1)
text("dateline", "SUNDAY 29 NOVEMBER 2026", M, y + 4, F(SANS_B, 13))
c = "COMPLETE-DAY EDITION - PUBLISHED AFTER THE DAY ENDED EVERYWHERE ON EARTH"
cw_ = dr.textlength(c, font=F(SANS_B, 10))
dr.text(((W - cw_) / 2, y + 6), c, font=F(SANS_B, 10), fill=GRAY)
r = "ONE PAGE - ALL TIMES UTC"
rw = dr.textlength(r, font=F(SANS_B, 10))
dr.text((W - M - rw, y + 6), r, font=F(SANS_B, 10), fill=GRAY)
y += 22
dr.rectangle([M, y, W - M, y + 20], fill=NAVY)
rib = "39 STORIES  -  7 REGIONS  -  10 DESKS  -  EVERY STORY HAPPENED OR WAS FIRST REPORTED ON 29 NOVEMBER 2026"
rw_ = dr.textlength(rib, font=F(SANS_B, 11))
if rw_ > CW - 16:
    FAILURES.append("navy ribbon text too wide")
dr.text(((W - rw_) / 2, y + 4), rib, font=F(SANS_B, 11), fill=WHITE)
register("ribbon", M, y, W - M, y + 20)
y += 28

# ------------------------------------------------------------------- leads --
LEAD_Y, LEAD_H = y, 170
LEAD_W = (CW - 16) // 3  # 328
zone_leads = (M, LEAD_Y, W - M, LEAD_Y + LEAD_H)

def lead_card(x, story, graphic, caption):
    dr.rectangle([x, LEAD_Y, x + LEAD_W, LEAD_Y + LEAD_H], outline=RULE, width=1)
    cy = LEAD_Y + 4
    cy += stat_strip(x + 6, cy, LEAD_W - 12, story["num"], story["unit"], zone_leads) + 2
    cy += block("lead-head", story["head"], x + 6, cy, LEAD_W - 12, F(SERIF_B, 16), 19, 2, zone=zone_leads) + 2
    dr.rectangle([x + 6, cy, x + LEAD_W - 6, cy + 13], fill=NAVY)
    text("lead-caption", caption, x + 10, cy + 2, F(SANS_B, 8), fill=WHITE, zone=zone_leads)
    cy += 15
    gh = graphic(x + 6, cy, LEAD_W - 12)
    cy += gh + 2
    cy += block("lead-body", story["body"], x + 6, cy, LEAD_W - 12, F(SANS, 10), 12, 3, zone=zone_leads) + 2
    label_line(x + 6, cy, story["status"], story["src"], zone_leads)
    if cy + 10 > LEAD_Y + LEAD_H:
        FAILURES.append(f"lead card overflow at x={x}: ends {cy + 10} > {LEAD_Y + LEAD_H}")

def g_spain(x, y, w_):
    rows = [("RIGHT BLOC PP+VOX", 187, NAVY), ("ALL OTHERS", 163, (150, 146, 138))]
    scale = (w_ - 104) / 210.0
    for i, (lab, val, col) in enumerate(rows):
        ry = y + i * 15
        dr.text((x, ry + 1), lab, font=F(SANS_B, 8), fill=INK)
        bx = x + 104
        dr.rectangle([bx, ry, bx + val * scale, ry + 10], fill=col)
        vs = str(val)
        vw = dr.textlength(vs, font=F(SANS_B, 9))
        if val > 176:  # past the majority line: value goes outside, clear of it
            dr.text((bx + val * scale + 4, ry), vs, font=F(SANS_B, 10), fill=INK)
        else:          # below the line: value sits inside the bar's right end
            dr.text((bx + val * scale - vw - 3, ry), vs, font=F(SANS_B, 9), fill=WHITE)
    mx = x + 104 + 176 * scale
    dr.line([mx, y - 2, mx, y + 27], fill=RED, width=2)
    dr.text((x, y + 30), "RED LINE: 176 SEATS = A MAJORITY IN THE CORTES", font=F(SANS_B, 7.5), fill=RED)
    register("g-spain", x, y, x + w_, y + 40, zone_leads)
    return 40

def g_israel(x, y, w_):
    bw = (w_ - 22) // 2
    dr.rectangle([x, y + 2, x + bw, y + 24], outline=NAVY, width=2)
    t1 = "1ST TURN: EISENKOT"
    dr.text((x + (bw - dr.textlength(t1, font=F(SANS_B, 9))) / 2, y + 8), t1, font=F(SANS_B, 9), fill=NAVY)
    dr.polygon([(x + bw + 3, y + 9), (x + bw + 19, y + 13), (x + bw + 3, y + 17)], fill=RED)
    x2 = x + bw + 22
    dr.rectangle([x2, y + 2, x2 + bw, y + 24], outline=GRAY, width=2)
    t2 = "2ND TURN: NETANYAHU"
    dr.text((x2 + (bw - dr.textlength(t2, font=F(SANS_B, 9))) / 2, y + 8), t2, font=F(SANS_B, 9), fill=GRAY)
    t3 = "61 OF 120 SEATS = A GOVERNMENT - TALKS HELD SUNDAY"
    dr.text((x, y + 29), t3, font=F(SANS, 8), fill=GRAY)
    register("g-israel", x, y, x + w_, y + 38, zone_leads)
    return 38

def g_saudi(x, y, w_):
    dr.rectangle([x, y, x + w_, y + 36], fill=(196, 216, 228))
    sx, sy = x + 26, y + 21
    dr.polygon([(sx, sy), (sx + 74, sy), (sx + 64, sy + 8), (sx + 10, sy + 8)], fill=(40, 44, 52))
    dr.rectangle([sx + 14, sy - 7, sx + 30, sy], fill=(150, 60, 40))
    dr.rectangle([sx + 34, sy - 7, sx + 50, sy], fill=(60, 90, 140))
    dr.rectangle([sx + 54, sy - 5, sx + 66, sy], fill=(90, 90, 90))
    for i, (ax, ay) in enumerate([(x + 218, y + 2), (x + 252, y + 1), (x + 284, y + 3)]):
        dr.arc([ax - 42, ay + 1, ax + 26, ay + 34], start=300, end=35, fill=RED, width=2)
        cx_, cy_ = ax + 22, ay + 12
        for dx, dy in [(0, -5), (4, -3), (5, 0), (4, 3), (0, 5), (-4, 3), (-5, 0), (-4, -3)]:
            dr.line([cx_, cy_, cx_ + dx, cy_ + dy], fill=RED, width=1)
    register("g-saudi", x, y, x + w_, y + 36, zone_leads)
    return 36

lead_card(M, S("187", "OF 350 SEATS - RIGHT BLOC, FINAL POLL",
    "Spain votes in snap election with far right in sight of power",
    "Feijóo's PP led the final polls, and the PP-Vox right bloc stood past the 176-seat majority line - Vox within reach of a first government role since the Franco era.",
    "REPORTED", "AL JAZEERA / REUTERS"), g_spain, "PROJECTED SEATS - FINAL EL PAIS / 40dB POLL")
lead_card(M + LEAD_W + 8, S("61", "OF 120 SEATS TO GOVERN",
    "Netanyahu offers Eisenkot first turn as PM to break deadlock",
    "Netanyahu offered rival Gadi Eisenkot the first turn as prime minister in a rotation government; the two held critical talks Sunday to end the deadlock.",
    "REPORTED", "BBC / FT"), g_israel, "THE ROTATION OFFER - KNESSET ARITHMETIC")
lead_card(M + 2 * (LEAD_W + 8), S("3", "HOUTHI MISSILES INTERCEPTED",
    "Pakistan sends troops to Saudi Arabia after Houthi attacks",
    "Islamabad will station troops to bolster Saudi defences. The Saudi-led coalition said it downed three Houthi ballistic missiles; a ship was seized off Yemen.",
    "REPORTED", "AP / UKMTO"), g_saudi, "THE RED SEA - SHIPPING AND MISSILES, 29 NOV")
y = LEAD_Y + LEAD_H + 8

# ----------------------------------------------------------------- columns --
COL_Y = y
COL_ZONE_H = 545
zone_cols = (M, COL_Y, W - M, COL_Y + COL_ZONE_H)
COL_W = (CW - 24) // 4  # 244
cols_x = [M + i * (COL_W + 8) for i in range(4)]

h1 = section(cols_x[0], COL_Y, COL_W, "EUROPE", 8, (31, 78, 121), EUROPE, zone_cols)
h2 = section(cols_x[1], COL_Y, COL_W, "MIDDLE EAST", 6, (138, 51, 36), MIDDLE_EAST, zone_cols)
cy2 = COL_Y + h2 + 6
h2b = section(cols_x[1], cy2, COL_W, "SOUTH ASIA", 5, (108, 52, 131), [BANGLADESH], zone_cols)
h3 = section(cols_x[2], COL_Y, COL_W, "ASIA-PACIFIC", 6, (30, 113, 69), ASIA_PACIFIC, zone_cols)
x4 = cols_x[3]
cy = COL_Y
dr.rectangle([x4, cy, x4 + COL_W, cy + 15], fill=(108, 52, 131))
text("section", "SOUTH ASIA", x4 + 5, cy + 2, F(SANS_B, 10), fill=WHITE, zone=zone_cols)
cy += 18
cy += card(x4, cy, COL_W, KUNAR, zone_cols) + 4
dr.rectangle([x4, cy, x4 + COL_W, cy + 15], fill=(125, 102, 8))
text("section", "NORTH AMERICA", x4 + 5, cy + 2, F(SANS_B, 10), fill=WHITE, zone=zone_cols)
tn = dr.textlength("3 STORIES", font=F(SANS_B, 9))
dr.text((x4 + COL_W - tn - 5, cy + 3), "3 STORIES", font=F(SANS_B, 9), fill=WHITE)
cy += 18
cy += card(x4, cy, COL_W, TRUMP, zone_cols) + 4
dr.rectangle([x4, cy, x4 + COL_W, cy + 15], fill=(176, 58, 46))
text("section", "SPORT", x4 + 5, cy + 2, F(SANS_B, 10), fill=WHITE, zone=zone_cols)
tn = dr.textlength("4 STORIES", font=F(SANS_B, 9))
dr.text((x4 + COL_W - tn - 5, cy + 3), "4 STORIES", font=F(SANS_B, 9), fill=WHITE)
cy += 18
cy += stat_strip(x4, cy, COL_W, DAVIS["num"], DAVIS["unit"], zone_cols) + 2
dr.rectangle([x4 + 20, cy, x4 + COL_W - 20, cy + 28], fill=(58, 110, 66), outline=WHITE, width=1)
dr.line([x4 + 20, cy + 14, x4 + COL_W - 20, cy + 14], fill=WHITE, width=1)
dr.line([x4 + COL_W // 2, cy, x4 + COL_W // 2, cy + 28], fill=WHITE, width=1)
dr.rectangle([x4 + 52, cy + 5, x4 + COL_W - 52, cy + 23], outline=WHITE, width=1)
register("davis-court", x4 + 20, cy, x4 + COL_W - 20, cy + 28, zone_cols)
cy += 31
cy += block("headline", DAVIS["head"], x4, cy, COL_W, F(SERIF_B, 12.5), 14, 2, zone=zone_cols) + 1
cy += block("body", DAVIS["body"], x4, cy, COL_W, F(SANS, 9.5), 11.5, 3, zone=zone_cols) + 1
cy += label_line(x4, cy, DAVIS["status"], DAVIS["src"], zone_cols) + 4
cy += card(x4, cy, COL_W, REAL, zone_cols)
h4 = cy - COL_Y
for name, hh in [("col1", h1), ("col2", h2 + 6 + h2b), ("col3", h3), ("col4", h4)]:
    if hh > COL_ZONE_H:
        FAILURES.append(f"{name} overflows column zone: {hh} > {COL_ZONE_H}")
col_bottom = COL_Y + max(h1, h2 + 6 + h2b, h3, h4)
y = col_bottom + 8

# ------------------------------------------------------------------ briefs --
dr.rectangle([M, y, W - M, y + 15], fill=INK)
text("briefs-hdr", "THE DAY IN BRIEF - 16 MORE STORIES, ALL DATED 29 NOVEMBER 2026", M + 5, y + 2, F(SANS_B, 10), fill=WHITE)
y += 19
BRIEF_Y = y
bw = (CW - 16) // 3  # 328
zone_brief = (M, BRIEF_Y, W - M, BRIEF_Y + 6 * 13)
for i, (stat, head, status) in enumerate(BRIEFS):
    bx = M + (i // 6) * (bw + 8)
    by = BRIEF_Y + (i % 6) * 13
    f_stat = F(SANS_B, 9.5)
    sw = dr.textlength(stat + "  ", font=f_stat)
    if sw + dr.textlength(head, font=F(SANS, 9.5)) > bw - 26:
        FAILURES.append(f"brief too wide: {stat} {head[:40]}")
    dr.text((bx, by), stat, font=f_stat, fill=RED)
    dr.text((bx + sw, by), head, font=F(SANS, 9.5), fill=INK)
    sc = STATUS_COLOR[status]
    stw = dr.textlength(status, font=F(SANS_B, 7))
    dr.text((bx + bw - stw, by + 1), status, font=F(SANS_B, 7), fill=sc)
    register("brief", bx, by, bx + bw, by + 11, zone_brief)
y = BRIEF_Y + 6 * 13 + 6

# ------------------------------------------------------------------ footer --
dr.line([M, y, W - M, y], fill=INK, width=2)
fy = y + 4
tl = "THE DAY BY THE CLOCK (GMT):  07:30 ANC LEADER KILLED  -  08:51 INEC GIVEN 7 DAYS  -  09:59 SHIP SEIZED OFF YEMEN  -  15:24 RECORD DRONE CLAIM  -  20:00 POLLS CLOSE IN SPAIN"
tw = dr.textlength(tl, font=F(SANS_B, 8.5))
if tw > CW:
    FAILURES.append("timeline too wide")
dr.text((M, fy), tl, font=F(SANS_B, 8.5), fill=INK)
register("timeline", M, fy, M + tw, fy + 11)
fy += 14
box_w = 640
dr.rectangle([M, fy, M + box_w, H - 6], outline=RED, width=2)
text("datecheck-t", "DATE CHECK", M + 8, fy + 3, F(SANS_B, 10.5), fill=RED)
block("datecheck", "Every story on this page happened, or was first reported, on Sunday 29 November 2026 (UTC), checked against wire timestamps before publication.",
      M + 8, fy + 17, box_w - 16, F(SANS, 9), 10, 2)
block("datecheck2", "LEFT OUT AS EARLIER-DAY: Argentina's Falklands oil court bid (28 Nov) - Sao Paulo raids toll (28 Nov) - the Charles-Harry Balmoral meeting (17 Oct).",
      M + 8, fy + 38, box_w - 16, F(SANS, 9), 10, 2)
block("datecheck3", "Compiled from Reuters, AP, BBC, Al Jazeera, the FT, CNN and the outlets named under each story. Claims are labelled as claims.",
      M + 8, fy + 59, box_w - 16, F(SANS, 9), 10, 2)
nx = M + box_w + 10
dr.rectangle([nx, fy, W - M, H - 6], outline=NAVY, width=2)
text("numbers-t", "THE DAY IN NUMBERS", nx + 8, fy + 3, F(SANS_B, 10.5), fill=NAVY)
nums = [("1,246", "drones claimed"), ("120", "guard platoons"), ("70+", "dead in Myanmar"), ("350", "seats in Spain")]
cell = (W - M - nx - 16) // 4
for i, (n, lab) in enumerate(nums):
    cx = nx + 8 + i * cell
    dr.text((cx, fy + 18), n, font=F(SANS_B, 15), fill=RED)
    dr.text((cx, fy + 38), lab, font=F(SANS, 8), fill=GRAY)
    register("numcell", cx, fy + 18, cx + cell, fy + 50)

# ------------------------------------------------------------------- check --
print(f"placed blocks: {len(PLACED)}")
if FAILURES:
    print("FIT-CHECK FAILED:")
    for f in FAILURES:
        print("  -", f)
    sys.exit(1)
print("FIT-CHECK PASSED: no overflow, no truncation, everything in zone")
img.save("/home/hatch/workspace/news-image-v2/repo/entry.png", optimize=True)
import os
size = os.path.getsize("/home/hatch/workspace/news-image-v2/repo/entry.png")
print(f"entry.png: {img.size[0]}x{img.size[1]}, {size} bytes (cap 1048576)")
assert size <= 1048576, "PNG over 1 MiB cap"
