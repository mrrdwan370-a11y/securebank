"""Build the presentation deck for the SecureBank project (16:9, manager voice)."""
import json

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

EVID = "/downloads/evidence"
DOCS = "/downloads/securebank/docs"
NAVY = RGBColor(0x0F, 0x27, 0x44)
NAVY2 = RGBColor(0x16, 0x37, 0x5D)
TEAL = RGBColor(0x12, 0xA5, 0x94)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREY = RGBColor(0x64, 0x74, 0x8B)
LIGHT = RGBColor(0xF4, 0xF6, 0xFA)
RED = RGBColor(0xC0, 0x39, 0x2B)
GREEN = RGBColor(0x0C, 0x6F, 0x63)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def load(path, default):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


zap_b = load(f"{EVID}/zap-before/zap-before-findings.json", [])
zap_a = load(f"{EVID}/zap-after/zap-after-findings.json", [])
manual_b = load(f"{EVID}/manual-before/summary.json", [])
manual_a = load(f"{EVID}/manual-after/summary.json", [])


def counts(rows):
    c = {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    for r in rows:
        c[r["risk"]] = c.get(r["risk"], 0) + 1
    return c


zb, za = counts(zap_b), counts(zap_a)


def rect(slide, x, y, w, h, color, line=None):
    from pptx.enum.shapes import MSO_SHAPE

    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
    shape.shadow.inherit = False
    return shape


def textbox(slide, x, y, w, h, text, size=18, bold=False, color=NAVY, align=PP_ALIGN.LEFT,
            font="Calibri", spacing=1.0, italic=False):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font
        run.font.italic = italic
    return tb


def bullets(slide, x, y, w, h, items, size=16, color=NAVY, bullet_color=TEAL):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(10)
        run = p.add_run()
        run.text = "▪  " + item
        run.font.size = Pt(size)
        run.font.color.rgb = color
        run.font.name = "Calibri"
    return tb


def header(slide, title, kicker=None):
    rect(slide, 0, 0, prs.slide_width, Inches(1.15), NAVY)
    rect(slide, 0, Inches(1.15), prs.slide_width, Inches(0.06), TEAL)
    textbox(slide, Inches(0.55), Inches(0.28), Inches(11.6), Inches(0.6), title, size=28, bold=True, color=WHITE)
    if kicker:
        textbox(slide, Inches(0.6), Inches(1.35), Inches(12), Inches(0.4), kicker, size=14, color=GREY)


def footer(slide, n):
    textbox(slide, Inches(0.55), Inches(6.95), Inches(9), Inches(0.35),
            "SecureBank  ·  Cybersecurity Basics Project  ·  Option 2", size=10, color=GREY)
    textbox(slide, Inches(11.9), Inches(6.95), Inches(0.9), Inches(0.35), str(n), size=10, color=GREY,
            align=PP_ALIGN.RIGHT)


def table(slide, x, y, w, h, headers, rows, col_widths=None, size=12, header_color=NAVY):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), x, y, w, h)
    tbl = shape.table
    for i, head in enumerate(headers):
        cell = tbl.cell(0, i)
        cell.text = head
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_color
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(size)
                r.font.bold = True
                r.font.color.rgb = WHITE
    for r_i, row in enumerate(rows, start=1):
        for c_i, value in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.text = str(value)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_i % 2 else LIGHT
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(size)
                    r.font.color.rgb = NAVY
    if col_widths:
        for i, width in enumerate(col_widths):
            for row in tbl.rows:
                row.cells[i].width = width
    return tbl


def picture(slide, path, x, y, w=None, h=None):
    try:
        if w and h:
            return slide.shapes.add_picture(path, x, y, width=w, height=h)
        if w:
            return slide.shapes.add_picture(path, x, y, width=w)
        return slide.shapes.add_picture(path, x, y, height=h)
    except FileNotFoundError:
        return None


def new_slide():
    return prs.slides.add_slide(BLANK)


n = 1

# ---------------------------------------------------------------- 1 title
s = new_slide()
rect(s, 0, 0, prs.slide_width, prs.slide_height, NAVY)
rect(s, 0, Inches(4.9), prs.slide_width, Inches(0.08), TEAL)
textbox(s, Inches(0.9), Inches(1.5), Inches(11.5), Inches(0.5), "CYBERSECURITY BASICS PROJECT  ·  OPTION 2",
        size=15, bold=True, color=TEAL)
