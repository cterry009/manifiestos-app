# driver-vehicle-report Specification

## Purpose
TBD - created by archiving change dashboard-management-features. Update Purpose after archive.
## Requirements
### Requirement: Totals grouped by conductor and by placa
The system SHALL provide a report view showing, for the currently applied filters, aggregated totals (number of viajes, valor total, valor anticipo) grouped by conductor and separately grouped by placa.

#### Scenario: View report with no filters
- **WHEN** a user opens the "Por conductor / placa" report with no active filters
- **THEN** the system shows one row per distinct conductor with their totals, and one row per distinct placa with their totals, across all manifiestos

#### Scenario: Report respects active filters
- **WHEN** a user has an active date range or placa/conductor filter set on the Dashboard and opens the report
- **THEN** the grouped totals are computed only from the manifiestos matching those filters

#### Scenario: Missing conductor or placa
- **WHEN** a manifiesto has no conductor or no placa value extracted
- **THEN** that manifiesto is grouped under a clearly labeled "Sin dato" bucket rather than being silently excluded from totals

