# A3 Splitter

Turn a single scanned A3 sheet into two portrait A4 PDFs. All processing happens on your computer.

## Quick start

1. Download the ZIP for your computer from [Releases](https://github.com/flodek/a3-splitter/releases). Choose Windows x64, Mac with Apple silicon, or Intel Mac. Extract it and open **A3 Splitter**. The builds are unsigned and not notarized. Windows or macOS may display a warning or block launch.
2. Click **Add PDFs…** and select one or more files. Each PDF should contain one scanned sheet with two pages side by side.
3. Select each filename to check the preview. The dashed line marks the cut. Portrait sheets turn clockwise automatically. If the text is upside down, use **Flip 180°** or **Flip all 180°**. The app does not recognize text.
4. Click **Split & save…** and choose a folder. The app processes every listed file and opens that folder.

For example, exam.pdf becomes exam_1.pdf (left) and exam_2.pdf (right). Existing files are preserved. Repeated names get a number such as exam (2)_1.pdf. A problem with one file does not stop the rest.

## Scan requirements

![A3 layout with two upright A4 pages](A3split.png)

The cut is always at the center. Use a straight, centered scan with both halves facing the same way. The app checks proportions, not physical input dimensions. Outputs are 210 × 297 mm, flattened at about 300 dpi with high-quality JPEG compression. White margins accommodate small differences in proportions. Searchable text layers, links and digital signatures are not carried over.

## Development

Use Python 3.11 with Tk and a virtual environment. From the project folder run

```sh
python -m pip install -r requirements.txt "pyinstaller>=6.15,<7"
python -m unittest -v
python app.py
python build.py
```

Build on the target operating system. Output goes in dist. Pushing a new VERSION on main or running the Build and release workflow manually runs the tests, packages all three platforms, smoke-tests each app and publishes a GitHub release with SHA-256 checksums. Use a fresh version for each release.