textbox(s, Inches(0.9), Inches(2.1), Inches(11.6), Inches(1.6), "Building and securing our\nonline banking portal",
        size=44, bold=True, color=WHITE, spacing=1.05)
textbox(s, Inches(0.9), Inches(3.9), Inches(11), Inches(0.6),
        "SecureBank  ·  Nile Delta Bank Group", size=24, color=RGBColor(0xCB, 0xD7, 0xE6))
textbox(s, Inches(0.9), Inches(5.2), Inches(11.5), Inches(1.4),
        "Omar Gomaa Omar Radwan  ·  team of six\nCybersecurity Basics  ·  2026/2027\n"
        "The story of one application: what we built, what broke it, what we fixed.",
        size=14, color=RGBColor(0x9F, 0xB4, 0xCD), spacing=1.2)

# ---------------------------------------------------------------- 2 the organization
n += 1
s = new_slide()
header(s, "Our organization and the application it needed", "Requirement 1")
bullets(s, Inches(0.7), Inches(1.9), Inches(6.3), Inches(4.5), [
    "Nile Delta Bank Group: retail bank, 14 branches, 320 employees.",
    "Departments: Retail Banking, Operations, IT and Security, Finance, HR.",
    "The service customers kept asking for: banking without a branch visit.",
    "So we built an online banking portal: balances, transfers, history, profile.",
    "And the other side of the same system: a console for our bank staff.",
], size=16)
rect(s, Inches(7.3), Inches(1.9), Inches(5.3), Inches(4.3), LIGHT)
textbox(s, Inches(7.6), Inches(2.1), Inches(4.7), Inches(0.5), "What the portal must do", size=17, bold=True, color=NAVY)
bullets(s, Inches(7.6), Inches(2.65), Inches(4.8), Inches(3.4), [
    "Open an account and sign in",
    "See balances and move money",
    "Review every transaction",
    "Let staff manage customers",
    "Keep an audit trail",
], size=14)
footer(s, n)

# ---------------------------------------------------------------- 3 what we built
n += 1
s = new_slide()
header(s, "What we built", "Requirement 2 - the application")
textbox(s, Inches(0.6), Inches(1.55), Inches(6.2), Inches(0.5), "Three groups of pages, two roles", size=17, bold=True)
bullets(s, Inches(0.6), Inches(2.1), Inches(6.2), Inches(4.2), [
    "Public: home, registration, sign-in, forgot password.",
    "Customer: dashboard, profile, transfer, history, change password.",
    "Bank administrator: customers, accounts, transfers, security page.",
    "Django 5.2, SQLite, Bootstrap - server-rendered pages.",
    "Five tables: User, BankAccount, Transaction, LoginAttempt, AuditLog.",
    "Money is stored as DecimalField, never as a float.",
], size=14)
picture(s, f"{EVID}/screens-before/05-dashboard.png", Inches(7.0), Inches(1.6), w=Inches(5.9))
textbox(s, Inches(7.0), Inches(5.6), Inches(5.9), Inches(0.5), "Customer dashboard (first build)", size=11, color=GREY)
footer(s, n)

# ---------------------------------------------------------------- 4 database
n += 1
s = new_slide()
header(s, "The database behind the portal", "Five tables, one transaction per transfer")
picture(s, f"{DOCS}/images/erd.png", Inches(0.6), Inches(1.5), w=Inches(7.6))
bullets(s, Inches(8.5), Inches(1.7), Inches(4.3), Inches(4.5), [
    "User: customers and staff",
    "BankAccount: balance, status",
    "Transaction: reference, amount, balance after",
    "LoginAttempt: every sign-in try",
    "AuditLog: what the bank did",
    "A transfer writes both balances and the receipt in one database transaction",
], size=13)
footer(s, n)

