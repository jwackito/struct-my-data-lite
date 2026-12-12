# Spec Delta

## ADDED Requirements

### Requirement: Re-translation of dynamic controls

Client-side code SHALL attach translation keys to dynamically created controls, such as field type options, so they render in the active language when dictionaries finish loading and when the user changes language, without a page reload.

#### Scenario: Dynamic options in Spanish

- **WHEN** the page language is Spanish and the builder creates type options
- **THEN** the options show Spanish labels such as "cadena" and "entero"

#### Scenario: Language change

- **WHEN** the user switches language while the builder is open
- **THEN** dynamic controls update to the new language without a reload
