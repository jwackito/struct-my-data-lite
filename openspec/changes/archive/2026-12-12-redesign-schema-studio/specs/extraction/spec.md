# Spec Delta

## ADDED Requirements

### Requirement: Extraction workspace layout

The system SHALL present the extraction form as two columns on wide viewports, with the schema builder and the document submission side by side, and SHALL stack them on narrow viewports. The submit area MUST show the loaded models, the selected model capability badge and a visible reason whenever extraction is unavailable.

#### Scenario: Wide viewport

- **WHEN** the extractor is opened on a wide viewport
- **THEN** the schema builder and the document submission appear side by side

#### Scenario: Unavailable extraction

- **WHEN** no supported model, valid schema or document is available
- **THEN** the extract button is disabled and a reason is shown

### Requirement: Document picker

The extractor SHALL provide a dropzone and a native file picker that list the selected files, allow removing each file before submit, and reject any file above 10 MB with a visible error. The chosen files MUST be submitted with the extraction form.

#### Scenario: Remove a file

- **WHEN** a user removes a selected file from the list
- **THEN** the file is no longer submitted with the form

#### Scenario: Oversized file

- **WHEN** a user selects a file above 10 MB
- **THEN** the file is rejected with a visible error and is not submitted

### Requirement: Model capability hints

The extractor SHALL show whether the selected model supports images and MUST warn when image documents are selected with a model that does not. The warning MUST NOT prevent extracting text documents.

#### Scenario: Vision warning

- **WHEN** a user selects an image and a model without image support
- **THEN** a warning explains that the model cannot read images

#### Scenario: Text with a text-only model

- **WHEN** a user selects text documents and a text-only model
- **THEN** no vision warning is shown and extraction remains available
