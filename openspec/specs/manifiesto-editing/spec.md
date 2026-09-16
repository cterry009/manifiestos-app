# manifiesto-editing Specification

## Purpose
TBD - created by archiving change dashboard-management-features. Update Purpose after archive.
## Requirements
### Requirement: Edit manifiesto from the Dashboard
The system SHALL let a user edit any field of an existing manifiesto record directly from the Dashboard table, not only immediately after upload.

#### Scenario: Open edit mode from the table
- **WHEN** a user clicks the edit action on a row in the Dashboard manifiestos table
- **THEN** the system shows editable inputs for that row's fields (fecha, origen, destino, valor total, valor anticipo, saldo a pagar, empresa, placa, conductor) pre-filled with the current values

#### Scenario: Save edited fields
- **WHEN** a user changes one or more fields in edit mode and clicks "Guardar"
- **THEN** the system sends the updated fields to `PUT /api/manifiestos/{id}`, persists them, and the table reflects the new values without a full page reload

#### Scenario: Cancel editing without saving
- **WHEN** a user opens edit mode on a row and clicks "Cancelar" without saving
- **THEN** the row reverts to its original displayed values and no request is sent to the backend

### Requirement: Shared field-editing UI
The system SHALL reuse the same field list and input rendering for editing a manifiesto whether triggered right after upload or from the Dashboard, so both entry points stay in sync when fields are added or renamed.

#### Scenario: Consistent field set in both flows
- **WHEN** a developer adds or renames an editable field
- **THEN** both the post-upload editor and the Dashboard row editor reflect the change from a single shared component, without needing two separate edits

