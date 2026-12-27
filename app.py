import os
import subprocess
import sys
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from PIL import ImageTk, Image
from splitter import parse_order, preview, split


def settings_path():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path.home() / "Library" / "Application Support"
    return base / "A3 Splitter" / "merge-order.txt"


def load_order(path):
    try:
        text = path.read_text(encoding="utf-8").strip()
        parse_order(text)
        return text
    except (OSError, ValueError):
        return ""


def show_folder(folder):
    if sys.platform == "win32":
        os.startfile(folder)
    else:
        subprocess.Popen(["open", str(folder)])


class App:
    def __init__(self, root, settings=None):
        self.root = root
        self.settings = settings or settings_path()
        self.merge = tk.BooleanVar(root, False)
        self.order = tk.StringVar(root, load_order(self.settings))
        # PDFium calls must be serialized, including preview requests.
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.files = {}
        self.busy = False
        self.request = 0
        root.title("A3 Splitter")
        root.minsize(800, 555)
        frame = ttk.Frame(root, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="A3 Splitter", font=("Helvetica", 22, "bold")).pack(anchor="w")
        modes = ttk.Frame(frame)
        modes.pack(fill="x", pady=(8, 0))
        self.options = []
        for value, label in [(False, "Split — separate A4 files"), (True, "Split & Merge — one PDF per source")]:
            radio = ttk.Radiobutton(modes, text=label, variable=self.merge,
                                    value=value, command=self.update_mode)
            radio.pack(side="left", padx=(0, 20))
            self.options.append(radio)
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=6)
        ttk.Label(row, text="Merge order").pack(side="left")
        self.entry = ttk.Entry(row, textvariable=self.order)
        self.entry.pack(side="left", fill="x", expand=True, padx=8)
        self.reset = ttk.Button(row, text="Use 1, 2, 3…", command=lambda: self.order.set(""))
        self.reset.pack(side="right")
        self.options.extend([self.entry, self.reset])
        ttk.Label(frame, text="Enter each A4 page once (e.g. 2, 3, 4, 1). Leave blank for left then right on every sheet.").pack(anchor="w")
        tools = ttk.Frame(frame)
        tools.pack(fill="x", pady=12)
        self.buttons = []
        for title, action in [("Add PDFs…", self.add), ("Add folder…", self.add_folder),
                              ("Remove", self.remove),
                              ("Clear all", self.clear), ("Flip 180°", self.flip),
                              ("Flip all 180°", self.flip_all)]:
            button = ttk.Button(tools, text=title, command=action)
            button.pack(side="left", padx=(0, 5))
            self.buttons.append(button)
        body = ttk.Frame(frame)
        body.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(body, width=466, height=337, bg="#e5edf1", highlightthickness=0)
        self.canvas.pack(side="right", padx=(14, 0))
        scroll = ttk.Scrollbar(body)
        scroll.pack(side="right", fill="y")
        self.listbox = tk.Listbox(body, exportselection=False, activestyle="none",
                                  yscrollcommand=scroll.set, selectbackground="#11665e")
        self.listbox.pack(fill="both", expand=True)
        scroll.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self.preview)
        footer = ttk.Frame(frame)
        footer.pack(fill="x", pady=(16, 0))
        self.save = ttk.Button(footer, text="Split all & save…", command=self.start)
        self.save.pack(side="right")
        self.status = ttk.Label(footer)
        self.status.pack(side="left")
        self.update_mode()
        self.refresh()

    def update_mode(self):
        for widget in (self.entry, self.reset):
            widget.config(state="normal" if self.merge.get() else "disabled")
        self.save.config(text="Split & Merge…" if self.merge.get() else "Split all & save…")

    def selected(self):
        return next(iter(self.listbox.curselection()), 0)

    def refresh(self, index=0):
        self.listbox.delete(0, "end")
        for path, flipped in self.files.items():
            self.listbox.insert("end", ("↻  " if flipped else "   ") + path.name)
        if self.files:
            index = min(index, len(self.files) - 1)
            self.listbox.selection_set(index)
            self.listbox.see(index)
        state = "normal" if self.files else "disabled"
        for button in self.buttons[2:] + [self.save]:
            button.config(state=state)
        n = len(self.files)
        self.status.config(text=f"PDFs ready to split: {n}" if n else "Add one or more PDF files to begin.")
        self.preview()

    def add(self):
        paths = filedialog.askopenfilenames(title="Choose one or more PDFs",
                                            filetypes=[("PDF", ("*.pdf", "*.PDF"))])
        self.add_paths([Path(path) for path in paths])

    def add_folder(self):
        folder = filedialog.askdirectory(title="Add every PDF in this folder", mustexist=True)
        if not folder:
            return
        try:
            paths = sorted(p for p in Path(folder).iterdir()
                           if p.suffix.lower() == ".pdf" and p.is_file())
        except OSError as error:
            messagebox.showerror("Cannot read folder", str(error))
            return
        if not paths:
            messagebox.showinfo("No PDFs", "No PDFs found directly in this folder.")
        self.add_paths(paths)

    def add_paths(self, paths):
        if paths:
            for path in paths:
                self.files.setdefault(path, False)
            self.refresh(list(self.files).index(paths[0]))

    def remove(self):
        i = self.selected()
        del self.files[list(self.files)[i]]
        self.refresh(i)

    def clear(self):
        self.files.clear()
        self.refresh()

    def flip(self):
        i = self.selected()
        path = list(self.files)[i]
        self.files[path] = not self.files[path]
        self.refresh(i)

    def flip_all(self):
        for path in self.files:
            self.files[path] = not self.files[path]
        self.refresh(self.selected())

    def preview(self, event=None):
        if self.busy:
            return
        self.request += 1
        token = self.request
        c = self.canvas
        c.delete("all")
        if not self.files:
            for x, label in [(28, "1"), (239, "2")]:
                c.create_rectangle(x, 22, x+199, 300, fill="white", outline="#afc7cc")
                c.create_text(x+100, 160, text="A4", fill="#11665e", font=("Helvetica", 22, "bold"))
                c.create_text(x+100, 260, text=label)
            c.create_text(233, 319, text="Left page first   •   Right page second")
            return
        path = list(self.files)[self.selected()]
        task = self.worker.submit(preview, path, self.files[path])

        def draw():
            if token != self.request:
                return
            if not task.done():
                self.root.after(40, draw)
                return
            if task.exception():
                c.create_text(233, 162, width=390, text=str(task.exception()))
                return
            image, pages = task.result()
            image.thumbnail((440, 300))
            self.photo = ImageTk.PhotoImage(image)
            c.create_image(233, 156, image=self.photo)
            c.create_line(233, 6, 233, 306, fill="#cf4a21", width=2, dash=(5, 3))
            c.create_text(233, 320, text=f"Page 1 of {pages}   •   {2*pages} A4 pages   •   Flip applies to all pages")
        draw()

    def start(self):
        if self.merge.get():
            try:
                parse_order(self.order.get())
            except ValueError as error:
                messagebox.showerror("Check merge order", str(error))
                self.entry.focus_set()
                return
        title = "Save merged PDFs here" if self.merge.get() else "Create one folder per PDF here"
        folder = filedialog.askdirectory(title=title, mustexist=True)
        if not folder:
            return
        self.run_batch(Path(folder))

    def run_batch(self, folder, open_result=show_folder):
        self.busy = True
        order = self.order.get().strip() if self.merge.get() else None
        for button in self.buttons + self.options + [self.save, self.listbox]:
            button.config(state="disabled")
        jobs = iter(self.files.items())
        errors = []
        count = 0
        saved = 0

        def advance():
            nonlocal count
            if count == len(self.files):
                self.busy = False
                self.listbox.config(state="normal")
                for button in self.buttons[:2] + self.options:
                    button.config(state="normal")
                self.update_mode()
                self.refresh(self.selected())
                if saved and order is not None:
                    try:
                        self.settings.parent.mkdir(parents=True, exist_ok=True)
                        self.settings.write_text(order, encoding="utf-8")
                    except OSError as error:
                        messagebox.showwarning("PDFs saved", f"Could not remember the order: {error}")
                self.status.config(text=f"Saved {saved} A4 files   •   {len(errors)} source PDFs skipped")
                if errors:
                    messagebox.showwarning("Skipped files", "\n".join(errors[:10]) +
                                           (f"\n… and {len(errors)-10} more" if len(errors)>10 else ""))
                if saved:
                    open_result(folder)
                return
            path, flipped = next(jobs)
            count += 1
            progress = ""

            def report(page, total):
                nonlocal progress
                progress = f"   •   Page {page} of {total}"

            task = self.worker.submit(split, path, folder, flipped, report, order)

            def poll():
                nonlocal saved
                if not task.done():
                    self.status.config(text=f"PDF {count} of {len(self.files)}{progress}")
                    self.root.after(75, poll)
                    return
                if task.exception():
                    errors.append(f"{path.name} — {task.exception()}")
                else:
                    saved += len(task.result())
                advance()
            poll()
        advance()


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    if "--smoke-test" in sys.argv:
        try:
            from tempfile import TemporaryDirectory
            with TemporaryDirectory() as folder:
                path = Path(folder) / "sheet.pdf"
                sheet = Image.new("RGB", (420, 297), "white")
                sheet.save(path, save_all=True, append_images=[sheet])
                other = Path(folder) / "other.pdf"
                sheet.save(other)
                app.add_paths([path, other])
                app.run_batch(Path(folder), open_result=lambda _: None)
                while app.busy:
                    root.update()
                for source, count in [(path, 4), (other, 2)]:
                    assert {p.name for p in source.with_suffix("").iterdir()} == {
                        f"{i}.pdf" for i in range(1, count + 1)}
                app.settings = Path(folder) / "test-settings.txt"
                app.clear()
                app.add_paths([path])
                app.merge.set(True)
                app.update_mode()
                app.order.set("2,3,4,1")
                app.run_batch(Path(folder), open_result=lambda _: None)
                while app.busy:
                    root.update()
                assert (Path(folder) / "sheet_A4.pdf").is_file()
                assert load_order(app.settings) == "2,3,4,1"
                app.worker.shutdown()
            Path(sys.argv[-1]).write_text("ok")
        finally:
            root.destroy()
    else:
        root.mainloop()
