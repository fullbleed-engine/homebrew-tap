# Fullbleed Print

[![Native installation tests](https://github.com/fullbleed-engine/homebrew-tap/actions/workflows/install.yml/badge.svg)](https://github.com/fullbleed-engine/homebrew-tap/actions/workflows/install.yml)

Print HTML and CSS to PDF with a single native command. Start from the
[Northstar invoice](https://github.com/fullbleed-engine/fullbleed-official/releases/download/fullbleed-print-v0.3.1/invoice.pdf)
or a local file. The command includes the print engine and fonts and can work offline.

## macOS and Linux

With [Homebrew](https://brew.sh/) on Apple silicon, Intel or 64-bit Linux (x86_64 or ARM64), run

```sh
brew install fullbleed-engine/tap/fullbleed-print
```

## Windows

With [Scoop](https://scoop.sh/) on x64 or ARM64, add the bucket once, then install.

```powershell
scoop bucket add fullbleed https://github.com/fullbleed-engine/homebrew-tap
scoop install fullbleed/fullbleed-print
```

The Homebrew and Scoop package definitions live in this Fullbleed-maintained repository.
They select the [native release](https://github.com/fullbleed-engine/fullbleed-official/releases/tag/fullbleed-print-v0.3.1)
for your machine and check its SHA-256. The prebuilt files are unsigned.
[Inspect the Homebrew formula](Formula/fullbleed-print.rb) or
[inspect the Scoop manifest](bucket/fullbleed-print.json) before installing.

## Make your first PDF

Print a trusted file with `fullbleed-print report.html`. Open `report.pdf`
in the same folder. To revise it, use `fullbleed-print report.html revised.pdf`.
Run `fullbleed-print` without arguments to see the options.

[Download the one-file invoice](https://github.com/fullbleed-engine/fullbleed-official/releases/download/fullbleed-print-v0.3.1/northstar.html)
and run `fullbleed-print northstar.html`. For separate HTML, CSS and a PNG preview,
run this in an empty directory.

```sh
fullbleed-print demo
```

Open `fullbleed-demo/invoice.pdf` or `fullbleed-demo/preview/page-1.png`.
Change the customer name in `fullbleed-demo/invoice.html` and edit the
colors in `fullbleed-demo/invoice.css`. To print a copy and preview it, run

```sh
fullbleed-print fullbleed-demo/invoice.html revision.pdf --css fullbleed-demo/invoice.css --max-pages 1 --preview proof
```

The command refuses to overwrite files. Choose a new PDF name and preview folder on the next run.

[Print your own HTML and CSS](https://docs.fullbleed.dev/guides/html-to-pdf-cli/) ·
[Use Pandoc to read Markdown, Word or OpenDocument](https://docs.fullbleed.dev/guides/pandoc-pdf/) ·
[Build the command from source](https://github.com/fullbleed-engine/fullbleed-official/tree/fullbleed-print-v0.3.1/packages/fullbleed-print)

## Print a schedule or use Docker

[Download the A5 ride card](https://github.com/fullbleed-engine/fullbleed-official/releases/download/fullbleed-print-v0.3.1/ride-card.html)
and edit the stops in HTML. Run the command below and check the last row in
`ride-pages/page-1.png`.

```sh
fullbleed-print ride-card.html --max-pages 1 --preview ride-pages --dpi 144
```

[Open the sample PDF](https://github.com/fullbleed-engine/fullbleed-official/releases/download/fullbleed-print-v0.3.1/ride-card.pdf) ·
[Print with a Docker image](https://github.com/fullbleed-engine/fullbleed-official/tree/fullbleed-print-v0.3.1/packages/fullbleed-print#print-html-with-docker)

## Update or remove

For Homebrew, run `brew update` and `brew upgrade fullbleed-engine/tap/fullbleed-print`.
To remove it, run `brew uninstall fullbleed-engine/tap/fullbleed-print`.
For Scoop, run `scoop update` and `scoop update fullbleed-print`.
To remove it, run `scoop uninstall fullbleed-print`.

## Maintaining the packages

Use Python 3.11 or later. Set the release version, engine, source commit and
published `verification.json` digest in [release.json](release.json). Check these
against the upstream tagged source and GitHub release assets before regenerating.

```sh
python tools/packages.py --write
python tools/packages.py
python -m unittest discover -s tools
```

Review the generated definitions and refresh the versioned links in this
README. The [WinGet files](winget) are for testing and submitting a new
version to the community repository. Their presence here does not indicate
catalog availability. The WinGet test runs on disposable Windows runners
with local manifests enabled for the duration of the test.

CI checks the six archives, installs the command, compares the invoice
and itinerary PDFs and previews to the release, tests an edit and removes
the package. The Linux jobs also load both published Docker archives on
their corresponding architectures. The workflow
retains the PDFs, previews and file hashes for 14 days.
