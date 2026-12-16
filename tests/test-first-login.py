import json
from pathlib import Path
import runpy
import stat
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "packages/sysvoid-branding/usr/share/sysvoid"
accounts = runpy.run_path(str(BRAND / "accounts.py"))
apps = runpy.run_path(str(BRAND / "app_choices.py"))
themes = runpy.run_path(str(ROOT / "packages/sysvoid-control/usr/bin/sysvoid-themes"))


class FirstLogin(unittest.TestCase):
    def test_queue(self):
        self.assertEqual(accounts["validate"]("tom\nlee-1"), ["tom", "lee-1"])
        for names in ("tom\ntom", "tom:admin", "--admin", "tom bob", "tom\n\nlee", "a" * 33,
                      "\n".join("user" + str(i) for i in range(13))):
            with self.assertRaises(ValueError):
                accounts["validate"](names)

    def test_no_symlink_handoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "input").write_text("tom")
            (folder / "link").symlink_to(folder / "input")
            with self.assertRaises(OSError):
                accounts["stage"](folder / "link", folder / "pending")
            self.assertFalse((folder / "pending").exists())

    def test_password_at_login_only_on_new_standard_account(self):
        create = accounts["create"]
        path = "/org/freedesktop/Accounts/User1001"
        bus = Mock(return_value=json.dumps({"data": [path]}))
        with patch.dict(create.__globals__, call=bus, exists=lambda name: True):
            with self.assertRaises(ValueError):
                create("existing")
            bus.assert_not_called()
        with patch.dict(create.__globals__, call=bus, exists=lambda name: False), patch(
                "pwd.getpwnam", return_value=Mock(pw_uid=1001)):
            create("tom")
        self.assertEqual(bus.call_args_list[0].args[-5:], ("CreateUser", "ssi", "tom", "tom", "0"))
        self.assertEqual(bus.call_args.args, (path, "org.freedesktop.Accounts.User", "SetPasswordMode", "i", "1"))

    def test_location_search(self):
        cities = themes["cities"]
        rows = [{"name": "Springfield", "admin1": state, "latitude": 40, "longitude": -89}
                for state in ("Ohio", "Illinois")]
        request = Mock(return_value={"results": rows})
        with patch.dict(cities.__globals__, request=request):
            self.assertEqual(cities("Springfield, IL"), [("Springfield, Illinois", 40, -89)])
            self.assertEqual(request.call_args.kwargs["name"], "Springfield")
            cities("02108")
            self.assertEqual(request.call_args.kwargs["name"], "02108")
            self.assertEqual(request.call_args.kwargs["countryCode"], "US")

    def test_shortcuts_private_and_existing_files_preserved(self):
        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.run"):
            desktop = Path(tmp)
            apps["shortcut"]("vlc", desktop)
            path = desktop / "sysvoid-vlc.desktop"
            self.assertIn("Exec=/usr/bin/vlc", path.read_text())
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
            path.write_text("my shortcut")
            with self.assertRaises(ValueError):
                apps["shortcut"]("vlc", desktop)
            self.assertEqual(path.read_text(), "my shortcut")

    def test_reject_unknown_app(self):
        with self.assertRaises(ValueError):
            apps["install"](["--unknown"])

    def test_installer_order(self):
        script = (ROOT / "scripts/build-installer.sh").read_text()
        self.assertIn("identity(IdentityPage.new)", script)
        self.assertIn("extraUsers(ExtraUsersPage.new, required: true)", script)
        self.assertIn("accounts.py", (ROOT / "theme/curtin-hooks.sh").read_text())


if __name__ == "__main__":
    unittest.main()
