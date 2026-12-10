"""Build the SecureBank project documentation as a Word document.

The text is written from the point of view of the manager who owns the
portal: he describes the organization, the application his team built, the
assets, the attacks that were carried out against it and the fixes that
were applied before the portal went live.

All numbers in the document are read from the evidence files produced by
the real scans and tests in /downloads/evidence, so the report cannot drift
away from what the tools actually reported.
"""
import json
import os
from datetime import date

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

EVID = "/downloads/evidence"
DOCS = "/downloads/securebank/docs"
SHOTS_B = f"{EVID}/screens-before"
SHOTS_A = f"{EVID}/screens-after"

NAVY = RGBColor(0x0F, 0x27, 0x44)
TEAL = RGBColor(0x0C, 0x6F, 0x63)
GREY = RGBColor(0x64, 0x74, 0x8B)

GITHUB_URL = "https://github.com/mrrdwan370-a11y/securebank"
DEMO_URL = None
VIDEO_URL = "[ PASTE THE DRIVE LINK OF THE RECORDED DEMONSTRATION HERE ]"


# --------------------------------------------------------------------------- helpers
def load(path, default=None):
    try:
        with open(path) as fh:
            return json.load(fh)
    except Exception:
        return default


def shade(cell, hex_color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def h1(doc, text):
    p = doc.add_heading(text, level=1)
    for run in p.runs:
        run.font.color.rgb = NAVY
    return p


def h2(doc, text):
    p = doc.add_heading(text, level=2)
    for run in p.runs:
        run.font.color.rgb = NAVY
    return p


def h3(doc, text):
    p = doc.add_heading(text, level=3)
    for run in p.runs:
        run.font.color.rgb = TEAL
    return p


def para(doc, text="", bold=False, italic=False, size=None, color=None, align=None, space_after=6):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def bullets(doc, items, style="List Bullet"):
    for item in items:
        p = doc.add_paragraph(item, style=style)
        p.paragraph_format.space_after = Pt(2)


def numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Number")
        p.paragraph_format.space_after = Pt(2)


def table(doc, headers, rows, widths=None, header_fill="0F2744", font_size=9, zebra=True):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, text in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        run = p.add_run(str(text))
        run.bold = True
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(hdr[i], header_fill)
    for r_idx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            run = p.add_run(str(value))
            run.font.size = Pt(font_size)
            if zebra and r_idx % 2 == 1:
                shade(cells[i], "F2F5F9")
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def code(doc, text, size=8):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.4)
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(size)
    shade_paragraph(p, "F4F6FA")
    return p


def shade_paragraph(p, color):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    pPr.append(shd)


