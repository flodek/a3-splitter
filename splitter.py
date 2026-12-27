"""Split each scanned sheet into two independent, flattened A4 PDFs."""
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import ImageOps
import pypdfium2 as pdfium


def render(doc, index, width, flipped):
    page = doc[index]
    try:
        w, h = page.get_size()
        if min(w, h) <= 0 or not 1.30 <= max(w, h) / min(w, h) <= 1.53:
            raise ValueError(f"Page {index + 1} does not have A3 proportions.")
        angle = (90 if h > w else 0) + (180 if flipped else 0)
        bitmap = page.render(scale=width / max(w, h), rotation=angle)
        try:
            return bitmap.to_pil().convert("RGB")
        finally:
            bitmap.close()
    finally:
        page.close()


def preview(path, flipped=False):
    with pdfium.PdfDocument(str(path)) as doc:
        return render(doc, 0, 440, flipped), len(doc)


def save_sheet(sheet, folder, index):
    w, h = sheet.size
    target = (2480, 3508)
    dpi = (target[0] * 25.4 / 210, target[1] * 25.4 / 297)
    for side, (left, right) in enumerate(((0, w // 2), (w // 2, w)), start=1):
        with sheet.crop((left, 0, right, h)) as half:
            with ImageOps.pad(half, target, color="white") as page:
                page.save(folder / f"{2 * index + side}.pdf", dpi=dpi,
                          quality=96, subsampling=0)


def split(path, folder, flipped=False, progress=None):
    # Stage a whole document before making its numbered pages visible.
    with TemporaryDirectory(dir=folder) as temp:
        with pdfium.PdfDocument(str(path)) as doc:
            count = len(doc)
            if not count:
                raise ValueError("This PDF has no pages.")
            for index in range(count):
                if progress:
                    progress(index + 1, count)
                with render(doc, index, 4960, flipped) as sheet:
                    save_sheet(sheet, Path(temp), index)

        stem = path.stem.rstrip(" .") or "Scans"
        output = folder / stem
        number = 1
        while output.exists() or output.is_symlink():
            number += 1
            output = folder / f"{stem} ({number})"
        Path(temp).rename(output)
        return [output / f"{i}.pdf" for i in range(1, count * 2 + 1)]
