# dashboard-filtering Specification

## Purpose
TBD - created by archiving change dashboard-management-features. Update Purpose after archive.
## Requirements
### Requirement: Filter manifiestos by date range, placa, and conductor
The system SHALL let a user filter the Dashboard view by an optional date range (desde/hasta), placa (partial match), and conductor (partial match), applied together with AND semantics.

#### Scenario: Filter by date range
- **WHEN** a user sets "Desde" and/or "Hasta" and the filters are applied
- **THEN** only manifiestos whose `fecha_expedicion` falls within the inclusive range are shown

#### Scenario: Filter by partial placa
- **WHEN** a user types part of a placa (e.g. "THX") into the placa filter
- **THEN** only manifiestos whose placa contains that text (case-insensitive) are shown

#### Scenario: Filter by partial conductor name
- **WHEN** a user types part of a conductor's name into the conductor filter
- **THEN** only manifiestos whose conductor field contains that text (case-insensitive) are shown

#### Scenario: Combined filters
- **WHEN** a user sets a date range and a placa filter at the same time
- **THEN** only manifiestos matching both conditions are shown

#### Scenario: Clear filters
- **WHEN** a user clears all filter inputs
- **THEN** the Dashboard shows every manifiesto again, matching current unfiltered behavior

### Requirement: Filters apply consistently across the Dashboard
The system SHALL apply the active filters to the manifiestos table, the summary stat cards, the monthly accumulation chart, and the Excel export, so all four always reflect the same filtered dataset.

#### Scenario: Stat cards reflect filtered totals
- **WHEN** a filter is active and reduces the visible manifiestos
- **THEN** the "Valor total", "Anticipos", and "Saldo pendiente" stat cards recompute from only the filtered records

#### Scenario: Excel export reflects active filters
- **WHEN** a user clicks "Descargar Excel" while a filter is active
- **THEN** the generated file contains only the filtered manifiestos and their monthly accumulation, matching what is on screen

