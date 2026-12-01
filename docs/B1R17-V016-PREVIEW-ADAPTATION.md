# b1r17 — MailCraft v0.16.0 guarded preview renderer adaptation

Evidence: `logs_126126485607.zip` step 8 fails with `anchor count 0` for the old `let wanted = CHIP_HEIGHT + text; Tile ...` anchor. Source v0.16.0 at https://github.com/UCSLabs/mailcraft/blob/v0.16.0/crates/ui-egui/src/reading/layout.rs uses `let wanted = if label.is_empty() ...` plus `let across`, wrapping and a final `Tile`. `view.rs` in the same tag still has the two `showing_remote` call sites.

Fix: recognize either audited picture-placeholder variant, insert the same preview-only small remote icon shortcut before existing default calculation, and preserve the upstream default logic. Verify all anchors before writing to either file. Stop on unknown/duplicate variants. Unit fixtures model both old/new structures and deliberately malformed variations; passing these does not prove Windows Rust compilation or Google sync.

1. Back up existing MailCraftPortable Data and the last working app build.
2. Replace all builder repository files with this kit. Commit and push.
3. Run GitHub Actions with upstream `v0.16.0`, package revision `b1r17`, `publish=false`, and explicitly enable all needed Google/native form options.
4. If compilation succeeds, test the application separately and verify both manual and 15-minute Google sync and native Add/Edit/Delete before publishing.
5. If another source-drift check fails, inspect the exact step and preserve the existing working build. Never bypass source checks globally.

GitHub Desktop suggested summary: `b1r17: adapt compact signature preview patch to MailCraft v0.16.0`
