# Data pipeline (Phase VII, Task 3)

![TrueKm data pipeline](data_pipeline.png)

- `data_pipeline.drawio` is the **editable source**. Open it at https://app.diagrams.net (File > Open from > Device) and edit or re-export it.
- `data_pipeline.png` is the image used on slide 9 of the presentation. No draw.io CLI was available, so it was rendered from the same layout (SVG screenshotted with headless Chrome).
- Both files are produced by `make_pipeline_drawio.py` (`python3 docs/pipeline/make_pipeline_drawio.py --png`). Box widths are computed from the text so nothing is cut off.

The eight stages: 1 data source (Phase 0/II), 2 quality check and design (II), 3 database (III), 4 cleaning and loading (IV), 5 business logic (V), 6 rules, security and auditing (VI), 7 innovation (VII), 8 final results (VII). Figures come from `data/dataset_card.md`, the Phase IV `CLEAN_LOG` counts in the README and `tests/test_results.md`.
