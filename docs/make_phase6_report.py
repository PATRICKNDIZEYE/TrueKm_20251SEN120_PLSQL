# Name: Patrick Ndizeye | Student ID: 20251SEN120 | Group: C | Project: TrueKm
# Purpose: render docs/phase6_report.md to docs/phase6_report.pdf (markdown -> HTML -> headless Chrome print-to-pdf).
# Usage:   python3 docs/make_phase6_report.py        (needs the 'markdown' package and Google Chrome on macOS)
import pathlib, subprocess, markdown
root = pathlib.Path(__file__).resolve().parent
html_body = markdown.markdown((root / "phase6_report.md").read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
css = """
@page { size: A4; margin: 14mm 12mm; }
body { font-family: -apple-system, 'Helvetica Neue', Arial, sans-serif; font-size: 10.5pt; line-height: 1.4; color: #111; }
h1 { font-size: 20pt; border-bottom: 2px solid #1f3a5f; padding-bottom: 4px; }
h2 { font-size: 13.5pt; color: #1f3a5f; margin-top: 18px; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 8px 0; font-size: 9pt; }
th, td { border: 1px solid #bbb; padding: 3px 6px; vertical-align: top; text-align: left; }
th { background: #eef2f7; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.8pt; background: #f3f3f3; padding: 0 2px; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; padding: 6px 8px; font-size: 7.1pt; line-height: 1.25; white-space: pre-wrap; word-break: break-all; page-break-inside: auto; }
pre code { background: none; font-size: 7.1pt; padding: 0; }
blockquote { border-left: 4px solid #d9822b; background: #fff6ea; margin: 8px 0; padding: 6px 12px; }
"""
html = f"<!doctype html><html><head><meta charset='utf-8'><title>Phase VI Report - Patrick Ndizeye</title><style>{css}</style></head><body>{html_body}</body></html>"
(root / "phase6_report.html").write_text(html, encoding="utf-8")
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
subprocess.run([chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={root / 'phase6_report.pdf'}", (root / "phase6_report.html").as_uri()], check=True)
(root / "phase6_report.html").unlink()
print("wrote", root / "phase6_report.pdf")
