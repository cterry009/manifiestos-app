# duplicate-detection Specification

## Purpose
TBD - created by archiving change dashboard-management-features. Update Purpose after archive.
## Requirements
### Requirement: Warn on duplicate manifiesto number at upload
The system SHALL check, after extracting fields from an uploaded PDF, whether a manifiesto with the same `manifiesto_no` already exists, and warn the user before persisting a likely duplicate.

#### Scenario: Upload with no existing match
- **WHEN** a user uploads a PDF whose extracted `manifiesto_no` does not match any existing record
- **THEN** the system saves it immediately as it does today, with no extra prompt

#### Scenario: Upload with a matching manifiesto number
- **WHEN** a user uploads a PDF whose extracted `manifiesto_no` matches an existing record
- **THEN** the system does not silently save it, and instead shows the user a warning that includes the existing record's date and empresa so they can judge whether it is a real duplicate

#### Scenario: User chooses to update the existing record
- **WHEN** a user is shown the duplicate warning and chooses to update
- **THEN** the system overwrites the existing manifiesto's fields with the values just extracted from the new document (no new row is created; the record count stays the same)

#### Scenario: User discards after the warning
- **WHEN** a user is shown the duplicate warning and chooses "No cambiar nada"
- **THEN** the existing record is left completely untouched, and the newly extracted data is not saved anywhere

