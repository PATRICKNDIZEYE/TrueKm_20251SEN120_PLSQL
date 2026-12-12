# TrueKm brand

The TrueKm mark is a thin monoline odometer gauge (a 270° dial, open at the bottom, with light tick marks). Its needle is a small check mark, which stands for "verified mileage".
The wordmark is **TrueKm**: "True" in navy and "Km" in teal, set in a medium-weight modern sans-serif.

## Logo files

| File | Use |
|---|---|
| `truekm_logo.svg` / `truekm_logo.png` (1248 x 400, transparent) | Main horizontal logo (icon + wordmark) on white or light backgrounds |
| `truekm_logo_white.svg` / `truekm_logo_white.png` | Reversed logo ("True" and the dial in white) for navy backgrounds |
| `truekm_icon.svg` / `truekm_icon.png` (512 x 512, transparent) | Icon only: app icon, avatar, slide headers |
| `favicon.png` (64 x 64) | Browser favicon (Streamlit `page_icon`, web) |

The SVGs are hand-written, flat and gradient-free. Strokes: dial 4.5, ticks 2.25 at 55 % opacity, check 5 (viewBox units, icon is 100 x 100), so the mark stays light at large sizes and is still readable at 32 px.
PNGs were rendered from the SVGs with headless Chrome.

## Palette

Use these exact values everywhere (app, slides, diagrams).

| Name | Hex | Meaning / use |
|---|---|---|
| Navy | `#0B1F3A` | Primary: headers, title text, dial |
| Teal | `#14B8A6` | Verified / positive / OK, the check mark, "Km" |
| Amber | `#F59E0B` | Flagged / alert / warning (e.g. holidays) |
| Red | `#EF4444` | Fraud / denied / error |
| Slate | `#64748B` | Secondary text, captions |
| Light | `#F1F5F9` | Page and card backgrounds |
| White | `#FFFFFF` | Surfaces, text on navy |

### Presentation (print / executive) palette

The slide deck (`docs/presentation/`) uses a calmer, darker set, because bright fills look loud on a projector and in print:

| Name | Hex | Use in the deck |
|---|---|---|
| Navy | `#0B1F3A` | The only accent: titles, rules, key numbers |
| Body grey | `#334155` | Body text |
| Slate | `#64748B` | Kickers, captions, footers, footnotes |
| Rule grey | `#CBD5E1` | Table borders, image frames |
| Teal (dark) | `#0F766E` | Tiny "verified / allowed" data highlights only |
| Amber (dark) | `#B45309` | Tiny "flagged" data highlights only |
| Red (dark) | `#B91C1C` | Tiny "denied / fraud" data highlights only |

Status colours in the deck are never used as large fills.

## Typography

Inter (medium 500 for the wordmark, semibold/bold for headings, regular 400 for body). Fallback: `'Helvetica Neue', Helvetica, Arial, sans-serif`.

## Usage rules

- Keep clear space around the logo of at least the height of the "T".
- Do not recolour, stretch, rotate or add effects (shadows, gradients) to the logo.
- On navy or photo backgrounds use `truekm_logo_white`.
- Minimum size: icon 16 px, horizontal logo 100 px wide.
- Status colours are semantic: teal = verified, amber = flagged, red = fraud/denied. Do not swap them.