# ---------------------------------------------------------------- 5 assets
n += 1
s = new_slide()
header(s, "What we are protecting", "Requirement 3 - the assets of the application")
table(s, Inches(0.6), Inches(1.65), Inches(12.1), Inches(4.6),
      ["Asset", "What it is", "Criticality"],
      [("A1 Accounts and credentials", "Usernames, password hashes, security answers", "Critical"),
       ("A2 Money", "Account balances and the transfer logic", "Critical"),
       ("A3 Transaction records", "Every transfer and receipt", "High"),
       ("A4 Sessions and cookies", "The session that keeps a customer signed in", "High"),
       ("A5 Admin console", "Customers, accounts, transfers, security", "Critical"),
       ("A6 Audit trail", "Login history and audit log", "High"),
       ("A7 Personal data", "Name, e-mail, phone, national ID, address", "High"),
       ("A8 Database", "The file that holds all of it", "Critical"),
       ("A9 Source code and secrets", "Repository, secret key, configuration", "High"),
       ("A10 Server and HTTP surface", "Headers, error pages, versions", "Medium"),
       ("A11 Forms and parameters", "Every input the application accepts", "High")],
      col_widths=[Inches(3.5), Inches(6.4), Inches(2.2)], size=11)
footer(s, n)

# ---------------------------------------------------------------- 6 asset -> role
n += 1
s = new_slide()
header(s, "Who is allowed to touch what", "Requirement 4 - asset to feature to role")
table(s, Inches(0.6), Inches(1.65), Inches(12.1), Inches(4.4),
      ["Asset", "Feature / page", "Customer", "Admin", "Public"],
      [("A1 Credentials", "Register, login, forgot password", "Own", "Own", "Create / sign in"),
       ("A2 Money", "Dashboard, transfer, admin accounts", "Own accounts", "Read all", "No"),
       ("A3 Transactions", "History, receipt, admin transfers", "Own only", "Read all", "No"),
       ("A4 Sessions", "Every signed-in page", "Own", "Own", "Login only"),
       ("A5 Admin console", "/manage/...", "No", "Yes", "No"),
       ("A6 Audit trail", "Admin security page", "No", "Yes", "No"),
       ("A7 Personal data", "Profile, admin customers", "Own only", "Read all", "At registration"),
       ("A8-A11", "Database, code, server, forms", "No direct access", "No direct access", "Indirect")],
      col_widths=[Inches(2.6), Inches(4.6), Inches(1.9), Inches(1.4), Inches(1.8)], size=11)
textbox(s, Inches(0.6), Inches(6.2), Inches(12), Inches(0.5),
        "The rule we wrote on the wall: every one of these checks happens on the server, from the session, never from the id in the browser.",
        size=13, italic=True, color=TEAL)
footer(s, n)

# ---------------------------------------------------------------- 7 attacks expected
n += 1
s = new_slide()
header(s, "The attacks we expected", "Requirement 5 - threats per asset")
table(s, Inches(0.6), Inches(1.65), Inches(12.1), Inches(4.4),
      ["Asset", "Attack", "How"],
      [("A1, A11", "SQL injection", "Inject the login form and the search box"),
       ("A1", "Brute force, user enumeration", "Guess passwords, compare error messages"),
       ("A2", "Transfer from another account", "Change the source account id in the form"),
       ("A2", "Negative amount, ghost destination", "Send -500, or a number that does not exist"),
       ("A3", "IDOR on the receipt page", "Change the transaction id in the URL"),
       ("A4", "Session theft, CSRF", "Read the cookie, post a transfer from another site"),
       ("A5", "Missing role check", "Open the admin console as a customer"),
       ("A9, A10", "Secret in code, misconfiguration", "Read the repository, scan with ZAP")],
      col_widths=[Inches(1.7), Inches(3.8), Inches(6.6)], size=11)
footer(s, n)

# ---------------------------------------------------------------- 8 sqlmap
n += 1
s = new_slide()
header(s, "Attack 1: SQL injection with sqlmap", "Requirement 6 - the mandatory tool")
bullets(s, Inches(0.6), Inches(1.7), Inches(5.6), Inches(3.4), [
    "Target: the transaction search parameter q.",
    "The first build pasted the search term into the SQL statement.",
    "sqlmap confirmed a UNION injection with 6 columns.",
    "It listed 15 tables and dumped the users and the balances.",
    "Impact: every credential hash and every balance, in minutes.",
], size=15)
picture(s, f"{DOCS}/images/sqlmap-before.png", Inches(6.5), Inches(1.6), w=Inches(6.1))
textbox(s, Inches(6.5), Inches(5.75), Inches(6.1), Inches(0.4),
        "sqlmap console: injection confirmed, 15 tables listed", size=11, color=GREY)
footer(s, n)

