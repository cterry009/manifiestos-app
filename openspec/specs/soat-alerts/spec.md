# soat-alerts Specification

## Purpose
TBD - created by archiving change whatsapp-ocr-soat-alerts. Update Purpose after archive.
## Requirements
### Requirement: Extract SOAT fields from the manifiesto
The system SHALL extract the SOAT insurance company, policy number, and expiration date from the manifiesto PDF when present, store them with the record, and include them in the editable field set.

#### Scenario: SOAT fields present in the PDF
- **WHEN** a manifiesto PDF containing a SOAT company, policy number, and expiration date is processed
- **THEN** `soat_compania`, `soat_poliza`, and `soat_vencimiento` are populated on the saved record

#### Scenario: SOAT fields missing or unrecognized
- **WHEN** a manifiesto PDF does not contain a recognizable SOAT line
- **THEN** the SOAT fields are left empty rather than raising an error, and the rest of extraction proceeds normally

#### Scenario: SOAT fields editable
- **WHEN** a user opens the field editor for a manifiesto (from upload or from the Dashboard)
- **THEN** the SOAT compañía, póliza, and fecha de vencimiento are shown and can be corrected like any other field

### Requirement: Alert on SOAT expiring soon
The system SHALL identify vehicles (by placa) whose most recent known SOAT expiration date falls within a configurable number of days (default 30), and make that list available both on-demand and via a daily proactive check.

#### Scenario: Vehicle with SOAT expiring within the window
- **WHEN** a placa's most recent manifiesto has a `soat_vencimiento` within the alert window (including already expired)
- **THEN** that placa appears in `GET /api/manifiestos/alertas/soat`, including the vencimiento date and days remaining (negative if already expired)

#### Scenario: Vehicle with SOAT outside the window
- **WHEN** a placa's most recent `soat_vencimiento` is further away than the configured window
- **THEN** that placa does not appear in the alert list

#### Scenario: Multiple manifiestos for the same placa
- **WHEN** a placa has more than one manifiesto with different SOAT dates
- **THEN** only the most recent manifiesto's SOAT date (by fecha_expedicion) is used for that placa's alert status

#### Scenario: Dashboard shows the alert
- **WHEN** one or more placas have a SOAT expiring within the window
- **THEN** the Dashboard displays a visible banner listing the affected placas and days remaining

#### Scenario: Proactive WhatsApp push when configured
- **WHEN** WhatsApp credentials and an admin number are configured, and the daily check finds one or more placas with SOAT expiring within the window
- **THEN** the system sends a WhatsApp message to the admin number listing the affected placas and their expiration dates

#### Scenario: No proactive push when WhatsApp is not configured
- **WHEN** WhatsApp credentials are not configured
- **THEN** the daily check still runs and the in-app banner still works, but no WhatsApp message is attempted

