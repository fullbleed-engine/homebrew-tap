# SPDX-License-Identifier: MIT
"""Check the installed command against the published invoice, itinerary and previews."""
import argparse
import json
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

from packages import PROJECT, fetch, load_pins, release_url, releases, require, sha


def verify(manager, binary, assets, output):
    system = {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}[platform.system()]
    machine = platform.machine().lower()
    cpu = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x86_64", "amd64": "x86_64"}[machine]
    pins = load_pins()
    row = releases(pins, assets)[system, cpu]
    samples = row["samples"]
    entry = shutil.which(PROJECT)
    require(entry, f"{PROJECT} missing from PATH")
    path = (binary or Path(entry)).resolve(strict=True)
    digest = sha(path.read_bytes())
    require(digest == row["executable"], "Installed file differs from the published executable")
    expected = f"{PROJECT} {pins['version']} (Fullbleed {pins['engine']})"
    output.mkdir(parents=True, exist_ok=False)

    with tempfile.TemporaryDirectory(prefix="print test ") as work:
        def run(*args, stdin=b"", status=0):
            proc = subprocess.run([entry, *args], cwd=work, input=stdin,
                                  capture_output=True, timeout=60)
            require(proc.returncode == status, f"{args}: {proc.stderr.decode('utf8', 'replace')}")
            return proc.stdout

        require(run("--version").decode().strip() == expected, "Wrong command version")
        help_text = run()
        require(b"fullbleed-print report.html" in help_text and help_text == run("--help"), "First launch")
        require(not any(Path(work).iterdir()), "First launch created files")
        run("demo")
        sample = Path(work) / "fullbleed-demo"
        paths = {"invoice." + suffix: sample / ("invoice." + suffix) for suffix in ("html", "css", "pdf")}
        paths["invoice.png"] = sample / "preview/page-1.png"
        hashes = {}
        for name, path in paths.items():
            hashes[name] = sha(path.read_bytes())
            require(hashes[name] == samples[name], name + " does not match release")
            shutil.copyfile(path, output / name)

        # Text extraction alone can miss a clipped row. Check the rendered proof too.
        ride = fetch(release_url(pins["version"]), "ride-card.html", samples["ride-card.html"], assets)
        run("-", "ride-card.pdf", "--preview", "itinerary", "--dpi", "144", "--max-pages", "1", stdin=ride)
        for src, name in (("ride-card.pdf", "ride-card.pdf"), ("itinerary/page-1.png", "ride-card.png")):
            result = Path(work) / src
            hashes[name] = sha(result.read_bytes())
            require(hashes[name] == samples[name], name + " does not match release")
            shutil.copyfile(result, output / name)

        run("demo", status=1)
        html = paths["invoice.html"].read_bytes()
        css = "fullbleed-demo/invoice.css"
        pdf = paths["invoice.pdf"].read_bytes()
        require(pdf.startswith(b"%PDF-"), "Expected a PDF")
        require(run("-", "-", "--css", css, stdin=html) == pdf, "Piped output differs")
        source = sample / "Order.v2.html"
        source.write_bytes(html)
        run("fullbleed-demo/Order.v2.html", "--css", css)
        require(source.with_suffix(".pdf").read_bytes() == pdf, "One-file output differs")
        run("fullbleed-demo/Order.v2.html", status=1)
        require(source.with_suffix(".pdf").read_bytes() == pdf, "One-file retry overwrote the PDF")
        revised = html.replace(b"Maple &amp; Finch", b"Pine &amp; Oak")
        require(revised != html, "Customer missing")
        paths["invoice.html"].write_bytes(revised)
        run("fullbleed-demo/invoice.html", "revision.pdf", "--css", css, "--max-pages", "1",
            "--preview", "proof")
        for filename, name in (("revision.pdf", "revision.pdf"), ("proof/page-1.png", "revision.png")):
            local = Path(work) / filename
            hashes[name] = sha(local.read_bytes())
            require(hashes[name] != hashes[name.replace("revision", "invoice")], "Edit did not print")
            shutil.copyfile(local, output / name)
        run("-", "revision.pdf", stdin=b"<p>Replacement</p>", status=1)
        require(sha((Path(work) / "revision.pdf").read_bytes()) == hashes["revision.pdf"], "Overwritten")

    report = dict(command=expected, manager=manager, system=system, arch=cpu, archive=row["archive"],
                  executable=digest, hashes=hashes, stdin=True, first_launch=True, one_file=True,
                  refused_overwrite=True)
    (output / "result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manager", choices=("brew", "scoop", "archive", "winget"))
    parser.add_argument("--binary", type=Path, help="Executable behind a package manager shim")
    parser.add_argument("--assets", type=Path, help="Local copy of published release files")
    parser.add_argument("--out", type=Path, default=Path("proof"))
    args = parser.parse_args()
    verify(args.manager, args.binary, args.assets, args.out)
