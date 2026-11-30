# Resume template

The resume DOCX is generated programmatically by `app/resume/docx.py`
(python-docx), not by filling in a literal `.docx` template file — this
keeps the layout consistent across every job (single column, standard
headings, no graphics/text boxes, ATS-friendly) without needing to maintain
a separate template binary in sync with the code.

If a literal template-file-based approach is preferred later (e.g. to more
closely control fonts/margins via a real Word template), drop a
`base-template.docx` here and update `docx.py` to open and fill it via
python-docx's `Document(path)` instead of `Document()`.
