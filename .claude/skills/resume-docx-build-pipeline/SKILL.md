---
name: resume-docx-build-pipeline
description: Technical pipeline for producing a tailored resume .docx and PDF from an existing base resume (unzip, paragraph-level text replacement, XML validation, rezip, PDF render via LibreOffice or Word, visual QA, verified copy). Use whenever a tailored resume file must be created, edited, refreshed or re-rendered for a specific role.
---

# Resume DOCX Build Pipeline (DOCX-as-ZIP editing)

Used after the fit decision (`jd-fit-score-and-resume-build`). Content rules
come from `career-wording-guardrails`. This edits the user's own Word file in
place, so their layout and fonts survive exactly. Needs Python, plus a
way to render PDFs - see **Tools by platform** at the end.

## Steps

1. **Pick the base** using `career/resume-mapping.md` (or the master resume
   in `career/resumes/master/`). Copy the current file to a scratch folder
   and read it with Python's `zipfile` (works everywhere, unlike `unzip`).
2. **List the paragraphs** with their index to see the structure:
   `re.findall(r'<w:p[ >].*?</w:p>', xml, re.S)`, with text from
   `r'<w:t(?=[ >])[^>]*>(.*?)</w:t>'`. The lookahead matters: a naive
   `<w:t[^>]*>` mistakes `<w:tab/>` for a text tag and garbles the text.
3. **Replace by paragraph index.** For each target paragraph, assert
   `content.count(paragraph) == 1`, put the new text in its *first* `<w:t>`
   (with `xml:space="preserve"`, text passed through `html.escape`) and blank
   the paragraph's other `<w:t>` elements. This is far more reliable than
   find/replace, because Word splits titles, skill lines and bullets across
   many runs.
   - Typical retargeting set: header line, summary, competency lines, and
     the bullets chosen in the bullet-by-bullet pass. Titles and dates stay
     untouched.
   - Validate with `xml.dom.minidom.parseString` before writing, and write
     the file only once every replacement succeeded: a failure partway
     through a batch otherwise loses the earlier edits.
4. **Rezip with Python**, writing every entry in the **same order as the
   base file** (so `[Content_Types].xml` stays first) with
   `zipfile.ZIP_DEFLATED`, swapping in the edited `word/document.xml`.
   Command-line `zip` reorders entries, which some Word versions reject.
5. **Render** to PDF (see **Tools by platform**), check the page count,
   render each page to an image, and actually look at every page.
6. **Visual QA:** the header fits on one line; competency lines don't end
   in a dangling separator; no section heading stranded at the bottom of a
   page; nothing left over from the base's previous target role (search the
   PDF text for terms from the old JD).
7. **Save** to `career/resumes/targeted/` as
   `<Your_Name>_Resume_<Company>_<RoleShort>.docx` and
   `<Your Name> - Resume - <Year> - <Company>.pdf`.
8. **Verify the copy.** Cloud-synced folders (OneDrive, Dropbox) have
   silently corrupted a .docx before: compare checksums of source and
   destination, and `python3 -c "import zipfile,sys;print(zipfile.ZipFile(sys.argv[1]).testzip())" <file>`
   must print `None`.
9. **Bookkeeping:** update `applications.csv`, add the
   `career/resume-mapping.md` entry, delete scratch images, and show the
   user the PDF first, then the .docx.

## Gotchas

- Always build from the file currently in the folder, not an earlier copy:
  the user may edit in Word between sessions.
- Fix stale dates on sight (e.g. a finished role still saying "Present").
- Don't show the user internal scratch paths; refer to the folder.
- ATS rules (CLAUDE.md § 10): single column, no text boxes, graphics or
  icons, standard headings, keywords only in normal text.

## Tools by platform

| Step | Linux / macOS | Windows |
|---|---|---|
| .docx → PDF | `soffice --headless --convert-to pdf out.docx` (LibreOffice) | LibreOffice if installed; otherwise Microsoft Word via PowerShell COM (below) |
| Page count | `pdfinfo out.pdf` | `pip install pypdf`, then `len(PdfReader(p).pages)` |
| Page images | `pdftoppm -jpeg -r 80 out.pdf page` | `pip install pypdfium2`, then render each page to PNG |

If `soffice --convert-to pdf` fails on every input with "source file could
not be loaded", the Writer module is missing: check
`dpkg -l | grep libreoffice-writer` and install `libreoffice-writer`.

**Word on Windows** (only when LibreOffice isn't available):
- Start your **own** Word instance (`New-Object -ComObject Word.Application`,
  `Visible = $false`), open the .docx read-only, `SaveAs2(<pdf>, 17)`, then
  close **only that document**. Call `Quit()` only if `Documents.Count` is
  0 afterwards: the user may have their own documents open in Word, and
  quitting would close them.
- Run it with a timeout (e.g. 120 s). A hidden Word can hang invisibly on a
  dialog; if it times out, tell the user rather than killing every
  `WINWORD.EXE`.

