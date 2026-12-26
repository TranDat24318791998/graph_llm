Put `logo.png` (the university logo) here. The cover page shows it when the file exists.

Figures in this folder:

- `study_area.pdf`, `junction_example.pdf`, `accuracy_by_type.pdf`, `error_stages.pdf`, `evidence_use.pdf` are drawn from project data by `report/tools/make_figures.py`.
- `cited_*.png` are figures cropped from cited papers by `report/tools/crop_cited_figures.py` (it needs the papers in `refs/pdf/`). Each is credited to its source in the caption. They are fine for this internal report; a publication would need them redrawn or permission from the publisher. The LightRAG and Adaptive-RAG figures were hard to read at page width and are redrawn in TikZ instead (`lightrag_architecture.tex`, `adaptive_rag_idea.tex`, captions "Vẽ lại theo [n]").

Diagrams drawn in TikZ are not images; they live in `report/sections/figures/`.
