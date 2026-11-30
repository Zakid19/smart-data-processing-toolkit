# Phase 4 — Consolidated UI Testing Plan

## Agreed testing approach

The user has not performed manual Streamlit UI testing for the Phase 4 batches yet.

Manual UI/runtime testing is intentionally deferred until all Phase 4 implementation batches are complete.

Do not require a separate manual UI test after every Phase 4 batch.

Continue implementing the planned UI features and run relevant automated tests and static checks where possible.

Before Phase 5 — Application Integration begins, perform one consolidated UI verification of the complete Phase 4 application.

## Test package to prepare at the end of Phase 4

Provide the user with actual, ready-to-use test assets and detailed instructions.

The package should include:

1. A representative CSV dataset containing valid records, missing values, duplicate rows, inconsistent whitespace, category variants, numeric values, date strings, and invalid values.
2. An equivalent XLSX dataset to verify Excel upload.
3. A deliberately invalid or unsupported file for upload error handling.
4. A dataset with edge cases where useful, such as empty values, invalid numeric strings, invalid dates, and column-name normalization collisions.
5. Step-by-step instructions for launching the application and exercising each UI workflow.
6. Expected results for each test scenario.
7. A final acceptance checklist and a place to record pass/fail evidence.

## Consolidated manual test scope

### A. Application and upload

- Application launches without an unhandled exception.
- Sidebar navigation exposes all completed Phase 4 sections.
- CSV upload works.
- XLSX upload works.
- Unsupported file and oversized file errors are handled clearly.
- Replacing or removing an uploaded file resets dataset-specific state.

### B. Preview and profiling

- Dataset dimensions and preview rows are accurate.
- Column data types are displayed correctly.
- Missing-value and duplicate summaries are accurate.
- Column profile and descriptive statistics render without errors.

### C. Cleaning configuration

- Whitespace, column normalization, and duplicate controls work.
- Missing-value strategies are available only where applicable.
- Type-sensitive fill strategies are constrained appropriately.
- Destructive operations are clearly identified.
- Original uploaded data remains unchanged.

### D. Validation configuration

- Rules use post-cleaning column names.
- Required columns, not-null, data type, email, numeric range, allowed values, and date formats can be configured.
- Invalid configuration values produce understandable errors.
- Changing cleaning configuration invalidates dependent saved rules.

### E. Transformation configuration

- Rules use post-cleaning column names.
- Data type conversion, category mapping, date conversion, numeric multiplier, rounding, rename, and drop controls work.
- Invalid or conflicting configurations are rejected before processing.
- Destructive column removal is clearly disclosed.

### F. End-to-end readiness

- Saved configurations persist while navigating between UI sections.
- Changing the uploaded dataset clears stale configurations.
- The original dataset remains unchanged.
- The interface communicates errors and warnings clearly.

## Exit criteria before Phase 5

- All manual scenarios have a recorded pass/fail result.
- Any failures are fixed and retested.
- Automated tests pass in the user's project environment.
- The final UI acceptance checklist is complete.
- Only then may Phase 4 be marked complete and Phase 5 begin, with the user's approval.
