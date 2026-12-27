from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw
import pypdfium2 as pdfium
from splitter import split, preview, parse_order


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
        self.path.with_suffix("").mkdir()
        existing = self.path.with_suffix("") / "2.pdf"
        existing.write_bytes(b"keep")
        pair = split(self.path, self.folder)
        self.assertEqual(existing.read_bytes(), b"keep")
        self.assertEqual(pair[0], self.folder / "Arkusz Łódź (2)" / "1.pdf")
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

    def test_multipage(self):
        second = self.sheet.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        self.sheet.save(self.path, save_all=True, append_images=[second])
        self.assertEqual(preview(self.path)[1], 2)
        files = split(self.path, self.folder)
        self.assertEqual([p.name for p in files], ["1.pdf", "2.pdf", "3.pdf", "4.pdf"])
        self.check_pair(files[:2])
        self.check_pair(files[3:1:-1])

    def test_invalid_second_page_leaves_no_partial_output(self):
        square = Image.new("RGB", (100, 100))
        self.sheet.save(self.path, save_all=True, append_images=[square])
        with self.assertRaisesRegex(ValueError, "Page 2"):
            split(self.path, self.folder)
        self.assertEqual(list(self.folder.iterdir()), [self.path])

    def test_bad_file(self):
        self.path.write_bytes(b"broken")
        with self.assertRaises(pdfium.PdfiumError):
            split(self.path, self.folder)
        self.assertEqual(list(self.folder.iterdir()), [self.path])

    def test_merge_order_and_repeat(self):
        second = Image.new("RGB", self.sheet.size, "yellow")
        ImageDraw.Draw(second).rectangle((0, 0, 419, 593), fill="lime")
        self.sheet.save(self.path, save_all=True, append_images=[second])
        colors = [(255, 0, 0), (0, 0, 255), (0, 255, 0), (255, 255, 0)]
        for order, expected in [("2, 3, 4, 1", [1, 2, 3, 0]), ("", [0, 1, 2, 3])]:
            output, = split(self.path, self.folder, merge_order=order)
            with pdfium.PdfDocument(str(output)) as doc:
                self.assertEqual(len(doc), 4)
                for i, index in enumerate(expected):
                    page = doc[i]
                    self.assertAlmostEqual(page.get_width() * 25.4 / 72, 210, places=2)
                    pixel = page.render(scale=0.25).to_pil().convert("RGB").getpixel((70, 30))
                    for actual, wanted in zip(pixel, colors[index]):
                        self.assertAlmostEqual(actual, wanted, delta=10)
        self.assertEqual(output.name, f"{self.path.stem}_A4 (2).pdf")
        self.assertEqual(len(list(self.folder.iterdir())), 3)

    def test_order_validation(self):
        for order in ["0,1", "1,1", "1,3", "1,2,", "A,B"]:
            with self.assertRaises(ValueError):
                parse_order(order)
        self.sheet.save(self.path)
        with self.assertRaisesRegex(ValueError, "Expected 2"):
            split(self.path, self.folder, merge_order="2,3,4,1")
        self.assertEqual(list(self.folder.iterdir()), [self.path])
