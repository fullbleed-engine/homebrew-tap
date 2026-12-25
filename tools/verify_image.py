# SPDX-License-Identifier: MIT
"""Exercise the public, checksum-pinned HTML image on a fresh Linux runner."""
import json
from pathlib import Path
import platform
import subprocess
import tempfile

from packages import PROJECT, fetch, load_pins, release_url, releases, require, sha


def docker(*args, stdin=b"", status=0):
    proc = subprocess.run(["docker", *args], input=stdin, capture_output=True, timeout=90)
    require(proc.returncode == status, f"{args}: {proc.stderr.decode('utf8', 'replace')}")
    if status:
        require(proc.stderr and not proc.stdout, "Failed job returned PDF bytes")
    return proc.stdout


def verify():
    cpu = {"x86_64": "x86_64", "aarch64": "arm64"}[platform.machine()]
    pins = load_pins()
    version = pins["version"]
    url = release_url(version)
    row = releases(pins)["linux", cpu]
    image = row["image"]
    tag = f"{PROJECT}:{version}"
    name = f"{PROJECT}-{version}-docker-{cpu}.tar.gz"
    require(image["tag"] == tag and image["archive"] == name, "Unexpected image metadata")
    data = fetch(url, name, image["sha256"])
    require(len(data) == image["bytes"], "Wrong image archive size")
    require(not docker("image", "ls", "-q", tag).strip(), f"Local tag already exists: {tag}")
    with tempfile.TemporaryDirectory() as work:
        archive = Path(work) / name
        archive.write_bytes(data)
        docker("image", "load", "-i", str(archive))

    info, = json.loads(docker("image", "inspect", tag))
    require(info["Id"] == image["id"], "Wrong image")
    require(info["Config"]["User"] == "10001:10001", "Wrong container user")
    args = ["run", "--rm", "--pull=never", "--network=none", "--read-only"]
    sample = docker(*args, tag, "/examples/ride-card.html", "-")
    invoice = docker(*args, tag, "/examples/northstar.html", "-")
    require(sha(sample) == row["samples"]["ride-card.pdf"], "Itinerary did not match the release")
    require(sha(invoice) == row["samples"]["invoice.pdf"], "Invoice did not match the release")

    html = fetch(url, "ride-card.html", row["samples"]["ride-card.html"])
    require(docker(*args, "-i", tag, stdin=html) == sample, "Piped HTML changed the itinerary")
    revised = html.replace(b"Cedar Loop", b"Cedar Trail").replace(b"10:10", b"10:15")
    require(revised != html, "Missing itinerary heading or time")
    pdf = docker(*args, "-i", tag, stdin=revised)
    require(pdf.startswith(b"%PDF-") and pdf != sample, "Revision missing")
    require(docker(*args, "-i", tag, "-", "-", "--max-pages", "1", stdin=revised) == pdf, "Explicit pipe")
    two = b'<div style="break-after:page">One</div><div>Two</div>'
    docker(*args, "-i", tag, "-", "-", "--max-pages", "1", stdin=two, status=1)
    proof = Path("proof")
    proof.mkdir(exist_ok=True)
    (proof / "docker-revised.pdf").write_bytes(pdf)
    report = dict(tag=tag, id=info["Id"], archive=sha(data), invoice=sha(invoice),
                  itinerary=sha(sample), edited=sha(pdf), page_limit=True)
    (proof / "docker.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report))


if __name__ == "__main__":
    verify()
