# ui-feedback Specification

## Purpose
Shared visual language and feedback for the web UI: design tokens, light and dark themes, toast notifications and accessible confirmation dialogs.

## Requirements

### Requirement: Design tokens and themes

The system SHALL define design tokens for colors, surfaces, borders, radii and shadows for a light and a dark theme, and SHALL apply the saved theme before the first paint. New UI surfaces MUST use the tokens, and text and background pairs MUST remain readable in both themes.

#### Scenario: Saved dark theme

- **WHEN** a user with the dark theme saved reloads a page
- **THEN** the page renders dark from the first paint

#### Scenario: Theme switch

- **WHEN** the user toggles the theme
- **THEN** the page updates without a reload and the choice persists

### Requirement: Toast notifications

The system SHALL show non-blocking toast notifications near the top-right, below the navigation or the studio toolbar, with an icon and distinct success and error styling. Toasts MUST stack without covering primary actions, auto-dismiss, collapse to full width on small screens, and be announced through `aria-live="polite"`.

#### Scenario: Successful save

- **WHEN** a schema is saved
- **THEN** a success toast with a check icon appears below the toolbar

#### Scenario: Failed action

- **WHEN** an action fails
- **THEN** an error toast with an error icon appears and does not block the page

#### Scenario: Created schema confirmation

- **WHEN** a user creates a schema and lands on its edit page
- **THEN** the saved confirmation appears once and does not return on reload

### Requirement: Confirmation dialogs

The system SHALL use an accessible modal dialog for destructive actions and unsaved-change warnings, with a title, contextual icon, message, labelled cancel and confirm actions, focus handling and keyboard support. The native confirmation dialog MUST NOT be used where the app dialog is available, and intentional navigation after a confirmed action MUST NOT raise a second browser prompt.

#### Scenario: Unsaved changes

- **WHEN** a user with unsaved changes navigates away
- **THEN** an app dialog offers to stay or leave

#### Scenario: Delete confirmation

- **WHEN** a user deletes a schema
- **THEN** a danger dialog asks for confirmation before the request is sent
