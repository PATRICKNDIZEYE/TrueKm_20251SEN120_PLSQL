# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: render docs/phase6_report.md to docs/phase6_report.pdf (markdown -> HTML -> headless Chrome print-to-pdf).
# Usage:   python3 docs/make_phase6_report.py        (needs the 'markdown' package and Google Chrome on macOS)
import pathlib, subprocess, markdown
root = pathlib.Path(__file__).resolve().parent
html_body = markdown.markdown((root / "phase6_report.md").read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
css = """
@page { size: A4; margin: 11mm 14mm; }
body { font-family: 'Times New Roman', Times, Georgia, serif; font-size: 11pt; line-height: 1.24; color: #111; }
h1 { font-size: 18pt; margin: 0 0 6px; border-bottom: 2px solid #1f3a5f; padding-bottom: 4px; }
h2 { font-size: 13.5pt; color: #1f3a5f; margin: 10px 0 3px; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 9pt; }
th, td { border: 1px solid #ccc; padding: 3px 6px; vertical-align: top; text-align: left; }
td:first-child { white-space: nowrap; }
tr { page-break-inside: avoid; }
th { background: #eef2f7; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.8pt; background: #f3f3f3; padding: 0 2px; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; padding: 6px 8px; font-size: 7.6pt; line-height: 1.2; white-space: pre-wrap; word-break: normal; overflow-wrap: anywhere; page-break-inside: auto; }
pre code { background: none; font-size: 7.6pt; padding: 0; }
p, ul { margin: 4px 0; }
li { margin: 1px 0; }
blockquote { border-left: 4px solid #d9822b; background: #fff6ea; margin: 8px 0; padding: 6px 12px; }
"""
html = f"<!doctype html><html><head><meta charset='utf-8'><title>Phase VI Report - Patrick Ndizeye</title><style>{css}</style></head><body>{html_body}</body></html>"
(root / "phase6_report.html").write_text(html, encoding="utf-8")
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={root / 'phase6_report.pdf'}", (root / "phase6_report.html").as_uri()], check=True)
(root / "phase6_report.html").unlink()
print("wrote", root / "phase6_report.pdf")