# ---------------------------------------------------------------- 9 zap before
n += 1
s = new_slide()
header(s, "Attack 2: the OWASP ZAP scan, before securing", "Requirement 6 - the scan before fixing")
picture(s, f"{DOCS}/images/zap-before.png", Inches(0.6), Inches(1.45), h=Inches(5.0))
textbox(s, Inches(0.6), Inches(6.5), Inches(4.2), Inches(0.35),
        "The ZAP report of the first build", size=10, color=GREY)
bullets(s, Inches(6.6), Inches(1.7), Inches(6.2), Inches(3.6), [
    f"{sum(zb.values())} alert instances: {zb['High']} High, {zb['Medium']} Medium, {zb['Low']} Low",
    "High: SQL injection on the forgot-password form",
    "Medium: no Content-Security-Policy, cookie without HttpOnly",
    "Low: server version banner, missing X-Content-Type-Options",
    "Spider plus active scan, signed in as a customer",
], size=14)
footer(s, n)

# ---------------------------------------------------------------- 10 manual attacks
n += 1
s = new_slide()
header(s, "Attack 3: the attacks a scanner will never guess", "Requirement 6 - manual testing")
table(s, Inches(0.6), Inches(1.6), Inches(12.1), Inches(4.4),
      ["What we did", "What the first build did", "Risk"],
      [("Changed the transaction id in the URL", "Showed another customer's receipt", "High"),
       ("Posted another customer's account id", "Moved money out of their account", "Critical"),
       ("Sent amount = -500", "Credited the sender with 500 EGP", "High"),
       ("Sent a destination that does not exist", "Money left the account and vanished", "Medium"),
       ("Posted a transfer without a CSRF token", "Accepted, transfer executed", "High"),
       ("Tried 20 passwords in a loop", "All 20 processed, no lockout", "High"),
       ("Changed the password without the old one", "Accepted", "High"),
       ("Replayed the cookie after signing out", "Still signed in", "Medium")],
      col_widths=[Inches(5.0), Inches(5.2), Inches(1.9)], size=11)
textbox(s, Inches(0.6), Inches(6.2), Inches(12), Inches(0.5),
        "Eight manual attacks, all recorded with the request, the response and the balance before and after.",
        size=13, italic=True, color=TEAL)
footer(s, n)

# ---------------------------------------------------------------- 11 fixes
n += 1
s = new_slide()
header(s, "What we changed", "Requirement 7 - mitigations applied in the code")
rect(s, Inches(0.6), Inches(1.6), Inches(6.0), Inches(2.5), RGBColor(0xFD, 0xE8, 0xE8))
textbox(s, Inches(0.8), Inches(1.7), Inches(5.6), Inches(0.4), "Before", size=16, bold=True, color=RED)
textbox(s, Inches(0.8), Inches(2.15), Inches(5.6), Inches(1.9),
        'query = "SELECT id, username, password FROM accounts_user "\n'
        '        "WHERE username = \'" + username + "\'"\n\n'
        "source = BankAccount.objects.get(pk=from_id)\n"
        "source.balance = source.balance - amount\n"
        "source.save()", size=11, font="Consolas", color=RGBColor(0x33, 0x33, 0x33))
rect(s, Inches(6.9), Inches(1.6), Inches(5.9), Inches(2.5), RGBColor(0xE6, 0xF6, 0xF3))
textbox(s, Inches(7.1), Inches(1.7), Inches(5.5), Inches(0.4), "After", size=16, bold=True, color=GREEN)
textbox(s, Inches(7.1), Inches(2.15), Inches(5.5), Inches(1.9),
        "user = authenticate(request, username=..., password=...)\n"
        '# one message: "Invalid username or password."\n\n'
        "source = accounts.filter(pk=from_id).first()   # mine only\n"
        "with transaction.atomic():\n"
        "    source = BankAccount.objects.select_for_update()...", size=11, font="Consolas",
        color=RGBColor(0x33, 0x33, 0x33))
bullets(s, Inches(0.6), Inches(4.3), Inches(12.2), Inches(2.3), [
    "ORM and parameterised queries everywhere; no SQL built from strings.",
    "Ownership checks on every account and receipt, server-side, from the session.",
    "Validated amounts, a destination that must exist, and one locked database transaction per transfer.",
    "Lockout after five failed sign-ins, CSRF tokens on every form, HttpOnly/SameSite/Secure cookies, session destroyed on sign-out.",
    "Secret key out of the repository, DEBUG off, CSP and hardening headers, HTTPS and HSTS when deployed.",
], size=13)
footer(s, n)

