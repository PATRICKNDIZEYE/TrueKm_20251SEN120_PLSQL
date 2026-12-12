# TrueKm brand

The TrueKm mark is an odometer gauge whose needle is also a check mark. It stands for "verified mileage".
The wordmark is **TrueKm**: "True" in navy and "Km" in teal, set in a bold modern sans-serif.

## Logo files

| File | Use |
|---|---|
| `truekm_logo.svg` / `truekm_logo.png` (1248 x 400, transparent) | Main horizontal logo (icon + wordmark) on white or light backgrounds |
| `truekm_logo_white.svg` / `truekm_logo_white.png` | Reversed logo ("True" and the dial in white) for navy backgrounds |
| `truekm_icon.svg` / `truekm_icon.png` (512 x 512, transparent) | Icon only: app icon, avatar, slide headers |
| `favicon.png` (64 x 64) | Browser favicon (Streamlit `page_icon`, web) |

The SVGs are hand-written, flat and gradient-free, so they stay sharp at 32 px.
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

## Typography

Inter (bold 700 for headings, regular 400 for body). Fallback: `'Helvetica Neue', Helvetica, Arial, sans-serif`.

## Usage rules

- Keep clear space around the logo of at least the height of the "T".
- Do not recolour, stretch, rotate or add effects (shadows, gradients) to the logo.
- On navy or photo backgrounds use `truekm_logo_white`.
- Minimum size: icon 16 px, horizontal logo 100 px wide.
- Status colours are semantic: teal = verified, amber = flagged, red = fraud/denied. Do not swap them.
