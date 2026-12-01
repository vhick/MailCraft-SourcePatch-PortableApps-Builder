#!/usr/bin/env python3
"""MailCraft b1r2: preview-only geometry for small remote signature pictures.

The ordinary reading pane, outgoing MIME, OAuth, contacts/calendar, and PortableApps
profile/launcher remain untouched. Intentionally does NOT fetch web images.
Fail closed on upstream source drift; GitHub Actions compiles the modified source.
"""
from __future__ import annotations
import argparse
from pathlib import Path


def replace_once(path: Path, before: str, after: str) -> None:
    raw = path.read_text(encoding="utf-8")
    count = raw.count(before)
    if count != 1:
        raise RuntimeError(f"Refusing MailCraft source drift: {path}: expected one anchor, got {count}")
    path.write_text(raw.replace(before, after, 1), encoding="utf-8", newline="\n")


def patch(root: Path) -> None:
    layout = root / "crates/ui-egui/src/reading/layout.rs"
    view = root / "crates/ui-egui/src/reading/view.rs"
    if not layout.is_file() or not view.is_file():
        raise RuntimeError("Required MailCraft renderer files were not found; refusing patch")
    # Preflight all source anchors BEFORE mutating either file.
    modifications = [
      (layout, '    remote: bool,\n    /// The message brings its own design for a dark window,',
        '    remote: bool,\n    /// A preview may show small remote image placeholders at their declared size.\n    compact_preview: bool,\n    /// The message brings its own design for a dark window,'),
      (layout, '    pub fn showing_remote(self, remote: bool) -> Laid {\n        Laid { remote, ..self }\n    }',
        '    pub fn showing_remote(self, remote: bool) -> Laid {\n        Laid { remote, ..self }\n    }\n    /// Preview only: keep small externally hosted icons in their declared slots.\n    /// Neither network access nor the message MIME is affected.\n    pub fn compact_preview(self, compact_preview: bool) -> Laid {\n        Laid { compact_preview, ..self }\n    }'),
      (layout, '            remote: self.remote,\n            frame: images::frame(ctx),',
        '            remote: self.remote,\n            compact_preview: self.compact_preview,\n            frame: images::frame(ctx),'),
      (layout, '    remote: bool,\n    frame: u64,',
        '    remote: bool,\n    compact_preview: bool,\n    frame: u64,'),
      # The image-placeholder branch is selected below. MailCraft v0.16 uses a
      # longer label/wrapping layout than v0.14 and must not be overwritten.
      (view, '                    .showing_remote(showing)\n                    .on_light_page(light)',
        '                    .showing_remote(showing)\n                    .compact_preview(matches!(place, Place::Preview))\n                    .on_light_page(light)'),
      (view, '            Laid::new(width).showing_remote(showing).on_light_page(light).sender_dark',
        '            Laid::new(width).showing_remote(showing).compact_preview(matches!(place, Place::Preview)).on_light_page(light).sender_dark'),
    ]
    # Known, audited picture_tile variants. Both insert the same preview-only
    # fast path, leaving the upstream normal-mail placeholder layout intact.
    # A missing, duplicate or mixed variant is a hard stop (no partial writes).
    old_layout = '    let wanted = CHIP_HEIGHT + text;\n    Tile { size: vec2(wanted.min((room - padding).max(CHIP_HEIGHT)), CHIP_HEIGHT), block, padding: None, data: None, label, described, wanted }'
    wrapped_layout = '    let wanted = if label.is_empty() { CHIP_HEIGHT + text } else { (CHIP_HEIGHT + text).max(41.0) };\n    let across = wanted.min((room - padding).max(CHIP_HEIGHT));'
    compact = "    // A signature preview intentionally does not fetch its web images. For a tiny\n    // icon (<48px), however, a 100px-wide label placeholder makes a seven-icon\n    // layout table stack vertically. Keep the source picture's dimensions in\n    // previews, while preserving the safe, blocked-image placeholder. Normal\n    // mail reading, the actual image bytes and outgoing HTML are unchanged.\n    // Keep wide, short banners (for example 500x24) untouched. Only genuinely\n    // small images with two explicit dimensions get compact preview slots.\n    if cx.compact_preview && images::is_remote(src)\n        && asked(width).is_some_and(|w| w <= 48.0)\n        && asked(height).is_some_and(|h| h <= 48.0)\n    {\n        let slot_width = asked(width).unwrap_or(CHIP_HEIGHT).clamp(12.0, 48.0);\n        let slot_height = asked(height).unwrap_or(CHIP_HEIGHT).clamp(12.0, 48.0);\n        return Tile {\n            size: vec2(slot_width.min((room - padding).max(1.0)), slot_height),\n            block,\n            padding: None,\n            data: None,\n            label,\n            described,\n            wanted: slot_width,\n        };\n    }"
    layout_source = layout.read_text(encoding='utf-8')
    old_count = layout_source.count(old_layout)
    wrapped_count = layout_source.count(wrapped_layout)
    if (old_count, wrapped_count) not in ((1, 0), (0, 1)):
        raise RuntimeError(
            'Refusing preview patch: unsupported or ambiguous picture_tile layout '
            f'(legacy={old_count}, wrapped={wrapped_count}); review upstream source changes'
        )
    if old_count:
        # The old branch uses a one-line default tile.
        assert '    let wanted = CHIP_HEIGHT + text;' in old_layout
        chosen = old_layout
    else:
        # v0.16.0: keep its label wrapping and image-loading safeguards.
        # Validate surrounding structure, not just a fortuitous matching line.
        safety = (
            "fn picture_tile<'a>(cx: &mut Cx<'_>, block: &'a Block, room: f32, padding: f32, shown: bool)",
            '    let asked = |v: &Option<u16>| v.map(f32::from).filter(|v| *v >= 1.0);',
            '    let small = width.is_some_and(|w| w <= 48) || height.is_some_and(|h| h <= 48);',
            '    let mut tall = CHIP_HEIGHT;',
            '    Tile { size: vec2(across, tall), block, padding: None, data: None, label, described, wanted }',
        )
        if any(layout_source.count(fragment) != 1 for fragment in safety):
            raise RuntimeError('Refusing preview patch: wrapped-placeholder safety structure changed')
        chosen = wrapped_layout
    modifications.insert(4, (layout, chosen, compact + '\n' + chosen))
    for path, before, after in modifications:
        count = path.read_text(encoding='utf-8').count(before)
        if count != 1:
            raise RuntimeError(f"Refusing preview patch: {path.name}: anchor count {count}, need one: {before[:80]!r}")
    for path, before, after in modifications:
        replace_once(path, before, after)
    print("PREVIEW-PATCHED: small remote icon slots in Place::Preview only; mail/OAuth unchanged")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    args = parser.parse_args()
    patch(args.source)