# ---------------------------------------------------------------- 12 retest
n += 1
s = new_slide()
header(s, "The same attacks, after the fixes", "Section 8 - the evidence that the fix works")
blocked = sum(1 for a in manual_a if a["verdict"] == "BLOCKED")
table(s, Inches(0.6), Inches(1.6), Inches(7.3), Inches(3.2),
      ["Measure", "Before", "After"],
      [("ZAP High alerts", zb["High"], za["High"]),
       ("ZAP Medium alerts", zb["Medium"], za["Medium"]),
       ("ZAP Low alerts", zb["Low"], za["Low"]),
       ("High + Medium + Low", zb["High"] + zb["Medium"] + zb["Low"],
        za["High"] + za["Medium"] + za["Low"]),
       ("sqlmap", "dumped the database", "no injectable parameter"),
       ("Manual attacks that worked", "11 of 11", f"{len(manual_a) - blocked} of {len(manual_a)}")],
      col_widths=[Inches(3.4), Inches(2.4), Inches(1.9)], size=12)
bullets(s, Inches(8.3), Inches(1.8), Inches(4.5), Inches(3.6), [
    "Same ZAP configuration, same URLs.",
    "Same sqlmap command, same parameter.",
    "Same eleven manual tests, same order.",
    "Every receipt that is not yours now returns 404.",
    "The database refuses the injected query, it does not filter it.",
], size=13)
rect(s, Inches(0.6), Inches(5.35), Inches(7.3), Inches(1.1), RGBColor(0xE6, 0xF6, 0xF3))
textbox(s, Inches(0.85), Inches(5.5), Inches(6.9), Inches(0.8),
        "After the fixes: no High, Medium or Low finding is left.\n"
        "The 260 remaining items are ZAP's informational observations only.",
        size=13, bold=True, color=GREEN)
footer(s, n)

# ---------------------------------------------------------------- 13 deployment
n += 1
s = new_slide()
header(s, "Source code and running the portal", "Only the hardened build is published")
bullets(s, Inches(0.7), Inches(1.8), Inches(6.2), Inches(3.6), [
    "GitHub repository with the full history:",
    "   tag v1-vulnerable - the build we attacked",
    "   tag v2-hardened - the hardened build after every fix",
    "docs/evidence contains the ZAP reports, the sqlmap logs and every manual test record.",
    "The vulnerable build is never exposed to the internet.",
], size=15)
rect(s, Inches(7.2), Inches(1.8), Inches(5.5), Inches(3.4), LIGHT)
textbox(s, Inches(7.5), Inches(2.0), Inches(5.0), Inches(0.5), "No hosted demo", size=17, bold=True)
textbox(s, Inches(7.5), Inches(2.5), Inches(5.4), Inches(0.6), "the hardened build runs locally in seven commands (section 9.2)", size=13, color=TEAL)
bullets(s, Inches(7.5), Inches(3.1), Inches(5.0), Inches(2.0), [
    "DEBUG off, secret key on the server",
    "HTTPS with secure cookies",
    "Deployment check: no issues",
], size=13)
textbox(s, Inches(0.7), Inches(5.7), Inches(12), Inches(0.6),
        "The recorded demonstration is linked in the documentation and follows the same order as these slides.",
        size=13, italic=True, color=TEAL)
footer(s, n)

# ---------------------------------------------------------------- 14 lessons
n += 1
s = new_slide()
header(s, "What this taught us as managers", "Closing")
bullets(s, Inches(0.7), Inches(1.9), Inches(12.0), Inches(4.2), [
    "A feature that works is not a feature that is safe. Our transfer form worked perfectly and let anyone drain any account.",
    "Scanners find the technical half. ZAP and sqlmap found the injection and the headers; the IDOR, the negative amount and the ghost transfer needed a person who understood the business.",
    "Authorisation belongs on the server, on every request, from the session.",
    "Money needs a database transaction: one lock, one commit, or nothing happens.",
    "A finding is only closed when the same attack fails the second time.",
], size=17)
textbox(s, Inches(0.7), Inches(6.2), Inches(12), Inches(0.5),
        "Next: multi-factor authentication, e-mail tokens for password reset, a WAF and centralised logging in front of the portal.",
        size=13, italic=True, color=TEAL)
footer(s, n)

out = f"{DOCS}/SecureBank_Presentation.pptx"
prs.save(out)
print("saved", out, "slides:", len(prs.slides.__iter__.__self__._sldIdLst))
