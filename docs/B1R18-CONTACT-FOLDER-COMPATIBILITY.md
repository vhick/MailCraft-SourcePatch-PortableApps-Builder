# b1r18 — MailCraft v0.16.0 contact-folder compatibility (experimental)

## Apply to the existing b1r17 repository

This is an update-only overlay, not a complete builder. Extract its contents into the repository root, replacing the two files under `scripts/`. Keep the existing workflow, all other patches and existing tests. Add the new test under `tests/`. Do not overwrite your repository with an older full kit. Commit and push these changes using GitHub Desktop.

Run the existing Windows workflow with upstream `v0.16.0`, package revision `b1r18`, all previously used signature and Google features enabled, and **Publish = false**. Expected upstream commit from the failed log: `acc15a98e03ce38340814a9072c7c5dbc269e906`.

## Observed failure and changes

- `logs_126150626094.zip`: 79 Python tests passed. Checkout, portability, signature preview, signature image controls, Google read and two-way bridge patch steps passed. `scripts/google_pim_native_forms_patch.py` failed on the legacy ContactForm field anchor at line 47. Rust compilation was not reached.
- The v0.16.0 upstream form includes `folder: Option<Id>` and a new native contact-folder picker. The updated patch recognizes that exact shape as well as the legacy shape. For the newer form, the Save to selector selects either a Google account or the native MailCraft folder route; the latter retains the upstream Kept in picker. Google is still the default if there is exactly one Google account and no explicit folder. Only Google new-contact commands drop the native folder parameter. A stale Google selection cannot silently fall through to local creation.
- The later b1r13 central command hook also has a verified source change: v0.16.0 inserts file-signature preparation between the old adjacent lines. The revised hook matches either known layout without removing the upstream signature lifecycle for other commands.
- Unrecognized, duplicate, and mixed anchors remain errors. The previously working Google API, delete-confirmation, auto-sync, OAuth, portable data and UI-cleanup patches are not modified.

Upstream source reviewed:
- https://github.com/UCSLabs/mailcraft/releases/tag/v0.16.0
- https://github.com/UCSLabs/mailcraft/blob/acc15a98e03ce38340814a9072c7c5dbc269e906/crates/ui-egui/src/forms.rs
- https://github.com/UCSLabs/mailcraft/blob/acc15a98e03ce38340814a9072c7c5dbc269e906/crates/ui-egui/src/lib.rs

## Validation and limitations

70 local Python regression tests passed on the available b1r17 builder copy, including four added fixture tests. These are source-shape tests, not an actual Rust build or live Google integration test. The exact upstream files were inspected online; the container could not download the complete source tree. Your repository had 79 tests in the previous run, so this overlay intentionally preserves those additional tests. Other upstream source changes or compiler/API incompatibilities may remain, particularly given v0.16.0's broader contact-folder architecture changes.

## Acceptance checklist (after a successful Windows build)

Use a separate portable installation with a backup of the Data folder. Verify Gmail and signature previews, then create a disposable contact using a Google account; edit name and phone, check Google Contacts, and delete with the existing two-step confirmation. Test local and Microsoft folder selection separately if available, checking that records go only to the chosen destination. Test a disposable Calendar appointment's native create/edit/delete; verify it on Google Calendar. Verify Sync Google Now and auto-sync. Only publish after passing these checks. Retain v0.14.0/b1r16 as the confirmed working fallback, including its own data backup. Do not open a migrated mailbox in the older version without checking format compatibility.
