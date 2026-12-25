---
name: office-docs-pro
description: Boardroom-grade PDF, Excel (.xlsx with live formulas & styling), PowerPoint (.pptx slide decks), and Word (.docx) creation, editing, and extraction powered by anthropics/skills workflows, openpyxl, pypdf, pdfplumber, python-pptx, python-docx, and markitdown.
---

# Office & Document Engineering Pro

Use this skill whenever creating, editing, or extracting `.pdf`, `.xlsx`, `.pptx`, or `.docx` deliverables:
- **Excel (`.xlsx`)**: Use `openpyxl` with real Excel formulas (`=SUM(...)`, `=AVERAGE(...)`), clean header fills, number/currency formatting, auto-fitted column widths, frozen top row, and zero formula errors (`#REF!`, `#DIV/0!`).
- **PDF (`.pdf`)**: Use `pdfplumber` for accurate table/text extraction, `pypdf` for merging/splitting/rotating, and `pandoc`/WeasyPrint/HTML-to-PDF for polished executive reports.
- **PowerPoint (`.pptx`)**: Use `python-pptx` with crisp visual hierarchy (16:9 widescreen, max 3–5 concise bullets per slide, embedded high-DPI charts, consistent typography & margins).
- **Word (`.docx`) & Markdown Conversion**: Use `python-docx` for formatted documents and `markitdown` to convert any Office/PDF file into clean Markdown for AI/RAG ingestion.
- **Reference**: Full detailed recipes live in `~/tools/repos/anthropics__skills/skills/{pdf,xlsx,pptx,docx}/SKILL.md`.
