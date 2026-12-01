"""Source-shape regressions for v0.16.0; fixtures, not a Rust compilation."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/'scripts'/f'{name}.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
native=load('google_pim_native_forms_patch')
main=load('b1r13_main_actions_patch')
# Minimal independent excerpt matching the upstream v0.16.0 source at acc15a98.
FIXTURE='''
mod contact {
    pub struct ContactForm {
        id: Option<Id>,
        /// The contacts folder a new contact goes in, picked (0: On this computer); `None`:
        /// `people.new` puts it by itself, which the picker shows (#1917).
        folder: Option<Id>,
        first: String,
        last: String,
        display: String,
    }
    impl ContactForm {
        pub fn show(&mut self, app: &mut MailApp, ui: &mut Ui) -> bool {
            // A new contact takes the categories of the account it goes to.
            let account = match self.id {
                Some(id) => app.session.mailbox.contact(id).map_or(0, |c| c.origin.account),
                None => destination(&app.session, self.folder).1,
            };
            let categories = app.session.mailbox.categories_of(account).to_vec();
            body(ui, |ui| {
                // Where a new contact goes, where there is more than one place (#1917).
                if self.id.is_none() && !mailcraft_engine::cmd::people::contact_accounts(&app.session.mailbox).is_empty() {
                    row(ui, tl!("Kept in"), |ui| folder_combo(ui, app, &mut self.folder));
                }
                row(ui, tl!("First name"), |ui| {});
            });
            match run.map(|(command, params)| app.execute(command, params)) {
                _ => false,
            }
        }
    }
}
/// The task form.
mod task {
    fn unchanged() {}
}
'''
class ContactFolderCompatibility(unittest.TestCase):
    def test_folder_variant_keeps_native_picker_and_distinct_google_route(self):
        s=native.patch_contact_form(FIXTURE)
        for needle in ['folder: Option<Id>', 'google_destination: Id', 'self.folder.is_none() && google_accounts.len() == 1',
                       'self.google_destination == 0 && !mailcraft_engine::cmd::people::contact_accounts',
                       'folder_combo(ui, app, &mut self.folder)', 'command == "people.new" && self.google_destination != 0',
                       'fields.remove("folder")', 'else if google_new', 'Selected Google account is unavailable',
                       'else { app.execute(command, params) }', 'fn unchanged() {}']:
            self.assertIn(needle,s)
        self.assertEqual(s.count('fields.remove("folder")'),1)
        self.assertLess(s.index('if google_new {'),s.index('fields.remove("folder")'))
    def test_reject_duplicate_unknown_and_mixed(self):
        for bad in [FIXTURE.replace('folder: Option<Id>,','folder: Option<String>,'),FIXTURE+FIXTURE,
                    FIXTURE+native.LEGACY_FIELDS,FIXTURE.replace('folder_combo(ui, app, &mut self.folder)','unknown()'),
                    FIXTURE.replace('mod contact {','mod contact2 {')]:
            with self.subTest():
                with self.assertRaises(RuntimeError): native.patch_contact_form(bad)
    def test_repeat_refused(self):
        with self.assertRaises(RuntimeError): native.patch_contact_form(native.patch_contact_form(FIXTURE))
    def test_main_command_preserves_file_signature_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); p=root/'crates/ui-egui/src/lib.rs'; p.parent.mkdir(parents=True)
            q=p.with_name('google_pim.rs')
            s='''        match self.session.registry.get(id) {
            // Cancel All, while the window has a Send/Receive under way.
        }
        let before: Vec<u64> = self.session.all_composing().map(|c| c.id).collect();
        let signature_change = signature_files::before_command(self, id, &params);
        signature_files::prepare(self);
        let r = self.session.run(id, &params);
        if r.is_ok() {
            signature_files::after_command(self, id, &params, signature_change);
        }
'''
            p.write_text(s);q.write_text('fn google_pim_native_event() {}\nfn google_pim_native_contact() {}')
            result=main.plan(root)[p]
            self.assertEqual(p.read_text(),s)
            self.assertLess(result.index('self.google_pim_main_action(id, &params)'),result.index('signature_files::before_command'))
            for line in s.splitlines()[3:]: self.assertIn(line,result)
            p.write_text(s.replace('signature_files::prepare(self);','unexpected_prepare(self);'))
            with self.assertRaisesRegex(RuntimeError,'central command execution bridge'): main.plan(root)

if __name__=='__main__': unittest.main()
