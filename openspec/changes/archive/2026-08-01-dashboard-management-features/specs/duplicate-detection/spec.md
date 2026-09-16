## ADDED Requirements

### Requirement: Warn on duplicate manifiesto number at upload
The system SHALL check, after extracting fields from an uploaded PDF, whether a manifiesto with the same `manifiesto_no` already exists, and warn the user before persisting a likely duplicate.

#### Scenario: Upload with no existing match
- **WHEN** a user uploads a PDF whose extracted `manifiesto_no` does not match any existing record
- **THEN** the system saves it immediately as it does today, with no extra prompt

#### Scenario: Upload with a matching manifiesto number
- **WHEN** a user uploads a PDF whose extracted `manifiesto_no` matches an existing record
- **THEN** the system does not silently save it, and instead shows the user a warning that includes the existing record's date and empresa so they can judge whether it is a real duplicate

#### Scenario: User confirms saving despite the warning
- **WHEN** a user is shown the duplicate warning and chooses to save anyway
- **THEN** the system persists the new record as a separate manifiesto (both records coexist)

#### Scenario: User discards after the warning
- **WHEN** a user is shown the duplicate warning and chooses to discard
- **THEN** the newly uploaded record is not saved, and no partial data remains in the list
