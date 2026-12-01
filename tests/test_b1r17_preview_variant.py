"""MailCraft b1r17: preview patch supports audited v0.14 and v0.16 image layouts."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

SRC = Path(__file__).resolve().parents[1] / 'scripts' / 'preview_patch.py'
spec = importlib.util.spec_from_file_location('preview_r17', SRC)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

OLD = """    let wanted = CHIP_HEIGHT + text;
    Tile { size: vec2(wanted.min((room - padding).max(CHIP_HEIGHT)), CHIP_HEIGHT), block, padding: None, data: None, label, described, wanted }"""
NEW = """    let wanted = if label.is_empty() { CHIP_HEIGHT + text } else { (CHIP_HEIGHT + text).max(41.0) };
    let across = wanted.min((room - padding).max(CHIP_HEIGHT));"""
SAFETY = """fn picture_tile<'a>(cx: &mut Cx<'_>, block: &'a Block, room: f32, padding: f32, shown: bool)
    let asked = |v: &Option<u16>| v.map(f32::from).filter(|v| *v >= 1.0);
    let small = width.is_some_and(|w| w <= 48) || height.is_some_and(|h| h <= 48);
"""
TAIL = """    let mut tall = CHIP_HEIGHT;
    Tile { size: vec2(across, tall), block, padding: None, data: None, label, described, wanted }"""
LAYOUT = """    remote: bool,
    /// The message brings its own design for a dark window,
    pub fn showing_remote(self, remote: bool) -> Laid {
        Laid { remote, ..self }
    }
            remote: self.remote,
            frame: images::frame(ctx),
    remote: bool,
    frame: u64,
"""
VIEW = """                    .showing_remote(showing)
                    .on_light_page(light)
            Laid::new(width).showing_remote(showing).on_light_page(light).sender_dark"""

class VariantTests(unittest.TestCase):
    def root(self, td, variant):
        base = Path(td)
        layout = base/'crates/ui-egui/src/reading/layout.rs'
        layout.parent.mkdir(parents=True)
        layout.write_text(LAYOUT + (SAFETY + NEW + '\n' + TAIL if variant == 'wrapped' else OLD), encoding='utf-8')
        view = base/'crates/ui-egui/src/reading/view.rs'
        view.write_text(VIEW, encoding='utf-8')
        return base, layout, view

    def test_legacy(self):
        with TemporaryDirectory() as td:
            base, layout, view = self.root(td, 'old')
            mod.patch(base)
            patched = layout.read_text()
            self.assertIn('cx.compact_preview && images::is_remote(src)', patched)
            self.assertIn(OLD, patched)
            self.assertIn('.compact_preview(matches!(place, Place::Preview))', view.read_text())
            self.assertEqual(patched.count('if cx.compact_preview'), 1)

    def test_wrapped_v016(self):
        with TemporaryDirectory() as td:
            base, layout, view = self.root(td, 'wrapped')
            mod.patch(base)
            patched = layout.read_text()
            self.assertIn(NEW, patched)
            self.assertIn(TAIL, patched)
            self.assertIn('cx.compact_preview && images::is_remote(src)', patched)
            self.assertEqual(patched.count('if cx.compact_preview'), 1)

    def test_unknown_variant_fail_without_writes(self):
        with TemporaryDirectory() as td:
            base, layout, view = self.root(td, 'wrapped')
            before = layout.read_text().replace(NEW, NEW.replace('41.0', '43.0'))
            layout.write_text(before)
            old_view = view.read_text()
            with self.assertRaisesRegex(RuntimeError, 'unsupported or ambiguous'):
                mod.patch(base)
            self.assertEqual(layout.read_text(), before)
            self.assertEqual(view.read_text(), old_view)

    def test_ambiguous_variant_fail_without_writes(self):
        with TemporaryDirectory() as td:
            base, layout, view = self.root(td, 'wrapped')
            before = layout.read_text() + '\n' + OLD
            layout.write_text(before)
            with self.assertRaisesRegex(RuntimeError, 'unsupported or ambiguous'):
                mod.patch(base)
            self.assertEqual(layout.read_text(), before)
            self.assertNotIn('compact_preview', view.read_text())

    def test_wrapped_safety_fail_without_writes(self):
        with TemporaryDirectory() as td:
            base, layout, view = self.root(td, 'wrapped')
            before = layout.read_text().replace('let mut tall = CHIP_HEIGHT;', 'let mut tall = 12.0;')
            layout.write_text(before)
            with self.assertRaisesRegex(RuntimeError, 'safety structure changed'):
                mod.patch(base)
            self.assertEqual(layout.read_text(), before)
            self.assertNotIn('compact_preview', view.read_text())

if __name__ == '__main__':
    unittest.main()
