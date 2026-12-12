# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: full-page screenshots of every tab at 1440 px wide with headless Chrome (Playwright). The app must already run.
# Start it with TKM_ROLLBACK_WRITES=1 so the two write screenshots (recorded inspection, alert decision) are rolled back:
#   TKM_ROLLBACK_WRITES=1 TKM_DB_PASSWORD=... .venv/bin/streamlit run app.py --server.headless true --server.port 8599
# Run: .venv/bin/python take_screenshots.py screenshots [names...]
import sys
import time

from playwright.sync_api import sync_playwright

BASE = "http://localhost:8599"
OUT = sys.argv[1] if len(sys.argv) > 1 else "screenshots"
only = sys.argv[2:]


def settle(p, extra=2.0):
    p.wait_for_selector(".tk-foot", state="attached", timeout=60000)
    for _ in range(100):   # wait until Plotly charts have drawn and fonts are loaded
        if p.evaluate("() => document.fonts.status === 'loaded' && Array.from(document.querySelectorAll('.js-plotly-plot'))"
                      ".every(e => e.querySelector('.main-svg'))"):
            break
        time.sleep(0.1)
    time.sleep(extra)


def shot(p, name):
    h = p.evaluate("""() => { let h = 900;
        const sel = '[data-testid="stMain"], [data-testid="stMainBlockContainer"], [data-testid="stAppViewContainer"]';
        for (const el of document.querySelectorAll(sel)) { h = Math.max(h, el.scrollHeight); }
        return h + 24; }""")
    p.set_viewport_size({"width": 1440, "height": int(h)})
    time.sleep(1.5)
    p.screenshot(path=f"{OUT}/{name}.png", full_page=True)
    p.set_viewport_size({"width": 1440, "height": 900})
    print("saved", name, h)


def want(n):
    return not only or n in only


def role(p, name):
    p.locator('.st-key-tk_role [data-baseweb="select"]').click(force=True)
    time.sleep(0.4)
    p.get_by_role("option", name=name, exact=True).click()
    settle(p, 1.5)


def tab(p, name):
    p.locator('[data-testid="stTopNavLink"]', has_text=name).first.click()
    settle(p, 2)


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    p = ctx.new_page()
    if want("page0_dashboard"):
        p.goto(f"{BASE}/"); settle(p, 3); shot(p, "page0_dashboard")
    if want("page1_buyer"):
        p.goto(f"{BASE}/vehicle?vid=543620007"); settle(p, 3); shot(p, "page1_buyer")
    if want("page1b_buyer_empty"):
        p.goto(f"{BASE}/"); settle(p); role(p, "Buyer"); shot(p, "page1b_buyer_empty")
    if want("page2_inspector"):
        p.goto(f"{BASE}/"); settle(p); role(p, "Inspector"); tab(p, "Inspections"); shot(p, "page2_inspector")
    if want("page2b_inspector_flagged"):
        p.goto(f"{BASE}/inspections"); settle(p)
        p.get_by_role("button", name="Record inspection").click(); settle(p, 4); shot(p, "page2b_inspector_flagged")
    if want("page3_compliance"):
        p.goto(f"{BASE}/"); settle(p); role(p, "Compliance officer"); tab(p, "Alerts"); shot(p, "page3_compliance")
    if want("page3b_compliance_decision"):
        p.goto(f"{BASE}/alerts"); settle(p)
        p.locator('.st-key-q_al_queue input').fill("543620007"); p.keyboard.press("Enter"); settle(p, 2)
        p.get_by_role("button", name="Confirm fraud").first.click(); settle(p, 4); shot(p, "page3b_compliance_decision")
    if want("page4_audit_log"):
        p.goto(f"{BASE}/audit"); settle(p, 2); shot(p, "page4_audit_log")
    if want("page6_insights"):
        p.goto(f"{BASE}/insights"); settle(p, 3); shot(p, "page6_insights")
    b.close()
