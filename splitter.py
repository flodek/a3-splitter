"""Split the displayed sheet into two independent, flattened A4 scans."""
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps
import pypdfium2 as pdfium


def render(path, width, flipped=False):
    with pdfium.PdfDocument(str(path)) as doc:
        if len(doc) != 1:
            raise ValueError("Choose a PDF with exactly one page.")
        page = doc[0]
        w, h = page.get_size()
        if min(w, h) <= 0 or not 1.30 <= max(w, h) / min(w, h) <= 1.53:
            raise ValueError("Expected an A3-shaped sheet. Check the scan dimensions.")
        angle = (90 if h > w else 0) + (180 if flipped else 0)
        bitmap = page.render(scale=width / max(w, h), rotation=angle)
        try:
            return bitmap.to_pil().convert("RGB")
        finally:
            bitmap.close()


def split(path, folder, flipped=False):
    # Rendering removes the opposite half entirely, even in a PDF editor.
    sheet = render(path, 4960, flipped)
    w, h = sheet.size
    target = (2480, 3508)
    dpi = (target[0] * 25.4 / 210, target[1] * 25.4 / 297)
    with TemporaryDirectory(dir=folder) as temp:
        parts = []
        for i, (left, right) in enumerate(((0, w // 2), (w // 2, w))):
            half = sheet.crop((left, 0, right, h))
            page = ImageOps.pad(half, target, color="white")
            part = Path(temp) / f"{i}.pdf"
            page.save(part, dpi=dpi, quality=96, subsampling=0)
            parts.append(part)

        number = 1
        while True:
            suffix = "" if number == 1 else f" ({number})"
            outputs = [folder / f"{path.stem}{suffix}_{i}.pdf" for i in (1, 2)]
            created = []
            try:
                for source, dest in zip(parts, outputs):
                    with dest.open("xb") as stream:
                        created.append(dest)
                        stream.write(source.read_bytes())
                return outputs
            except OSError as error:
                for dest in created:
                    dest.unlink()
                if not isinstance(error, FileExistsError):
                    raise
                number += 1
