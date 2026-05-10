# MediSlot Report Package

This folder contains report-ready material for the Scaler Neovarsity backend
project report template.

## Main Files

| File | Purpose |
| --- | --- |
| `MediSlot_Project_Report_Draft.docx` | Word-compatible draft generated from the Markdown report files |
| `MediSlot_Final_Submission_Report.docx` | Template-aligned Word report generated from the original Scaler DOCX, with preserved header/footer structure, section page breaks, tables, captions, and embedded project diagrams |
| `MediSlot_Final_Submission_Report.tex` | LaTeX version of the submission report |
| `report_draft.md` | Main report content mapped to the template sections |
| `database_schema.md` | Textual database schema and relationships |
| `api_reference.md` | Endpoint documentation and sample payloads |
| `feature_development_process.md` | Deep explanation of concurrency-safe booking |
| `diagrams.md` | Mermaid diagram sources to recreate in draw.io |
| `testing_evidence.md` | Screenshot checklist for report evidence |
| `references.md` | Reference list with access date |
| `postman_collection.json` | Postman import file for API smoke testing |
| `template_compliance_audit.md` | Checklist comparing the report against the provided template |

## How To Use

1. Open `MediSlot_Final_Submission_Report.docx`.
2. Replace placeholders such as student name, email, submission date, and signature.
3. Run API tests from `testing_evidence.md` and paste screenshots if your evaluator requires screenshot evidence.
4. Fill final page numbers in the table of contents, list of tables, and list of figures after opening the report in Word.
5. Use the generated figures in `figures/` if you need separate diagram image files.

## Regenerate DOCX

After editing Markdown files:

```powershell
python E:\scaler\medislot_backend\tools\build_submission_reports.py
```