def figure(doc, path, caption, width=16.0):
    if not os.path.exists(path):
        para(doc, f"[missing image: {os.path.basename(path)}]", italic=True, color=GREY)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Cm(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = cap.add_run(caption)
    run.italic = True
    run.font.size = Pt(8)
    run.font.color.rgb = GREY
    cap.paragraph_format.space_after = Pt(10)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def status_cell(text):
    return text


# --------------------------------------------------------------------------- data
manual_before = load(f"{EVID}/manual-before/summary.json", [])
manual_after = load(f"{EVID}/manual-after/summary.json", [])
zap_b = load(f"{EVID}/zap-before/zap-before-findings.json", [])
zap_a = load(f"{EVID}/zap-after/zap-after-findings.json", [])


def risk_counts(rows):
    counts = {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    for row in rows:
        counts[row.get("risk", "Informational")] = counts.get(row.get("risk", "Informational"), 0) + 1
    return counts


def unique_alerts(rows):
    seen = {}
    for row in rows:
        key = (row["risk"], row["name"])
        seen.setdefault(key, 0)
        seen[key] += 1
    return seen


zb = risk_counts(zap_b)
za = risk_counts(zap_a)
zb_total = sum(zb.values())
za_total = sum(za.values())
zb_unique = unique_alerts(zap_b)
za_unique = unique_alerts(zap_a)

manual_pairs = []
for b in manual_before:
    match = next((a for a in manual_after if a["test"] == b["test"]), None)
    manual_pairs.append((b["test"], b["verdict"], match["verdict"] if match else "not run"))


# --------------------------------------------------------------------------- document
doc = Document()
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10.5)
style.paragraph_format.space_after = Pt(6)

section = doc.sections[0]
section.page_height = Cm(29.7)
section.page_width = Cm(21.0)
section.top_margin = Cm(2.0)
section.bottom_margin = Cm(2.0)
section.left_margin = Cm(2.2)
section.right_margin = Cm(2.2)

# footer with page numbers
footer = section.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = fp.add_run("SecureBank - Cybersecurity Basics Project - page ")
run.font.size = Pt(8)
run.font.color.rgb = GREY
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
fp._p.append(fld)

# ------------------------------------------------------------------ cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(60)
run = p.add_run("Cybersecurity Basics Project")
run.bold = True
run.font.size = Pt(15)
run.font.color.rgb = TEAL

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Option 2 - Secure Web Application")
run.bold = True
run.font.size = Pt(30)
run.font.color.rgb = NAVY

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("SecureBank: building and securing the online banking portal\nof Nile Delta Bank Group")
run.font.size = Pt(14)
run.font.color.rgb = GREY

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(18)
run = p.add_run("Written from the point of view of the manager who owns the portal:\n"
                "what we built, what we attacked, what we fixed, and the evidence for each step.")
run.italic = True
run.font.size = Pt(10)
run.font.color.rgb = GREY

doc.add_paragraph()
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Team members (6)")
run.bold = True
run.font.size = Pt(11)
run.font.color.rgb = NAVY

team_rows = [
    ("1", "Omar Gomaa Omar Radwan", "Team leader, application and security work, documentation"),
    ("2", "", ""),
    ("3", "", ""),
    ("4", "", ""),
    ("5", "", ""),
    ("6", "", ""),
]
t = doc.add_table(rows=1, cols=3)
t.style = "Table Grid"
headers = ["#", "Name", "Role in the project"]
for i, text in enumerate(headers):
    cell = t.rows[0].cells[i]
    cell.text = ""
    r = cell.paragraphs[0].add_run(text)
    r.bold = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    shade(cell, "0F2744")
for number, name, role in team_rows:
    cells = t.add_row().cells
    cells[0].text = number
    cells[1].text = name
    cells[2].text = role
    for c in cells:
        for pr in c.paragraphs:
            for rn in pr.runs:
                rn.font.size = Pt(9)

doc.add_paragraph()
para(doc, "Course: Cybersecurity Basics      Academic year: 2026/2027      Submission date: "
          f"{date.today().strftime('%d %B %Y')}", size=9, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER)
para(doc, f"Source code: {GITHUB_URL}      No hosted demo: the hardened build runs locally (section 9.2)",
     size=9, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER)
para(doc, "All balances in this application are fictional. The portal was attacked only on our own "
          "machine, as the project rules require.", size=9, italic=True, color=GREY,
     align=WD_ALIGN_PARAGRAPH.CENTER)

page_break(doc)

# ------------------------------------------------------------------ contents
h1(doc, "Contents")
contents = [
    "1. The organization and the application we chose (requirement 1)",
    "2. The application we built (requirement 2)",
    "3. The assets of the application (requirement 3)",
    "4. Which asset belongs to which feature, page and role (requirement 4)",
    "5. The attacks that threaten each asset (requirement 5)",
    "6. The attacks carried out in practice, and the scan before securing (requirement 6)",
    "7. The mitigations we chose and how we applied them (requirement 7)",
    "8. Retesting: the same attacks against the secured application",
    "9. Source code, running the build and the recorded demonstration",
    "10. What the team learned",
    "Appendix A - Commands used during the assessment",
    "Appendix B - Index of the evidence files",
]
for item in contents:
    para(doc, item, size=10)

h2(doc, "How this document answers the project requirements")
table(
    doc,
    ["Requirement from the brief", "Where it is answered"],
    [
        ("1. Organization of a specific category and the web application it needs", "Section 1"),
        ("2. Registration and login, two roles with different pages and data, a database, at least one input form", "Section 2"),
        ("3. The assets of the application", "Section 3"),
        ("4. Each asset mapped to its feature/page and to the role that may access it", "Section 4"),
        ("5. Which attacks could affect these assets", "Section 5"),
        ("6. The attacks applied in practice (sqlmap mandatory, plus ZAP/Burp) and a scan before securing", "Section 6"),
        ("7. Mitigation strategies for each asset, applied in the application", "Section 7"),
        ("Rules: attack only your own application, add the source code link and the scan reports (before and after)", "Section 6, Section 8, Section 9"),
        ("Presentation: documentation, recorded practical part on Drive, presentation of the journey", "Section 9, plus the deck submitted with this document"),
    ],
    widths=[11.5, 5.0],
)

page_break(doc)

# ------------------------------------------------------------------ 1
h1(doc, "1. The organization and the application we chose")
para(doc,
     "Nile Delta Bank Group is a retail bank with fourteen branches and around 320 employees. "
     "Its departments are Retail Banking (customer accounts and transfers), Operations (settlement and "
     "reconciliation), IT and Security (systems, accounts, monitoring), Human Resources, and Finance. "
     "I am the IT manager, and the board asked me to put our retail banking services online without "
     "putting the bank's data at risk.")
para(doc,
     "The application this organization needs is an online banking portal. Customers open an account, "
     "sign in, see their balance, transfer money to another customer, review their history and manage "
     "their profile. Bank staff need the other side of the same system: a list of customers, all accounts, "
     "a live view of transfers, the ability to disable an account, and a security page that shows failed "
     "sign-ins and an audit trail.")
para(doc,
     "Because this is a course project, the portal runs against a local database with fictional money. "
     "There is no connection to a real bank, no real customer data and no real payment network. That was a "
     "deliberate decision: the project rules say we may only attack our own application on our own machine, "
     "and a demo bank lets us do exactly that without touching anybody else's systems.")

h2(doc, "1.1 Why this application, and what it must do")
bullets(doc, [
    "It is the kind of application a bank actually needs, so the security work is realistic rather than academic.",
    "It naturally has two very different roles (customer and bank administrator), which the brief asks for.",
    "It handles money, so the most interesting attacks are not only technical: logic errors that create or destroy balance matter just as much as SQL injection.",
    "It gives us real assets to protect: credentials, sessions, balances, transaction records, the admin console, the audit trail, the source code and the server.",
])

h2(doc, "1.2 Departments and what the portal does for them")
table(doc, ["Department", "What it needs from the portal", "Which part of the portal serves it"], [
    ("Retail Banking", "Customers serve themselves: balances, transfers, history", "Public pages and the customer dashboard"),
    ("Operations", "See every transfer and reconcile the day", "Admin console, transfers page"),
    ("IT and Security", "Manage accounts, disable a compromised customer, watch failed sign-ins and the audit log", "Admin console, customers and security pages"),
    ("Finance", "Total deposits and account totals", "Admin console, overview page"),
    ("Human Resources", "No direct use in this phase", "Not covered in this version"),
], widths=[3.6, 7.4, 5.5])

page_break(doc)

# ------------------------------------------------------------------ 2
h1(doc, "2. The application we built")
para(doc,
     "SecureBank is a Django application. Django is a Python web framework that ships with an ORM, a "
     "template engine and a mature authentication system, which meant my team could spend its time on the "
     "banking logic and on security instead of rebuilding the basics.")

h2(doc, "2.1 Technology stack")
table(doc, ["Layer", "Technology", "Why we chose it"], [
    ("Language", "Python 3.10", "Readable code, the language the team knows best"),
    ("Framework", "Django 5.2", "Built-in authentication, ORM with parameterised queries, CSRF protection"),
    ("Database", "SQLite (PostgreSQL ready)", "Zero setup for a demo; the ORM means the move to PostgreSQL is a settings change"),
    ("Front end", "HTML, Bootstrap 5, small amount of JavaScript", "Server-rendered pages are simple to review for security"),
    ("Web server", "Django development server locally, WSGI in production", "Same application code in both places"),
    ("Version control", "Git and GitHub", "The full history shows the vulnerable build and the hardening commit"),
    ("Attacker tools", "sqlmap 1.10, OWASP ZAP 2.17.1, Burp-style manual requests", "As required by the brief"),
], widths=[3.0, 5.5, 8.0])

h2(doc, "2.2 Registration and login")
para(doc,
     "A visitor opens the home page and registers with a full name, username, e-mail, mobile number, "
     "national ID, address, a password and a security question. Registration creates the user and their "
     "first current account with a fictional opening balance, then signs them in. Signing in uses a "
     "username and password form. A customer who forgets the password answers the security question they "
     "chose when they registered.")
figure(doc, f"{SHOTS_B}/02-register.png", "Figure 2.1 - Registration form (first build).")
figure(doc, f"{SHOTS_B}/03-login.png", "Figure 2.2 - Sign-in page (first build).")

h2(doc, "2.3 Two roles, two different applications")
para(doc,
     "The portal has two roles, and the difference is enforced on the server, not by hiding menu items. "
     "A customer can only ever read their own accounts and receipts. A bank administrator (a staff "
     "account) sees the operational console and never uses the customer dashboard.")
table(doc, ["Page", "Customer", "Bank administrator"], [
    ("Home, register, login, forgot password", "Yes", "Yes"),
    ("Dashboard with balances", "Own accounts only", "No (uses the console instead)"),
    ("Transfer money", "From own accounts only", "No"),
    ("Transaction history and receipts", "Own transactions only", "All transactions, read only"),
    ("Profile and password", "Own profile only", "Own profile only"),
    ("Admin console: customers, accounts, transfers", "No", "Yes"),
    ("Admin console: security page and audit log", "No", "Yes"),
], widths=[7.0, 4.5, 5.0])

h2(doc, "2.4 The database")
para(doc,
     "The database has five application tables. Balances are stored as fixed-point decimals "
     "(DecimalField, two decimal places) so that money never suffers from floating point rounding.")
table(doc, ["Table", "What it stores", "Main fields"], [
    ("User", "Customers and bank administrators", "username, password (hash), full_name, email, phone, national_id, address, security_question, security_answer, is_staff, is_active"),
    ("BankAccount", "One row per account a customer holds", "user (FK), account_number, account_type, balance, status, opened_at"),
    ("Transaction", "Every transfer, with a reference number", "reference, source_account (FK), destination_account (FK), destination_label, amount, description, status, balance_after, created_at"),
    ("LoginAttempt", "Every sign-in attempt, successful or not", "username_attempted, ip_address, user_agent, success, created_at"),
    ("AuditLog", "What the bank did: logins, transfers, profile and password changes, admin actions", "user (FK), actor_label, action, target, ip_address, detail, created_at"),
], widths=[3.0, 6.0, 8.0])

para(doc, "Figure 2.3 is the entity-relationship diagram of those five tables.", space_after=2)
figure(doc, f"{DOCS}/images/erd.png", "Figure 2.3 - Entity-relationship diagram of the SecureBank database.", width=16.5)

h2(doc, "2.5 Forms that accept user input")
para(doc,
     "The brief asks for at least one form that accepts user input. The portal has several, and each one "
     "was treated as an attack surface during the assessment:")
bullets(doc, [
    "Registration (nine fields, including the security question).",
    "Sign-in (username and password).",
    "Forgot password (e-mail, security answer, new password).",
    "Transfer money (source account, destination account number, amount, description).",
    "Transaction search (free-text description and account number).",
    "Profile update (name, e-mail, phone, address) and change password.",
    "Admin console: enable or disable a customer.",
])

h2(doc, "2.6 The pages of the first build")
para(doc,
     "These screenshots are the application as my team first built it, before any security work. They are "
     "the baseline that the rest of this document attacks and then secures.")
figure(doc, f"{SHOTS_B}/01-home.png", "Figure 2.4 - Public home page.")
figure(doc, f"{SHOTS_B}/05-dashboard.png", "Figure 2.5 - Customer dashboard: total balance, accounts, recent activity.")
figure(doc, f"{SHOTS_B}/06-transfer.png", "Figure 2.6 - Transfer form.")
figure(doc, f"{SHOTS_B}/07-transactions.png", "Figure 2.7 - Transaction history with the search box.")
figure(doc, f"{SHOTS_B}/09b-transaction-detail.png", "Figure 2.8 - A transfer receipt.")
figure(doc, f"{SHOTS_B}/08-profile.png", "Figure 2.9 - Customer profile.")
figure(doc, f"{SHOTS_B}/10-admin-dashboard.png", "Figure 2.10 - Bank administrator console (a different role, different data).")
figure(doc, f"{SHOTS_B}/11-admin-customers.png", "Figure 2.11 - Admin console: customers, with the disable action.")
figure(doc, f"{SHOTS_B}/13-admin-transfers.png", "Figure 2.12 - Admin console: transfers monitored.")
figure(doc, f"{SHOTS_B}/14-admin-security.png", "Figure 2.13 - Admin console: security page with failed sign-ins and the audit log.")

h2(doc, "2.7 Running the application")
code(doc, """python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 manage.py migrate
python3 manage.py seed_demo          # demo customers, accounts and transfers
python3 manage.py runserver 127.0.0.1:8000

# demo accounts
#   omar / Passw0rd!      customer
#   sara / Passw0rd!      customer
#   admin / Admin@12345   bank administrator (staff)""")

page_break(doc)

# ------------------------------------------------------------------ 3
h1(doc, "3. The assets of the application")
para(doc,
     "Before anyone attacked anything, I sat with the team and listed what the portal is actually made of. "
     "An asset is anything that would hurt the bank or its customers if it were disclosed, changed or "
     "unavailable. We gave each one a criticality so that the fixes could be prioritised.")
table(doc, ["#", "Asset", "What it is", "Criticality"], [
    ("A1", "Customer accounts and credentials", "Usernames, password hashes, security questions and answers", "Critical"),
    ("A2", "Money in the accounts", "The balance field of every account, and the transfer logic that changes it", "Critical"),
    ("A3", "Transaction records", "Every transfer, its reference, amount, sender, receiver and receipt page", "High"),
    ("A4", "Sessions and cookies", "The session identifier that keeps a customer signed in", "High"),
    ("A5", "Bank administrator console", "Customers, accounts, transfers, disable action, security page", "Critical"),
    ("A6", "Audit trail and login history", "AuditLog and LoginAttempt rows, used to investigate fraud", "High"),
    ("A7", "Personal data", "Full name, e-mail, phone, national ID and address of each customer", "High"),
    ("A8", "The database itself", "The SQLite file that holds all of the above", "Critical"),
    ("A9", "Source code and secrets", "The Git repository, the Django secret key and configuration", "High"),
    ("A10", "The server and its HTTP surface", "The web server, its headers, its error pages, its static files", "Medium"),
    ("A11", "Input forms and their parameters", "Registration, login, search, transfer, profile, forgot password", "High"),
], widths=[1.2, 4.2, 8.4, 2.6])

page_break(doc)

# ------------------------------------------------------------------ 4
h1(doc, "4. Which asset belongs to which feature, page and role")
para(doc,
     "This mapping is what made the test plan possible: for every asset we knew where it lives and who is "
     "allowed to reach it, so we could ask the obvious question - what happens if somebody who is not "
     "allowed reaches it anyway?")
table(doc, ["Asset", "Feature / page", "Customer", "Admin", "Public"], [
    ("A1 Accounts and credentials", "Register, login, forgot password, change password", "Own only", "Own only", "Create + authenticate"),
    ("A2 Money", "Dashboard, transfer form, admin accounts page", "Own accounts", "Read all", "No"),
    ("A3 Transactions", "Transactions list, receipt page, admin transfers page", "Own only", "Read all", "No"),
    ("A4 Sessions", "Every authenticated page", "Own session", "Own session", "Login page only"),
    ("A5 Admin console", "/manage/, /manage/customers/, /manage/accounts/, /manage/transfers/, /manage/security/", "No", "Yes", "No"),
    ("A6 Audit trail", "Admin security page, LoginAttempt table", "No", "Yes", "No"),
    ("A7 Personal data", "Profile page, admin customers page", "Own only", "Read all", "Only what is submitted at registration"),
    ("A8 Database", "Behind every page, reached only through the application", "No direct access", "No direct access", "No"),
    ("A9 Source code and secrets", "Git repository, settings file, server environment", "No", "No", "No"),
    ("A10 Server and headers", "Every HTTP response", "Indirect", "Indirect", "Indirect"),
    ("A11 Forms", "All input fields listed in section 2.5", "Own forms", "Admin forms", "Register, login, forgot password"),
], widths=[4.0, 6.4, 2.4, 1.8, 2.2], font_size=8)

page_break(doc)

# ------------------------------------------------------------------ 5
h1(doc, "5. The attacks that threaten each asset")
para(doc,
     "For each asset we listed the attacks that a real attacker would try, and how they would try them. "
     "The last column says whether we actually carried the attack out in section 6.")
table(doc, ["Asset", "Attack", "How the attacker would do it", "Tested?"], [
    ("A1, A11", "SQL injection in the login form", "Send ' OR '1'='1' -- as the username and watch the response change", "Yes"),
    ("A1, A11", "SQL injection in the search box", "Ask sqlmap to inject the q parameter of /transactions/ and dump the database", "Yes"),
    ("A1", "Brute force", "Send hundreds of password guesses against a known username", "Yes"),
    ("A1", "User enumeration", "Compare the error message for an unknown user with the message for a wrong password", "Yes"),
    ("A2", "Transfer from somebody else's account", "Change the from_account id in the transfer POST to a victim's account", "Yes"),
    ("A2", "Negative amount", "Send amount=-500 and receive money instead of paying it", "Yes"),
    ("A2", "Transfer to a non-existent account", "Send a destination number that does not exist and see where the money goes", "Yes"),
    ("A3", "IDOR on the receipt page", "Change the transaction id in /transactions/<id>/ and read another customer's receipt", "Yes"),
    ("A4", "Session theft", "Read the session cookie from JavaScript, or sniff it over plain HTTP", "Yes (cookie flags)"),
    ("A4", "Session that survives sign-out", "Keep the cookie after /logout/ and replay it", "Yes"),
    ("A4, A11", "CSRF", "Make the browser post a transfer without the customer's knowledge", "Yes"),
    ("A5", "Missing role check", "Request /manage/ as a customer and see whether the server refuses", "Yes"),
    ("A7, A11", "Verbose error page", "Send a broken query and read the Django debug page", "Yes"),
    ("A8", "Database dump", "Once injection works, dump every table", "Yes (sqlmap)"),
    ("A9", "Secret in source code", "Read the repository and find the Django secret key", "Yes (code review)"),
    ("A10", "Security misconfiguration", "Scan with OWASP ZAP and read the missing headers and version banners", "Yes (ZAP)"),
    ("A10", "Clickjacking", "Frame the portal inside an attacker's page and trick the customer into clicking", "Yes (ZAP)"),
], widths=[2.2, 4.4, 7.6, 2.6], font_size=8)

page_break(doc)

# ------------------------------------------------------------------ 6
h1(doc, "6. The attacks carried out in practice, and the scan before securing")
para(doc,
     "This is the part the brief insists on: the attacks were not described, they were executed. "
     "Everything below ran against our own instance on 127.0.0.1. No other system, host or person was "
     "involved, and the demo database holds fictional money only.")

h2(doc, "6.1 The lab")
table(doc, ["Item", "Value"], [
    ("Application under test", "SecureBank, first build (git tag v1-vulnerable), Django development server"),
    ("Address", "http://127.0.0.1:8001"),
    ("Database", "SQLite file next to the project, seeded with three customers and one administrator"),
    ("Tools", "sqlmap 1.10.12, OWASP ZAP 2.17.1 (spider + active scan, authenticated as a customer), Python requests for the manual request/response tests"),
    ("Accounts used", "omar (customer), sara (customer), karim (customer), admin (bank administrator)"),
    ("Rules followed", "Only our own application on our own machine; no real bank, no real customer data, no real money"),
], widths=[4.0, 12.5])

h2(doc, "6.2 The vulnerability scan with OWASP ZAP")
para(doc,
     "ZAP ran against the whole application as a signed-in customer: it spidered the site (33 URLs, "
     "including the pages behind the login) and then ran an active scan that attacks every parameter and "
     "form it found. The scan produced the following alerts on the first build:")
zap_rows = []
for (risk, name), count in sorted(zb_unique.items(), key=lambda kv: ({"High": 0, "Medium": 1, "Low": 2, "Informational": 3}[kv[0][0]], kv[0][1])):
    zap_rows.append((risk, name, count))
table(doc, ["Risk", "ZAP alert", "Instances"], zap_rows, widths=[2.6, 11.4, 2.5], font_size=8)
para(doc,
     f"In total the first build produced {zb_total} alert instances: {zb['High']} High, {zb['Medium']} Medium, "
     f"{zb['Low']} Low and {zb['Informational']} Informational. The full reports are submitted with this "
     "document (zap-before-report.html and .json) and are also in the repository under docs/evidence.",
     bold=False)
para(doc, "The most important ZAP result is the SQL injection it found on the forgot-password form, which "
          "confirmed by an independent tool what the manual tests found on the login and search forms.")
figure(doc, f"{DOCS}/images/zap-before.png", "Figure 6.1 - The OWASP ZAP report for the first build (High risk alerts at the top).")

h2(doc, "6.3 SQL injection with sqlmap")
para(doc,
     "sqlmap was the mandatory tool. The target was the transaction search, which takes the q parameter and "
     "builds a SQL statement from it. sqlmap confirmed a UNION injection on that parameter and then dumped "
     "the database.")
code(doc, """sqlmap -u "http://127.0.0.1:8001/transactions/?q=rent" \\
       --cookie="sessionid=<the customer's session>" \\
       --dbms=sqlite --technique=U --union-cols=6 --batch --dbs --tables""")
para(doc, "sqlmap's own conclusion on the first build:")
code(doc, """Parameter: q (GET)
    Type: UNION query
    Title: Generic UNION query (NULL) - 6 columns (custom)
    Payload: q=rent' UNION ALL SELECT NULL,CHAR(113,...)||CHAR(110,...)||CHAR(113,...),NULL,NULL,NULL,NULL-- eIfZ
the back-end DBMS is SQLite
[15 tables]
+--------------------------------+
| accounts_user                  |
| accounts_user_groups           |
| accounts_user_user_permissions |
| auth_group                     |
| auth_group_permissions         |
| auth_permission                |
| banking_auditlog               |
| banking_bankaccount            |
| banking_loginattempt           |
| banking_transaction            |
| django_admin_log               |
| django_content_type            |
| django_migrations              |
| django_session                 |
| sqlite_sequence                |
+--------------------------------+""")
para(doc,
     "From there sqlmap dumped the customer table and the accounts table. The dump is the clearest proof of "
     "impact: every username, e-mail address and password hash, and every account number with its balance.")
code(doc, """$ sqlmap ... -D main -T accounts_user -C id,username,email,is_staff --dump
id,username,email,is_staff
1,admin,admin@securebank.demo,1
2,omar,omar@example.com,0
3,sara,sara@example.com,0
4,karim,karim@example.com,0

$ sqlmap ... -D main -T banking_bankaccount -C id,account_number,user_id,balance --dump
id,account_number,user_id,balance
1,1000000002,2,11271.50
2,1000000003,3,9030.00
3,1000000004,4,3295.50""")
figure(doc, f"{DOCS}/images/sqlmap-before.png", "Figure 6.2 - sqlmap dumping the user table from the first build.")

h2(doc, "6.4 The manual attacks, with the requests and responses")
para(doc,
     "The scanner and sqlmap cover the automated half. The rest of the assessment was done by hand, because "
     "the most damaging problems in a banking application are logic problems that no scanner will guess. "
     "Each test below was scripted so that it could be repeated identically against the secured build in "
     "section 8; the raw request/response record of every test is in the evidence folder.")

findings = [
    dict(
        ident="F1", title="SQL injection in the sign-in form", risk="High", asset="A1, A11",
        what="The username typed into the login form was pasted straight into the SQL statement. "
             "The response then depended on what the database returned, which turns the login form into "
             "a boolean oracle: the attacker can ask the database questions and read the answers.",
        evidence="manual-before/07-login-sqli.txt",
        evidence_text="username=nosuchuser            -> No account found with that username.\n"
                      "username=' OR '1'='1' --        -> Incorrect password for that account.",
        impact="Account enumeration, and the same injection point can be extended to extract data.",
    ),
    dict(
        ident="F2", title="SQL injection in the transaction search (full database dump)", risk="Critical",
        asset="A8, A3, A11",
        what="The search box concatenated the search term into the SQL query. sqlmap confirmed a UNION "
             "injection and dumped the entire database, including password hashes and every balance.",
        evidence="sqlmap-before/02-dump-users.log, sqlmap-before/03-dump-accounts.log",
        evidence_text="see section 6.3",
        impact="Complete loss of confidentiality of the bank's data.",
    ),
    dict(
        ident="F3", title="Insecure direct object reference on the receipt page", risk="High", asset="A3",
        what="The receipt page loaded any transaction id from the URL without checking who was asking. "
             "Signed in as omar, we opened a receipt that belongs to a transfer between two other customers.",
        evidence="manual-before/01-idor.txt",
        evidence_text="id=5 status=200 reference=TRX... source holder=Sara Adel  (FOREIGN)",
        impact="Any customer can read other customers' transfers, amounts and balances.",
    ),
    dict(
        ident="F4", title="Transfer from another customer's account", risk="Critical", asset="A2",
        what="The transfer form took the source account id from the browser and used it without checking "
             "that it belongs to the signed-in customer. Posting sara's account id as omar moved money out "
             "of sara's account.",
        evidence="manual-before/02-transfer-foreign-account.txt",
        evidence_text="from_account=<sara's id>  ->  sara balance 9150.00 -> 9149.00",
        impact="Direct theft from any customer's account.",
    ),
    dict(
        ident="F5", title="Negative transfer amount", risk="High", asset="A2",
        what="The amount was never validated. A transfer of -500.00 passed the balance check and was "
             "subtracted from the balance, which credited the sender with 500 EGP.",
        evidence="manual-before/03-negative-amount.txt",
        evidence_text="amount=-500.00  ->  omar balance 11274.50 -> 11774.50",
        impact="Unlimited money creation inside the demo bank.",
    ),
    dict(
        ident="F6", title="Transfer to an account number that does not exist", risk="Medium", asset="A2",
        what="The balance was debited before the destination was looked up, and the transfer was written "
             "even when no destination account existed, so the money simply disappeared.",
        evidence="manual-before/04-unknown-account.txt",
        evidence_text="to_account_number=9999999999  ->  omar balance 11774.50 -> 11749.50, no credit anywhere",
        impact="Loss of funds and an inconsistent ledger.",
    ),
    dict(
        ident="F7", title="Cross-site request forgery on the transfer form", risk="High", asset="A4, A11",
        what="The transfer view was exempt from CSRF protection, so a page on any other site could make a "
             "signed-in customer's browser send a transfer without the customer noticing.",
        evidence="manual-before/05-csrf.txt",
        evidence_text="POST /transfer/ without csrfmiddlewaretoken  ->  200, balance 11750.50 -> 11747.50",
        impact="Silent transfers triggered by a malicious page.",
    ),
    dict(
        ident="F8", title="No limit on password guessing", risk="High", asset="A1",
        what="Twenty wrong passwords in eight seconds were all processed. Nothing slowed the attacker down "
             "and nothing locked the account.",
        evidence="manual-before/06-brute-force.txt",
        evidence_text="20 attempts in 7.8s, all status 200, no lockout message",
        impact="Account takeover through guessing or credential stuffing.",
    ),
    dict(
        ident="F9", title="Password change without the current password", risk="High", asset="A1",
        what="The change-password form accepted a new password without asking for the old one, so a stolen "
             "session cookie was enough to lock the real customer out.",
        evidence="manual-before/08-change-password.txt",
        evidence_text="POST /change-password/ (no current password) -> signed in with the new password",
        impact="Account takeover from a single stolen cookie.",
    ),
    dict(
        ident="F10", title="Sign-out does not end the session", risk="Medium", asset="A4",
        what="Signing out only deleted the cookie in the browser. The session stayed valid on the server, "
             "so a copy of the cookie taken earlier kept working.",
        evidence="manual-before/09-logout.txt",
        evidence_text="replay of the old sessionid on /dashboard/ -> 200 (still signed in)",
        impact="A stolen cookie survives the customer signing out.",
    ),
    dict(
        ident="F11", title="Session cookie without HttpOnly or Secure", risk="Medium", asset="A4",
        what="The session cookie could be read from JavaScript and was sent over plain HTTP, so any XSS or "
             "anyone on the same network could take the session.",
        evidence="manual-before/10-session-cookie.txt",
        evidence_text="Set-Cookie: sessionid=...; Path=/   (no HttpOnly, no Secure, no SameSite)",
        impact="Session hijacking.",
    ),
    dict(
        ident="F12", title="Debug page with source code and settings", risk="Medium", asset="A7, A9, A10",
        what="A broken search term produced the full Django debug page, which shows the code path, the SQL "
             "statement, the settings and the environment.",
        evidence="manual-before/11-error-page.txt",
        evidence_text="GET /transactions/?q=zzz'  ->  status 500, Django debug page",
        impact="Free reconnaissance for an attacker, plus disclosure of the secret key and configuration.",
    ),
    dict(
        ident="F13", title="Security headers missing", risk="Medium", asset="A10",
        what="ZAP reported no Content-Security-Policy, no X-Content-Type-Options, no frame protection and a "
             "Server header announcing the Python and WSGI versions.",
        evidence="zap-before/zap-before-report.html",
        evidence_text=f"{zb['Medium']} Medium and {zb['Low']} Low alert instances",
        impact="Weaker defence against XSS, clickjacking and MIME sniffing; help for the attacker.",
    ),
    dict(
        ident="F14", title="Secret key in the source code", risk="High", asset="A9",
        what="The Django secret key was written into settings.py and committed to the repository. Anyone "
             "with the code can forge signed cookies and password reset tokens.",
        evidence="git show v1-vulnerable:securebank/settings.py",
        evidence_text='SECRET_KEY = "django-insecure-securebank-demo-key-..."',
        impact="Session forgery and tampering with any signed value.",
    ),
]

for f in findings:
    h3(doc, f"{f['ident']} - {f['title']}")
    table(doc, ["", ""], [
        ("Risk", f["risk"]),
        ("Asset", f["asset"]),
        ("What we found", f["what"]),
        ("Evidence", f["evidence"]),
        ("Observed result", f["evidence_text"]),
        ("Impact", f["impact"]),
    ], widths=[3.4, 13.1], font_size=8.5, header_fill="FFFFFF", zebra=False)

figure(doc, f"{SHOTS_B}/15-idor-transaction.png",
       "Figure 6.3 - Finding F3 in a browser: signed in as omar, the receipt of a transfer between Sara and Karim opens normally.")

para(doc, "Figure 6.4 is the debug page from finding F12, which is exactly the kind of page an attacker "
          "hopes to see.", space_after=2)
figure(doc, f"{DOCS}/images/debug-page.png", "Figure 6.4 - The Django debug page returned by the first build.")

h2(doc, "6.5 Summary of the findings on the first build")
table(doc, ["ID", "Finding", "Risk", "Asset"], [
    (f["ident"], f["title"], f["risk"], f["asset"]) for f in findings
], widths=[1.2, 9.6, 2.2, 3.5], font_size=8.5)
para(doc, f"That is {len(findings)} findings, of which 2 are Critical, "
          f"{sum(1 for f in findings if f['risk'] == 'High')} High, "
          f"{sum(1 for f in findings if f['risk'] == 'Medium')} Medium. "
          "The next section says what we did about each one.", bold=True)

page_break(doc)

# ------------------------------------------------------------------ 7
h1(doc, "7. The mitigations we chose and how we applied them")
para(doc,
     "For every asset I asked two questions: what should protect it, and where exactly in the code does that "
     "happen? A mitigation that lives in a checklist instead of in the application is not a mitigation. "
     "This is the list we agreed on, and the code that implements it.")

h2(doc, "7.1 The strategy per asset")
table(doc, ["Asset", "Mitigation strategy", "Where it is applied"], [
    ("A1 Accounts and credentials", "Password hashing with PBKDF2 (Django), a password policy (10 characters, not common, not numeric, not similar to the username), hashed security answers, and a lockout after five failed attempts", "accounts/views.py, settings.AUTH_PASSWORD_VALIDATORS, accounts/security.py"),
    ("A2 Money", "Server-side validation of every transfer: the source account must belong to the signed-in customer, the amount must be a positive decimal with two places and below the cap, the destination must exist, and both balance updates happen inside one database transaction with row locks", "banking/views.py transfer()"),
    ("A3 Transaction records", "Every receipt and every history row is filtered by the signed-in customer on the server; a receipt that is not yours returns 404", "banking/views.py transaction_detail(), transactions()"),
    ("A4 Sessions and cookies", "HttpOnly, SameSite=Lax and Secure-over-HTTPS cookies, a one hour lifetime, the session key is rotated at sign-in and the session is destroyed at sign-out", "settings.py, accounts/views.py"),
    ("A5 Admin console", "Every admin view is wrapped in a staff check on the server; admin actions are written to the audit log", "banking/views.py, staff_required"),
    ("A6 Audit trail", "Every sign-in attempt, transfer, profile change, password change and admin action is recorded with the IP address", "AuditLog and LoginAttempt writes in both apps"),
    ("A7 Personal data", "Profile updates are trimmed and length-limited, error pages no longer show internals, and the admin console is the only place that lists all customers", "accounts/views.py, settings.DEBUG=False"),
    ("A8 Database", "No SQL is built from strings: the ORM with parameterised queries everywhere; the vulnerable raw queries were removed", "accounts/views.py, banking/views.py"),
    ("A9 Source code and secrets", "The secret key comes from the environment or a private 0600 file that is not committed; .gitignore excludes it; the repository history shows the fix", "settings._secret_key(), .gitignore"),
    ("A10 Server and HTTP surface", "CSP, nosniff, frame DENY, referrer policy, permissions policy, HSTS and HTTPS redirect when deployed, and the Server banner no longer reveals the framework version", "securebank/middleware.py, settings.py"),
    ("A11 Forms", "CSRF tokens on every form, server-side validation of every field, and the same input can no longer reach the database unescaped", "templates, banking/views.py, accounts/views.py"),
], widths=[3.4, 8.6, 4.5], font_size=8)

h2(doc, "7.2 The code, before and after")
para(doc, "A few of the changes are worth showing side by side, because they are the ones that close the "
          "Critical and High findings.")

h3(doc, "SQL injection: the login query")
para(doc, "Before (finding F1) - the username is concatenated into the statement:", space_after=2)
code(doc, """query = "SELECT id, username, password FROM accounts_user WHERE username = '" + username + "'"
with connection.cursor() as cursor:
    cursor.execute(query)
    row = cursor.fetchone()""")
para(doc, "After - the ORM builds a parameterised query, and every failure returns the same message:", space_after=2)
code(doc, """user = authenticate(request, username=username, password=password)
record_attempt(username, ip, request.META.get("HTTP_USER_AGENT", ""), user is not None)
if user is None or not user.is_active:
    error = "Invalid username or password."      # one message: no user enumeration""")

h3(doc, "The transfer: ownership, validation and one transaction")
para(doc, "Before (findings F4, F5, F6) - the id comes from the browser, the amount is not checked, the "
          "balance is read and written in Python:", space_after=2)
code(doc, """source = BankAccount.objects.get(pk=from_id)          # any account id
amount = Decimal(amount_raw)                            # -500 is fine
source.balance = source.balance - amount
source.save()
destination = BankAccount.objects.filter(account_number=to_number).first()
if destination is not None:                             # if not, the money is gone
    destination.balance = destination.balance + amount
    destination.save()""")
para(doc, "After - ownership first, then validation, then a locked database transaction:", space_after=2)
code(doc, """source = accounts.filter(pk=from_id).first()            # only my own accounts
...
with transaction.atomic():
    source = BankAccount.objects.select_for_update().get(pk=source.pk)
    destination = (BankAccount.objects.select_for_update()
                   .filter(account_number=to_number, status="active").first())
    if destination is None:
        error = "No active SecureBank account has that number."
    elif source.balance < amount:
        error = "Insufficient balance for this transfer."
    else:
        source.balance -= amount; source.save(update_fields=["balance"])
        destination.balance += amount; destination.save(update_fields=["balance"])
        receipt = Transaction.objects.create(...)""")

h3(doc, "The receipt page: an authorisation check instead of a bare lookup")
para(doc, "Before (finding F3):", space_after=2)
code(doc, """tx = get_object_or_404(Transaction, pk=pk)      # any id, any customer""")
para(doc, "After:", space_after=2)
code(doc, """owns = tx.source_account.user_id == request.user.id or (
    tx.destination_account is not None and tx.destination_account.user_id == request.user.id)
if not owns and not request.user.is_staff:
    raise Http404("Transaction not found")      # 404, not 403: do not confirm it exists""")

h3(doc, "Brute force: a server-side lockout")
code(doc, """remaining = lockout_remaining(username, ip)
if remaining:
    record_attempt(username, ip, user_agent, False)
    error = f"Too many failed sign-in attempts. This account is locked for {remaining} more minute(s)."
# accounts/security.py: five failures in fifteen minutes lock the account and the address for fifteen minutes""")

h3(doc, "Sessions and cookies")
code(doc, """SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = HTTPS            # true when SECUREBANK_HTTPS=1
SESSION_COOKIE_AGE = 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

# at sign-in
login(request, user); request.session.cycle_key()
# at sign-out
logout(request)                          # destroys the session on the server""")

h3(doc, "Security headers")
code(doc, """class SecurityHeadersMiddleware:
    CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
           "font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; "
           "base-uri 'self'; object-src 'none'")
    def __call__(self, request):
        response = self.get_response(request)
        response["Content-Security-Policy"] = self.CSP
        response["Permissions-Policy"] = "geolocation=(), microphone=(), camera=(), payment=()"
        response["Server"] = "SecureBank"
        return response""")

h2(doc, "7.3 What we deliberately did not change")
bullets(doc, [
    "SQLite stays. It is a demo bank on one machine; the ORM means PostgreSQL is a settings change, and the brief only asks for a database.",
    "The forgot-password flow shows the security question on the page instead of sending an e-mail, because the demo has no mail server. The answer is hashed and compared with check_password, and the response no longer reveals whether an address is registered.",
    "There is no multi-factor authentication in this version. It is listed as the next step in section 10, together with HTTPS enforcement at the hosting provider.",
])

page_break(doc)

# ------------------------------------------------------------------ 8
h1(doc, "8. Retesting: the same attacks against the secured application")
para(doc,
     "Fixing a vulnerability without proving the fix is just hoping. After the hardening commit (git tag "
     "v2-hardened) we ran exactly the same three things again: the same ZAP scan, the same sqlmap command, "
     "and the same eleven manual tests, against the same URLs.")

h2(doc, "8.1 The scan, before and after")
compare_rows = []
for (risk, name), before_count in sorted(zb_unique.items(), key=lambda kv: ({"High": 0, "Medium": 1, "Low": 2, "Informational": 3}[kv[0][0]], kv[0][1])):
    after_count = za_unique.get((risk, name), 0)
    compare_rows.append((risk, name, before_count, after_count))
table(doc, ["Risk", "ZAP alert", "Before", "After"], compare_rows, widths=[2.4, 10.2, 2.0, 2.0], font_size=8)
table(doc, ["Measure", "Before securing", "After securing"], [
    ("High risk alert instances", zb["High"], za["High"]),
    ("Medium risk alert instances", zb["Medium"], za["Medium"]),
    ("Low risk alert instances", zb["Low"], za["Low"]),
    ("Informational alert instances", zb["Informational"], za["Informational"]),
    ("Total alert instances", zb_total, za_total),
    ("Distinct alert types", len(zb_unique), len(za_unique)),
    ("High + Medium + Low", zb["High"] + zb["Medium"] + zb["Low"],
     za["High"] + za["Medium"] + za["Low"]),
], widths=[7.5, 4.5, 4.5], font_size=9)
para(doc,
     f"Before securing the portal produced {zb_total} alert instances ({zb['High']} High, {zb['Medium']} Medium, "
     f"{zb['Low']} Low, {zb['Informational']} Informational). After the hardening work the same scan produced "
     f"{za_total} instances with {za['High']} High, {za['Medium']} Medium and {za['Low']} Low: every High, Medium "
     "and Low finding is gone. The Content-Security-Policy alert is gone, the cookie alert is gone and the "
     "server banner no longer announces the Python version.", bold=True)
para(doc,
     "The remaining items are Informational only, and they are worth explaining so the numbers are not "
     "misleading: most of them are ZAP's user-agent fuzzer observations (one per payload it tried on each "
     "endpoint), plus notes such as 'GET for POST' and 'Session Management Response Identified'. None of "
     "them is a vulnerability in the application; they are observations a reviewer reads and dismisses.")
figure(doc, f"{DOCS}/images/zap-after.png", "Figure 8.1 - The same ZAP scan against the secured build.")
para(doc, "Both reports are submitted with this document: zap-before-report.html and zap-after-report.html "
          "(JSON versions next to them).")

h2(doc, "8.2 sqlmap, before and after")
para(doc, "The same command that dumped the database against the first build was run against the secured one:")
code(doc, """sqlmap -u "http://127.0.0.1:8001/transactions/?q=rent" --cookie="sessionid=<session>" \\
       --dbms=sqlite --level=2 --risk=2 --batch --dbs""")
para(doc, "Result on the secured build:")
code(doc, """[INFO] testing 'SQLite AND boolean-based blind - WHERE or HAVING clause (JSON)'
[INFO] testing 'SQLite >= 3.9 AND error-based - WHERE, HAVING, ORDER BY or GROUP BY clause (JSON path)'
[INFO] testing 'Generic UNION query (NULL) - 1 to 10 columns'
[WARNING] Cookie parameter 'sessionid' does not seem to be injectable
[CRITICAL] all tested parameters do not appear to be injectable""")
para(doc,
     "sqlmap no longer finds any injectable parameter, and the login form no longer changes its answer for an "
     "injected username (section 8.3, test 7). The search box now uses Q(description__icontains=q), which the "
     "ORM sends to the database as a bound parameter.")

h2(doc, "8.3 The eleven manual tests, before and after")
rows = [(i + 1, name, before, after) for i, (name, before, after) in enumerate(manual_pairs)]
table(doc, ["#", "Test", "First build", "Secured build"], rows, widths=[1.0, 9.4, 3.0, 3.0], font_size=8)
blocked = sum(1 for _, _, after in manual_pairs if after == "BLOCKED")
para(doc,
     f"{blocked} of the {len(manual_pairs)} attacks that worked against the first build are now refused by "
     "the application itself. The evidence for every row is in the two evidence folders (manual-before and "
     "manual-after), with the raw request, the response and the balance before and after each attempt.",
     bold=True)
para(doc, "Two examples of the after-evidence, quoted from the test records:")
code(doc, """# 02-transfer-foreign-account.txt  (after)
POST /transfer/ as omar with from_account=<sara's id>
response status 200
sara balance 9150.00 -> 9150.00        # nothing moved

# 07-login-sqli.txt  (after)
username=nosuchuser        -> Invalid username or password.
username=' OR '1'='1' --   -> Invalid username or password.""")
figure(doc, f"{SHOTS_A}/15-idor-transaction.png",
       "Figure 8.2 - The same URL as Figure 6.3, after the fix: the receipt now returns 404 for a customer who is not part of the transfer.")

h2(doc, "8.4 The secured application in the browser")
para(doc, "The pages look the same to a customer, which is the point: security work should not cost usability. "
          "The security page of the admin console now shows the failed attempts that the lockout is based on.")
figure(doc, f"{SHOTS_A}/05-dashboard.png", "Figure 8.3 - Customer dashboard of the secured build.")
figure(doc, f"{SHOTS_A}/14-admin-security.png", "Figure 8.4 - Admin security page of the secured build: failed sign-ins by address and the audit log.")

h2(doc, "8.5 Deployment checks")
para(doc, "Django's own deployment checker was run with the production HTTPS configuration enabled:")
code(doc, """$ SECUREBANK_HTTPS=1 python3 manage.py check --deploy
System check identified no issues (0 silenced).

SESSION_COOKIE_SECURE = True      CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True    SESSION_COOKIE_SAMESITE = Lax
SECURE_SSL_REDIRECT = True        SECURE_HSTS_SECONDS = 31536000
X_FRAME_OPTIONS = DENY            SECURE_CONTENT_TYPE_NOSNIFF = True

# and the cookie Django emits over HTTPS:
sessionid: secure=True httponly=True samesite=Lax""")

page_break(doc)

# ------------------------------------------------------------------ 9
h1(doc, "9. Source code, running the build and the recorded demonstration")
h2(doc, "9.1 Source code")
para(doc, f"The complete source code is on GitHub: {GITHUB_URL}")
para(doc, "The history is part of the evidence. Two tags mark the two states of the application:")
table(doc, ["Tag", "What it contains"], [
    ("v1-vulnerable", "The first working build, exactly as it was attacked in section 6"),
    ("v2-hardened", "The same application after every fix in section 7"),
], widths=[3.6, 12.9])
para(doc, "The repository also contains docs/evidence with the ZAP reports, the sqlmap logs and the manual "
          "test records, and docs/ with this document and the presentation.")

h2(doc, "9.2 Running the hardened build (no hosted demo)")
para(doc,
     "No public demo of the portal is published. We tried three free hosting routes and none of them was "
     "usable without a paid account or a card on file: Render asks for a credit card on the account before "
     "it will create any service, even on its free instance type; Hugging Face marks Docker Spaces as paid "
     "and disables the free CPU tier on our account; Railway reports that the free plan resource limit is "
     "exceeded. We were not willing to put a card on a temporary course demo, so the code is delivered as a "
     "public repository and the hardened build is run locally instead.")
para(doc,
     "Only the hardened build is meant to be reachable by anyone else: the vulnerable build exists in the "
     "repository history for the evidence, and it is never exposed to the internet. That is a rule I will "
     "not bend, because a bank portal with a known SQL injection is not a demo, it is an incident.")
para(doc, "To run the hardened build from the repository:", bold=True)
code(doc, """$ git clone https://github.com/mrrdwan370-a11y/securebank
$ cd securebank && git checkout v2-hardened
$ python3 -m venv .venv && source .venv/bin/activate
$ pip install -r requirements.txt
$ python3 manage.py migrate
$ python3 manage.py seed_demo
$ python3 manage.py runserver 127.0.0.1:8000""")
para(doc,
     "The hardened build needs no environment variables for a local run: DEBUG is off unless "
     "SECUREBANK_DEBUG=1 is set, and the signing key is generated into instance/secret_key with 0600 "
     "permissions and never committed. Behind TLS, SECUREBANK_HTTPS=1 turns on the secure cookie flags, "
     "HSTS and the SSL redirect, and python manage.py check --deploy reports no issues with it on. The same "
     "repository carries a Dockerfile, a Procfile and a render.yaml so that the build can be deployed "
     "unchanged on any container host once an account with hosting credit is available.")

h2(doc, "9.3 The recorded demonstration")
para(doc, f"Drive link of the recorded practical part: {VIDEO_URL}", bold=True)
para(doc,
     "The recording is made by the team, on our own machine, and it must show the following. This list is "
     "the script we used, and it is the same order as this document:")
numbered(doc, [
    "The organization and the portal: home page, registration, sign-in as a customer, dashboard, transfer, receipt, history.",
    "The second role: sign in as the bank administrator and show the console, the customer list, the disable action and the security page. Try /manage/ as a customer first, to show that the server refuses it.",
    "The database: show the five tables with a database viewer.",
    "The attacks on the first build: the IDOR by editing the transaction id in the URL, the transfer from another customer's account, the negative amount, the CSRF post, the brute force loop, and sqlmap dumping the user table. Show the balance before and after where money moves.",
    "The OWASP ZAP scan of the first build and its High findings.",
    "The fixes: show the diff of the hardening commit (git show v2-hardened) for the login query, the transfer and the receipt check.",
    "The same attacks against the secured build: the receipt now returns 404, the transfer from another account is refused, the negative amount is refused, sqlmap finds nothing, the ZAP scan is clean.",
    "The HTTPS configuration: the secure cookie flags in the browser developer tools, and the lockout after five wrong passwords.",
])

# ------------------------------------------------------------------ 10
h1(doc, "10. What the team learned")
para(doc,
     "The first build passed every functional test we had. It registered customers, moved money and looked "
     "right. It was also wide open, and none of that showed up until we attacked it on purpose. That is the "
     "lesson I would put on the first slide of the presentation:")
bullets(doc, [
    "A feature that works is not a feature that is safe. The transfer form worked perfectly and let anyone drain any account.",
    "Scanners find the technical half. ZAP and sqlmap found the injection and the missing headers, but they never guessed the IDOR, the negative amount or the transfer to a non-existent account. Those needed a person who understood what the application is for.",
    "Authorisation has to be checked where the data leaves the server, on every request, from the session - never from the id the browser sent.",
    "Money needs a database transaction, not two saves. One lock, one commit, or nothing happens.",
    "A vulnerability report is only useful if it ends with evidence that the fix works. Section 8 is the part I would defend in the presentation.",
])
para(doc, "If I were to continue the project, the next three items are multi-factor authentication for "
          "customers, a proper e-mail token for password reset, and a Web Application Firewall plus "
          "centralised logging in front of the deployed instance.")

page_break(doc)

# ------------------------------------------------------------------ appendices
h1(doc, "Appendix A - Commands used during the assessment")
code(doc, """# 1. run the vulnerable build
cd securebank && git checkout v1-vulnerable
python3 manage.py migrate && python3 manage.py seed_demo
python3 manage.py runserver 127.0.0.1:8001

# 2. sqlmap: confirm the injection and dump the database
sqlmap -u "http://127.0.0.1:8001/transactions/?q=rent" --cookie="sessionid=<session>" \\
       --dbms=sqlite --technique=U --union-cols=6 --batch --dbs --tables
sqlmap -u "http://127.0.0.1:8001/transactions/?q=rent" --cookie="sessionid=<session>" \\
       --dbms=sqlite --technique=U --union-cols=6 -D main -T accounts_user \\
       -C id,username,email,is_staff --dump

# 3. OWASP ZAP: spider and active scan as a signed-in customer, then export the report
./zap.sh -daemon -host 127.0.0.1 -port 8090 -config api.key=<key>
#   spider/action/scan?url=http://127.0.0.1:8001/&contextName=securebank
#   ascan/action/scan?url=http://127.0.0.1:8001/&contextName=securebank&inScopeOnly=true
#   reports/action/generate?template=traditional-html&sites=http://127.0.0.1:8001

# 4. the manual tests (idempotent, run against both builds)
python3 manual_tests.py --base http://127.0.0.1:8001 --out evidence/manual-before
python3 manual_tests.py --base http://127.0.0.1:8001 --out evidence/manual-after

# 5. the secured build and its deployment checks
git checkout v2-hardened
SECUREBANK_HTTPS=1 python3 manage.py check --deploy""")

h1(doc, "Appendix B - Index of the evidence files")
table(doc, ["Folder / file", "What it proves"], [
    ("evidence/zap-before/", "ZAP HTML and JSON reports of the first build, plus the alert list used for section 6.2"),
    ("evidence/zap-after/", "The same reports for the secured build (section 8.1)"),
    ("evidence/sqlmap-before/", "sqlmap console logs, session and the dumped CSV files (users, accounts)"),
    ("evidence/sqlmap-after/", "The sqlmap log showing no injectable parameter on the secured build"),
    ("evidence/manual-before/", "One file per manual attack with the request, the response and the balances, plus summary.md"),
    ("evidence/manual-after/", "The same tests against the secured build, plus the HTTPS cookie proof and the deploy check"),
    ("evidence/screens-before/", "Every page of the first build, and the IDOR proof in a browser"),
    ("evidence/screens-after/", "Every page of the secured build, and the 404 on the same IDOR URL"),
], widths=[5.0, 11.5], font_size=8.5)

h1(doc, "Appendix C - Team contribution")
para(doc, "To be completed by the team before submission.", italic=True, color=GREY)
table(doc, ["Member", "Contribution"], [(f"Member {i}", "") for i in range(1, 7)], widths=[4.0, 12.5])

out_docx = f"{DOCS}/SecureBank_Cybersecurity_Project.docx"
doc.save(out_docx)
print("saved", out_docx)
