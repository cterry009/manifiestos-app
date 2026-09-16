# ocr-fallback Specification

## Purpose
TBD - created by archiving change whatsapp-ocr-soat-alerts. Update Purpose after archive.
## Requirements
### Requirement: OCR fallback for text-less PDFs
The system SHALL detect when a PDF has no usable embedded text layer and fall back to OCR (Spanish) to recover the text before applying field extraction.

#### Scenario: Normal text-layer PDF
- **WHEN** a PDF with a normal embedded text layer is processed
- **THEN** extraction uses the existing `pdfplumber` text extraction and OCR is not invoked

#### Scenario: Scanned or image-only PDF
- **WHEN** a PDF's embedded text is empty or below a minimum length threshold
- **THEN** the system renders each page to an image and runs OCR (Spanish language model) to obtain text, then applies the same field-extraction rules used for text-layer PDFs

#### Scenario: OCR text still yields partial extraction
- **WHEN** OCR text is recovered but some fields still cannot be matched
- **THEN** the manifiesto is still saved with whatever fields were successfully extracted, consistent with existing behavior for any PDF with unmatched fields, so the user can complete it in the review/edit UI

#### Scenario: OCR engine unavailable
- **WHEN** the OCR engine (Tesseract) is not installed or fails to run in the current environment
- **THEN** the system returns a clear error for that upload rather than crashing, and text-layer PDFs continue to work unaffected

