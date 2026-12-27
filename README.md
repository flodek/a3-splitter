# A3 Splitter

Split every scanned A3 page in one or more PDFs into two portrait A4 files. All processing happens on your computer.

## Quick start

1. Download the ZIP for your computer from [Releases](https://github.com/flodek/a3-splitter/releases). Choose Windows x64, Mac with Apple silicon, or Intel Mac. Extract it and open **A3 Splitter**. The builds are unsigned and not notarized. Windows or macOS may display a warning or block launch.
2. Click **Add PDFs…** to select multiple files (Ctrl on Windows, Command on Mac). You can add more in separate visits or use **Add folder…** to load all PDFs directly inside a folder.
3. Highlight a filename to preview its first sheet. The dashed line marks the cut. Portrait sheets turn clockwise automatically. **Flip 180°** turns every page of the highlighted PDF. **Flip all 180°** turns every listed PDF. The app does not recognize text.
4. Click **Split all & save…** and choose a destination. The app processes every listed file and opens that destination.

For example, a two-page exam.pdf creates an exam folder with 1.pdf (first left), 2.pdf (first right), 3.pdf (second left), and 4.pdf (second right). Each input starts at 1.pdf in its own folder. Existing folders are preserved by adding a suffix such as exam (2). If a page fails, the whole source PDF is skipped and the batch continues.

## Split & Merge

Select **Split & Merge** to create one multi-page PDF per input. For example, exam.pdf becomes exam_A4.pdf. Existing files are preserved. No individual page files are left behind.

Number the halves left to right after rotation. The first sheet gives pages 1 and 2, the second gives 3 and 4, and so on. Enter those numbers in the desired reading order. For example, `2,3,4,1` puts the first left half last. For a 12-page booklet you can enter `2,3,4,1,6,7,10,11,12,9,8,5`.

The same order applies independently to each source. Include each page exactly once. Files with a different page count are skipped and reported. Leave the field blank for normal order with any page count. The app remembers the last successful merge order on this computer when you reopen it and select **Split & Merge**. To reset it, click **Use 1, 2, 3…** and complete a merge.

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
