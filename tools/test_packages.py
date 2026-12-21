# SPDX-License-Identifier: MIT
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import packages


class TestPackages(unittest.TestCase):
    def test_download_rejects_damaged_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "verification.json"
            path.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                packages.fetch("", path.name, packages.sha(b"{ }"), path.parent)

    @staticmethod
    def zip_bytes(names):
        with io.BytesIO() as buf:
            with zipfile.ZipFile(buf, "w") as z:
                for name in names:
                    z.writestr("tool/" + name, b"payload")
            return buf.getvalue()

    def test_unexpected_members_and_binary(self):
        names = ["fullbleed-print.exe", "LICENSE", "README.md", "THIRD_PARTY_LICENSES.md", "northstar.html"]
        record = {"executable": packages.sha(b"payload")}
        packages.inspect_archive(self.zip_bytes(names), "tool.zip", record)
        with self.assertRaisesRegex(ValueError, "Unexpected members"):
            packages.inspect_archive(self.zip_bytes(names[:-1]), "tool.zip", record)
        for file in ("../outside", "extra.txt"):
            with self.subTest(file=file), self.assertRaisesRegex(ValueError, "Unexpected members"):
                packages.inspect_archive(self.zip_bytes(names + [file]), "tool.zip", record)
        with self.assertRaisesRegex(ValueError, "Unexpected executable"):
            packages.inspect_archive(self.zip_bytes(names), "tool.zip", {"executable": "0" * 64})

    def test_target_mismatch(self):
        pins = packages.load_pins()
        report = dict(version=pins["version"], engine=pins["engine"], command=packages.PROJECT,
                      commit=pins["source_commit"], targets=[{"target": "arm64"}] * 6)
        payload = json.dumps(report).encode()
        pins["report_sha256"] = packages.sha(payload)
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "verification.json").write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "six distinct targets"):
                packages.releases(pins, Path(directory))


if __name__ == "__main__":
    unittest.main()
