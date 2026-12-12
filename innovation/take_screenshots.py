# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: full-page screenshots of every page at 1440 px wide with headless Chrome (Playwright). The app must already run:
#   TKM_DB_PASSWORD=... .venv/bin/streamlit run app.py --server.headless true --server.port 8599
# Run: .venv/bin/python take_screenshots.py screenshots [names...]   Writes use the app's Rehearsal toggles, so nothing is kept.
import sys, time
from playwright.sync_api import sync_playwright
BASE = "http://localhost:8599"
OUT = sys.argv[1] if len(sys.argv) > 1 else "screenshots"
only = sys.argv[2:]

def settle(p, extra=2.5):
    p.wait_for_selector('[data-testid="stMain"]', timeout=30000)
    time.sleep(1.5)
    for _ in range(60):
        if p.locator('[data-testid="stStatusWidget"]').count() == 0 or not p.locator('[data-testid="stStatusWidget"]').first.is_visible():
            break
        time.sleep(0.5)
    time.sleep(extra)
    for _ in range(40):
        if p.evaluate("() => Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)"): break
        time.sleep(0.5)

def shot(p, name):
    h = p.evaluate("""() => { let h = 900; for (const el of document.querySelectorAll('[data-testid="stMain"], [data-testid="stMainBlockContainer"], .block-container, [data-testid="stAppViewContainer"]')) { h = Math.max(h, el.scrollHeight); } return h + 40; }""")
    p.set_viewport_size({"width": 1440, "height": int(h)})
    time.sleep(2.0)
    p.mouse.wheel(0, 3000); time.sleep(1); p.mouse.wheel(0, -3000)
    for _ in range(20):
        if p.evaluate("() => Array.from(document.images).every(i => i.complete && i.naturalWidth > 0 && i.getBoundingClientRect().height > 60)"): break
        time.sleep(0.5)
    time.sleep(1.5)
    p.screenshot(path=f"{OUT}/{name}.png", full_page=True)
    p.set_viewport_size({"width": 1440, "height": 900})
    print("saved", name, h)

def want(n): return not only or n in only

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    p = ctx.new_page()
    if want("page1_buyer"):
        p.goto(f"{BASE}/?vid=543620007"); settle(p, 4); shot(p, "page1_buyer")
    if want("page1b_buyer_empty"):
        p.goto(f"{BASE}/"); settle(p); shot(p, "page1b_buyer_empty")
    if want("page2_inspector"):
        p.goto(f"{BASE}/inspector"); settle(p); shot(p, "page2_inspector")
    if want("page2b_inspector_flagged"):
        p.goto(f"{BASE}/inspector"); settle(p)
        p.get_by_text("Presentation options").click(); time.sleep(0.5)
        p.get_by_text("Rehearsal: roll back").click(); time.sleep(0.3)
        p.get_by_role("button", name="Record inspection").click(); settle(p, 7); shot(p, "page2b_inspector_flagged")
    if want("page2c_inspector_denied"):
        p.goto(f"{BASE}/inspector"); settle(p)
        p.get_by_text("Presentation options").click(); time.sleep(0.5)
        p.get_by_text("Rehearsal: roll back").click(); time.sleep(0.3)
        p.get_by_text("Simulate a weekday").click(); time.sleep(0.3)
        p.get_by_role("button", name="Record inspection").click(); settle(p, 3); shot(p, "page2c_inspector_denied")
    if want("page3_compliance"):
        p.goto(f"{BASE}/compliance"); settle(p); shot(p, "page3_compliance")
    if want("page3b_compliance_decision"):
        p.goto(f"{BASE}/compliance"); settle(p)
        p.get_by_text("Presentation options").click(); time.sleep(0.5)
        p.get_by_text("Rehearsal: roll back each decision").click(); settle(p, 1)
        p.locator('.st-key-cmp_sel [data-baseweb="select"]').click(); time.sleep(0.6)
        p.get_by_role("option", name="Alert #79").click(); settle(p, 1.5)
        p.get_by_role("button", name="Confirm fraud").first.click(); settle(p, 5); shot(p, "page3b_compliance_decision")
    if want("page4_audit_log"):
        p.goto(f"{BASE}/audit"); settle(p, 4); shot(p, "page4_audit_log")
    if want("page6_insights"):
        p.goto(f"{BASE}/insights"); settle(p, 8); shot(p, "page6_insights")
    if want("page5_about"):
        p.goto(f"{BASE}/about"); settle(p, 3); shot(p, "page5_about")
    b.close()
