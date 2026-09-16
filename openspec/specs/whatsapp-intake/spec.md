# whatsapp-intake Specification

## Purpose
TBD - created by archiving change whatsapp-ocr-soat-alerts. Update Purpose after archive.
## Requirements
### Requirement: Webhook verification handshake
The system SHALL expose a `GET` endpoint that responds to the WhatsApp Cloud API webhook verification challenge by echoing `hub.challenge` when `hub.verify_token` matches the configured verify token, and rejecting the request otherwise.

#### Scenario: Valid verification request
- **WHEN** Meta sends a `GET` request with `hub.mode=subscribe`, a `hub.verify_token` matching the configured value, and a `hub.challenge`
- **THEN** the system responds with the `hub.challenge` value and HTTP 200

#### Scenario: Invalid verify token
- **WHEN** the `hub.verify_token` does not match the configured value
- **THEN** the system responds with HTTP 403 and does not echo the challenge

### Requirement: Receive a manifiesto PDF via WhatsApp
The system SHALL accept an incoming WhatsApp webhook `POST` containing a document message, download the referenced PDF, and process it through the same extraction and duplicate-detection pipeline used by the web upload.

#### Scenario: New manifiesto received
- **WHEN** a WhatsApp message with a PDF document attachment arrives and its `manifiesto_no` does not already exist
- **THEN** the system downloads the PDF, extracts and saves the record, and sends a WhatsApp reply summarizing fecha, origen, destino, valor total, and valor anticipo

#### Scenario: Duplicate manifiesto received via WhatsApp
- **WHEN** a WhatsApp message with a PDF document attachment arrives and its `manifiesto_no` already exists
- **THEN** the system does not save a new record automatically, and replies with a message describing the conflict and directing the sender to resolve it from the web app

#### Scenario: Non-PDF or unreadable attachment
- **WHEN** a WhatsApp message arrives with an attachment that is not a PDF, or a PDF that fails extraction entirely
- **THEN** the system replies with a clear message explaining the document could not be processed, without crashing the webhook handler

### Requirement: Shared intake logic between web and WhatsApp
The system SHALL use the same extraction, duplicate-detection, and persistence logic for both the web upload endpoint and the WhatsApp intake path, so a manifiesto processed via WhatsApp is indistinguishable in storage from one uploaded through the app.

#### Scenario: Identical stored shape
- **WHEN** the same PDF is uploaded once through the web app and once (as a different manifiesto number) through WhatsApp
- **THEN** both resulting records have the same set of fields populated the same way, differing only in which fields the source PDF actually contained

