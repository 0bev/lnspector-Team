from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import webbrowser

APP_NAME = "3EN ADDONS TEAM"
STUDIO_URL = "https://threeen-fight.onrender.com/addons"
APPDATA = Path(os.environ.get("APPDATA", Path.home())) / "3EN-Addons-Team"
BACKUP_DIR = APPDATA / "backups"
MAX_ARCHIVE_BYTES = 250 * 1024 * 1024
MAX_UNPACKED_BYTES = 700 * 1024 * 1024


def safe_member_name(name: str) -> PurePosixPath:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or not path.parts or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"مسار غير آمن داخل ZIP: {name}")
    if path.parts[0].endswith(":"):
        raise ValueError(f"مسار غير آمن داخل ZIP: {name}")
    return path


def inspect_resource_zip(archive_path: Path) -> tuple[str, int]:
    if archive_path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("حجم ملف ZIP أكبر من الحد المسموح (250 MB).")
    with zipfile.ZipFile(archive_path) as archive:
        entries = archive.infolist()
        total = sum(item.file_size for item in entries)
        if total > MAX_UNPACKED_BYTES:
            raise ValueError("الحجم بعد فك الضغط يتجاوز 700 MB.")
        safe_entries = []
        for item in entries:
            member = safe_member_name(item.filename.rstrip("/")) if item.filename.rstrip("/") else None
            if member:
                safe_entries.append((item, member))
            mode = (item.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise ValueError("ملفات الروابط الرمزية غير مسموحة داخل الحزمة.")
            if item.flag_bits & 0x1:
                raise ValueError("الحزم المشفرة بكلمة مرور غير مدعومة.")
        manifests = [p for _, p in safe_entries if p.name.lower() == "fxmanifest.lua"]
        if not manifests:
            raise ValueError("هذه الحزمة ليست مورد FiveM جاهزًا: لم يتم العثور على fxmanifest.lua.")
        if len(manifests) != 1:
            raise ValueError("يجب أن تحتوي الحزمة على fxmanifest.lua واحد فقط.")
        manifest = manifests[0]
        resource_root = manifest.parent
        return (resource_root.name if resource_root.parts else archive_path.stem, total)


class AddonsApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("760x560")
        self.root.minsize(680, 500)
        self.root.configure(bg="#080a10")
        self.resources_dir: Path | None = None
        self.package_path: Path | None = None
        self._style()
        self._build()

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#0d1019")
        style.configure("TLabel", background="#0d1019", foreground="#edf0f7", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 23, "bold"), foreground="#ffffff")
        style.configure("Muted.TLabel", foreground="#a7afc1", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=10)
        style.configure("Accent.TButton", background="#c72d4d", foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#e13b5c")])

    def _build(self):
        outer = ttk.Frame(self.root, padding=24)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="3EN  /  ADDONS TEAM", style="Muted.TLabel").pack(anchor="w")
        ttk.Label(outer, text="ADDONS MANAGER", style="Title.TLabel").pack(anchor="w", pady=(5, 2))
        ttk.Label(outer, text="إدارة حزم FiveM المحلية — بدون تعديل ملفات اللعبة الأساسية أو تجاوز أنظمة الحماية.", style="Muted.TLabel").pack(anchor="w", pady=(0, 18))

        hero = tk.Frame(outer, bg="#171321", highlightbackground="#4d2537", highlightthickness=1, padx=18, pady=16)
        hero.pack(fill="x", pady=(0, 14))
        tk.Label(hero, text="PRIVATE WORKSPACE", bg="#171321", fg="#ff8197", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        tk.Label(hero, text="الموقع مرتبط بحسابك وصلاحية ADDONS", bg="#171321", fg="#ffffff", font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(6, 3))
        tk.Label(hero, text="افتح الاستوديو وسجّل الدخول عبر Discord. الموقع نفسه يتحقق من رتبتك قبل إظهار أدوات ADDONS.", bg="#171321", fg="#b9c0cf", font=("Segoe UI", 9), wraplength=650, justify="left").pack(anchor="w")
        ttk.Button(hero, text="فتح ADDONS STUDIO", style="Accent.TButton", command=self.open_studio).pack(anchor="w", pady=(12, 0))

        section = ttk.Frame(outer, padding=16)
        section.pack(fill="x", pady=(0, 12))
        ttk.Label(section, text="تثبيت مورد FiveM", font=("Segoe UI", 14, "bold")).pack(anchor="w")
        ttk.Label(section, text="اختر ZIP يحتوي على fxmanifest.lua. سيتم حفظ نسخة احتياطية قبل استبدال مورد موجود.", style="Muted.TLabel").pack(anchor="w", pady=(3, 10))
        row = ttk.Frame(section)
        row.pack(fill="x")
        ttk.Button(row, text="اختيار حزمة ZIP", command=self.choose_package).pack(side="left")
        self.package_label = ttk.Label(row, text="لم يتم اختيار حزمة", style="Muted.TLabel")
        self.package_label.pack(side="left", padx=12)
        ttk.Button(section, text="اختيار مجلد resources", command=self.choose_resources).pack(anchor="w", pady=(12, 4))
        self.folder_label = ttk.Label(section, text="لم يتم تحديد مجلد resources", style="Muted.TLabel")
        self.folder_label.pack(anchor="w")

        action = ttk.Frame(outer, padding=(16, 10))
        action.pack(fill="x")
        ttk.Button(action, text="فحص الحزمة", command=self.validate_package).pack(side="left")
        ttk.Button(action, text="تثبيت المورد", style="Accent.TButton", command=self.install_package).pack(side="left", padx=8)
        ttk.Button(action, text="فتح مجلد النسخ الاحتياطية", command=self.open_backups).pack(side="left")

        self.status = tk.StringVar(value="جاهز. ابدأ بفتح الاستوديو أو اختيار حزمة مورد جاهزة.")
        status_box = tk.Label(outer, textvariable=self.status, bg="#111622", fg="#cbd5e1", padx=14, pady=14, anchor="w", justify="left", wraplength=680)
        status_box.pack(fill="x", pady=(12, 0))
        ttk.Label(outer, text="تنبيه: حزم ADDONS STUDIO الحالية هي ملفات إعدادات ومصادر، وليست موارد FiveM جاهزة للتثبيت بعد.", style="Muted.TLabel", wraplength=680).pack(anchor="w", pady=(12, 0))

    def open_studio(self):
        webbrowser.open(STUDIO_URL)
        self.status.set("تم فتح الموقع في المتصفح. سجّل الدخول عبر Discord؛ صلاحية ADDONS مطلوبة.")

    def choose_package(self):
        selected = filedialog.askopenfilename(title="اختر حزمة FiveM ZIP", filetypes=[("ZIP files", "*.zip")])
        if selected:
            self.package_path = Path(selected)
            self.package_label.configure(text=self.package_path.name)
            self.status.set("تم اختيار الحزمة. اضغط «فحص الحزمة» للتحقق من سلامتها.")

    def choose_resources(self):
        selected = filedialog.askdirectory(title="اختر مجلد resources الخاص بسيرفرك")
        if selected:
            self.resources_dir = Path(selected)
            self.folder_label.configure(text=str(self.resources_dir))
            self.status.set("تم تحديد مجلد resources.")

    def validate_package(self):
        if not self.package_path:
            messagebox.showwarning(APP_NAME, "اختر ملف ZIP أولاً.")
            return
        try:
            name, size = inspect_resource_zip(self.package_path)
            self.status.set(f"الحزمة صالحة مبدئيًا. اسم المورد: {name} | الحجم بعد الفك: {size:,} bytes.")
            messagebox.showinfo(APP_NAME, f"تم العثور على fxmanifest.lua.\nاسم المورد المقترح: {name}\nالحجم بعد الفك: {size:,} bytes")
        except Exception as exc:
            self.status.set(str(exc))
            messagebox.showerror(APP_NAME, str(exc))

    def install_package(self):
        if not self.package_path or not self.resources_dir:
            messagebox.showwarning(APP_NAME, "اختر الحزمة ومجلد resources أولاً.")
            return
        try:
            resource_name, _ = inspect_resource_zip(self.package_path)
            with zipfile.ZipFile(self.package_path) as archive:
                manifests = [safe_member_name(i.filename.rstrip("/")) for i in archive.infolist() if i.filename.rstrip("/") and PurePosixPath(i.filename.replace("\\", "/")).name.lower() == "fxmanifest.lua"]
                root_prefix = manifests[0].parent.parts
                target_name = resource_name if root_prefix else self.package_path.stem
                if not target_name or target_name in (".", "..") or any(c in target_name for c in '/\\:'):
                    raise ValueError("اسم المورد غير صالح.")
                target = self.resources_dir / target_name
                if target.exists():
                    if not messagebox.askyesno(APP_NAME, f"المورد {target_name} موجود بالفعل.\nسيتم أخذ نسخة احتياطية قبل الاستبدال. هل تريد المتابعة؟"):
                        return
                    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
                    backup = BACKUP_DIR / f"{target_name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
                    with zipfile.ZipFile(backup, "w", zipfile.ZIP_DEFLATED) as out:
                        for file in target.rglob("*"):
                            if file.is_file():
                                out.write(file, file.relative_to(target.parent))
                    shutil.rmtree(target)
                elif not messagebox.askyesno(APP_NAME, f"تثبيت المورد {target_name} داخل:\n{self.resources_dir}\nهل تريد المتابعة؟"):
                    return

                with tempfile.TemporaryDirectory(prefix="3en-addons-") as temp:
                    temp_root = Path(temp)
                    for info in archive.infolist():
                        if not info.filename.rstrip("/"):
                            continue
                        member = safe_member_name(info.filename.rstrip("/"))
                        if root_prefix and member.parts[:len(root_prefix)] != root_prefix:
                            continue
                        relative = member.parts[len(root_prefix):] if root_prefix else member.parts
                        if not relative:
                            continue
                        destination = temp_root.joinpath(*relative)
                        if info.is_dir():
                            destination.mkdir(parents=True, exist_ok=True)
                        else:
                            destination.parent.mkdir(parents=True, exist_ok=True)
                            with archive.open(info) as src, destination.open("wb") as dst:
                                shutil.copyfileobj(src, dst)
                    if not (temp_root / "fxmanifest.lua").is_file():
                        raise ValueError("لم يتم استخراج fxmanifest.lua في جذر المورد.")
                    shutil.copytree(temp_root, target)
                self.status.set(f"تم تثبيت المورد: {target}")
                messagebox.showinfo(APP_NAME, f"تم تثبيت المورد بنجاح:\n{target}\n\nأضف اسم المورد إلى server.cfg ثم أعد تشغيل السيرفر عند الحاجة.")
        except Exception as exc:
            self.status.set(f"تعذر التثبيت: {exc}")
            messagebox.showerror(APP_NAME, str(exc))

    def open_backups(self):
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(BACKUP_DIR)


def main():
    root = tk.Tk()
    AddonsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
