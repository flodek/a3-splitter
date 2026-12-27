from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw
import pypdfium2 as pdfium
from splitter import split, render


class SplitTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.path = self.folder / "Arkusz Łódź.pdf"
        self.sheet = Image.new("RGB", (840, 594), "white")
        draw = ImageDraw.Draw(self.sheet)
        draw.rectangle((0, 0, 419, 200), fill="red")
        draw.rectangle((420, 0, 839, 200), fill="blue")

    def check_pair(self, files):
        for i, path in enumerate(files):
            with pdfium.PdfDocument(str(path)) as doc:
                self.assertEqual(len(doc), 1)
                page = doc[0]
                for units, mm in zip(page.get_size(), (210, 297)):
                    self.assertAlmostEqual(units * 25.4 / 72, mm, places=2)
                image = page.render(scale=0.25).to_pil().convert("RGB")
                pixel = image.getpixel((70, 30))
                self.assertGreater(pixel[i*2], 230)
                self.assertLess(pixel[2-i*2], 20)
                self.assertGreater(min(image.getpixel((70, 180))), 230)

    def test_batch_and_collision(self):
        self.sheet.save(self.path)
        existing = self.folder / "Arkusz Łódź_2.pdf"
        existing.write_bytes(b"keep")
        pair = split(self.path, self.folder)
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assertEqual(pair[0].name, "Arkusz Łódź (2)_1.pdf")
        self.check_pair(pair)
        portrait = self.folder / "portrait.pdf"
        self.sheet.rotate(-90, expand=True).save(portrait)
        self.check_pair(split(portrait, self.folder, True))

    def test_rotation_metadata(self):
        self.sheet.rotate(90, expand=True).save(self.path)
        rotated = self.folder / "rotated.pdf"
        with pdfium.PdfDocument(str(self.path)) as doc:
            doc[0].set_rotation(90)
            doc.save(str(rotated))
        self.check_pair(split(rotated, self.folder))

    def test_multipage_and_bad_file(self):
        self.sheet.save(self.path, save_all=True, append_images=[self.sheet])
        with self.assertRaisesRegex(ValueError, "exactly one"):
            render(self.path, 440)
        self.path.write_bytes(b"broken")
        with self.assertRaises(pdfium.PdfiumError):
            split(self.path, self.folder)
        self.assertEqual(list(self.folder.iterdir()), [self.path])
