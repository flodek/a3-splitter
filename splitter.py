"""Split each scanned sheet into two independent, flattened A4 PDFs."""
from pathlib import Path
from shutil import copyfileobj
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


def parse_order(text):
    if not text.strip():
        return []
    try:
        order = [int(item.strip()) for item in text.split(",")]
    except ValueError:
        raise ValueError("Separate page numbers with commas, e.g. 2, 3, 4, 1.") from None
    if sorted(order) != list(range(1, len(order) + 1)):
        raise ValueError("Use each page number from 1 to the last page exactly once.")
    return order


def merge_pages(temp, order, folder, stem):
    staged = temp / "merged.pdf"
    with pdfium.PdfDocument.new() as merged:
        for number in order:
            with pdfium.PdfDocument(str(temp / f"{number}.pdf")) as source:
                merged.import_pages(source)
        merged.save(str(staged))
    number = 1
    while True:
        suffix = "" if number == 1 else f" ({number})"
        output = folder / f"{stem}_A4{suffix}.pdf"
        try:
            stream = output.open("xb")
        except FileExistsError:
            number += 1
            continue
        try:
            with stream, staged.open("rb") as source:
                copyfileobj(source, stream)
        except OSError:
            output.unlink()
            raise
        return [output]


def split(path, folder, flipped=False, progress=None, merge_order=None):
    # Stage a whole document before making its numbered pages visible.
    with TemporaryDirectory(dir=folder) as temp:
        with pdfium.PdfDocument(str(path)) as doc:
            count = len(doc)
            if not count:
                raise ValueError("This PDF has no pages.")
            if merge_order is not None:
                order = parse_order(merge_order) or range(1, 2 * count + 1)
                if len(order) != 2 * count:
                    raise ValueError(f"Expected {2 * count} A4 pages in the order, got {len(order)}.")
            for index in range(count):
                if progress:
                    progress(index + 1, count)
                with render(doc, index, 4960, flipped) as sheet:
                    save_sheet(sheet, Path(temp), index)

        stem = path.stem.rstrip(" .") or "Scans"
        if merge_order is not None:
            return merge_pages(Path(temp), order, folder, stem)
        output = folder / stem
        number = 1
        while output.exists() or output.is_symlink():
            number += 1
            output = folder / f"{stem} ({number})"
        Path(temp).rename(output)
        return [output / f"{i}.pdf" for i in range(1, count * 2 + 1)]
