"""Build on the target OS with PyInstaller."""
import sys
from importlib.metadata import distribution
from pathlib import Path
from os import pathsep
import pypdfium2_raw
import PyInstaller.__main__

raw = Path(pypdfium2_raw.__file__).parent
library = "libpdfium.dylib" if sys.platform == "darwin" else "pdfium.dll"
options = [
    "--noconfirm", "--windowed", "--name", "A3 Splitter",
    "--exclude-module", "numpy", "--exclude-module", "pytest",
    "--exclude-module", "IPython", "--exclude-module", "matplotlib",
    "--exclude-module", "scipy", "--exclude-module", "setuptools",
    "--onedir" if sys.platform == "darwin" else "--onefile",
    "--add-binary", f"{raw / library}{pathsep}pypdfium2_raw",
    "--collect-data", "pypdfium2", "--collect-data", "pypdfium2_raw",
]
for name in ("Pillow", "pypdfium2"):
    pkg = distribution(name)
    for file in pkg.files:
        if "licenses" in file.parts:
            options.extend(["--add-data", f"{pkg.locate_file(file)}{pathsep}licenses/{name}"])
PyInstaller.__main__.run(options + ["app.py"])
