# Spec Delta

## ADDED Requirements

### Requirement: Schema library page

The system SHALL provide an authenticated schema library at `/ui/schemas` that lists the caller's schemas and the public schemas of other users, showing the name, owner, field count and write permission for each entry. The page SHALL offer create, open, duplicate, export and delete actions, and MUST present shared schemas owned by others as read-only with a save-as-copy action.

#### Scenario: List own and shared schemas

- **WHEN** a user opens the schema library
- **THEN** they see their own schemas and other users' public schemas with owner names and edit permissions

#### Scenario: Shared schema is read-only

- **WHEN** a user opens a public schema owned by someone else
- **THEN** the studio hides delete and export and offers saving a private copy

### Requirement: Schema studio surface

The system SHALL provide a schema studio at `/ui/schemas/new` and `/ui/schemas/{id}` with a visible schema name, a Visual tab and a Python code tab. Saving a new schema MUST create it and redirect to its edit URL; saving an existing editable schema MUST update it in place; saving a schema the caller cannot edit MUST create a private copy.

#### Scenario: Create a schema

- **WHEN** a user names a new schema, adds valid fields and saves
- **THEN** the schema is created and the browser lands on its edit URL

#### Scenario: Update a schema

- **WHEN** an owner changes the name or fields and saves
- **THEN** the saved schema reflects the change without a reload

#### Scenario: Save a shared schema as a copy

- **WHEN** a user saves a public schema they do not own
- **THEN** a private copy is created for that user

### Requirement: Visual and code synchronization

The studio SHALL regenerate Python code from the builder when the user switches to the code tab, and SHALL parse the code back into the builder when the user returns to the visual tab. Parsing MUST use the strict `from-code` parser; on failure the studio MUST keep the code tab active, display the line and message, and preserve the typed code. The studio MUST NOT require manual refresh or import buttons.

#### Scenario: Visual to code

- **WHEN** a user edits fields and opens the code tab
- **THEN** the editor shows the generated code for the current name and fields

#### Scenario: Code to visual

- **WHEN** a user edits the code and returns to the visual tab
- **THEN** the builder shows the parsed model name and fields

#### Scenario: Invalid code blocks the switch

- **WHEN** the code has a syntax or sandbox error and the user returns to the visual tab
- **THEN** the code tab stays active and an error with the line and message is shown

### Requirement: Instant builder validation

The studio SHALL validate field names while the user types, requiring a non-empty name that matches a Python identifier and is unique among sibling fields. The schema MUST count as unsaved and saving and extracting MUST stay blocked until the tree is valid. The field filter MUST appear once the schema has at least four fields.

#### Scenario: Invalid or duplicate field name

- **WHEN** a field name is empty, uses invalid characters or repeats a sibling name
- **THEN** the field is marked invalid and save and extract are blocked

#### Scenario: Filter from four fields

- **WHEN** a schema has fewer than four fields
- **THEN** the field filter is hidden

### Requirement: Schema conversion endpoints

The system SHALL expose `POST /api/schemas/to-code`, `POST /api/schemas/from-code` and `POST /api/schemas/validate` for the studio. `to-code` MUST generate a Pydantic model from a model name and field tree, `from-code` MUST parse strict Pydantic code and return `422` with a line and message for invalid or unsafe input, and `validate` MUST report whether code is safe without saving it.

#### Scenario: Generate code

- **WHEN** the studio posts a valid model name and field tree to `to-code`
- **THEN** the response contains executable Pydantic code with the derived class name

#### Scenario: Parse error

- **WHEN** the posted code is not valid Pydantic or violates the sandbox
- **THEN** the response is `422` with a message and, when known, a line number

#### Scenario: Validate without saving

- **WHEN** the studio posts code to `validate`
- **THEN** the response reports validity and no schema is created or updated
