"""
Tkinter GUI for browsing and editing geosite.dat / geoip.dat.
"""
from __future__ import annotations

import ipaddress
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .models import CIDR, Domain, GeoIPList, GeoSiteList
from .storage import FileType, load, save, infer_type


class MainWindow(tk.Tk):
    def __init__(self, initial_path: str | None = None) -> None:
        super().__init__()
        self.title("Geosite / GeoIP Editor")
        self.geometry("900x600")

        self.file_path: str | None = None
        self.ftype: FileType | None = None
        self.dataset: GeoSiteList | GeoIPList | None = None

        self._build_menu()
        self._build_layout()

        if initial_path:
            self._open_path(initial_path)
        self._maybe_bind_mac_open_docs()

    # UI building
    def _build_menu(self) -> None:
        menubar = tk.Menu(self)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label="Open…", command=self.open_file)
        file_menu.add_command(label="Save", command=self.save_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)
        self.config(menu=menubar)

    def _build_layout(self) -> None:
        root = ttk.Frame(self)
        root.pack(fill="both", expand=True, padx=8, pady=8)

        # Left: category list
        left = ttk.Frame(root)
        left.pack(side="left", fill="y", padx=(0, 8))

        ttk.Label(left, text="Категории").pack(anchor="w")
        self.category_list = tk.Listbox(left, width=32)
        self.category_list.pack(fill="y", expand=True)
        self.category_list.bind("<<ListboxSelect>>", self._on_category_select)

        # Buttons under list
        btns = ttk.Frame(left)
        btns.pack(fill="x", pady=4)
        ttk.Button(btns, text="Добавить", command=self._add_category).pack(side="left", expand=True, fill="x")
        ttk.Button(btns, text="Удалить", command=self._delete_category).pack(side="left", expand=True, fill="x")

        # Right: detail
        right = ttk.Frame(root)
        right.pack(side="left", fill="both", expand=True)

        self.detail_label = ttk.Label(right, text="Содержимое")
        self.detail_label.pack(anchor="w")

        self.items = tk.Listbox(right)
        self.items.pack(fill="both", expand=True)

        item_btns = ttk.Frame(right)
        item_btns.pack(fill="x", pady=4)
        ttk.Button(item_btns, text="Добавить", command=self._add_item).pack(side="left", expand=True, fill="x")
        ttk.Button(item_btns, text="Удалить", command=self._delete_item).pack(side="left", expand=True, fill="x")

        # Status
        self.status = ttk.Label(self, relief="sunken", anchor="w")
        self.status.pack(fill="x")

    # File ops
    def open_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Открыть geosite.dat / geoip.dat",
            filetypes=[("V2Ray dat", "*.dat"), ("All files", "*.*")],
        )
        if not path:
            return
        self._open_path(path)

    def _open_path(self, path: str) -> None:
        self.file_path = path
        self.ftype, self.dataset = load(path)
        self._refresh_categories()
        self._set_status(f"Открыт {path} как {self.ftype}")
        self.title(f"Geosite / GeoIP Editor — {path}")

    def save_file(self) -> None:
        if not self.dataset or not self.file_path or not self.ftype:
            messagebox.showinfo("Нет данных", "Сначала откройте файл.")
            return
        save(self.file_path, self.dataset, self.ftype)
        self._set_status(f"Сохранено: {self.file_path}")

    # Category actions
    def _refresh_categories(self) -> None:
        self.category_list.delete(0, tk.END)
        if not self.dataset:
            return
        entries = self.dataset.entries
        for entry in entries:
            code = getattr(entry, "code", "") or getattr(entry, "country_code", "")
            self.category_list.insert(tk.END, code)
        self.items.delete(0, tk.END)
        self.detail_label.config(text="Содержимое")

    def _on_category_select(self, _event=None) -> None:
        if not self.dataset:
            return
        sel = self.category_list.curselection()
        if not sel:
            return
        idx = sel[0]
        entry = self.dataset.entries[idx]
        self._refresh_items(entry)

    def _add_category(self) -> None:
        if not self.dataset or not self.ftype:
            messagebox.showinfo("Нет файла", "Сначала откройте dat-файл.")
            return
        name = simple_prompt(self, "Новая категория", "Код категории:")
        if not name:
            return
        if self.ftype == "geosite":
            from .models import GeoSite

            self.dataset.entries.append(GeoSite(code=name))
        else:
            from .models import GeoIP

            self.dataset.entries.append(GeoIP(code=name))
        self._refresh_categories()

    def _delete_category(self) -> None:
        if not self.dataset:
            return
        sel = self.category_list.curselection()
        if not sel:
            return
        idx = sel[0]
        del self.dataset.entries[idx]
        self._refresh_categories()

    # Items
    def _refresh_items(self, entry) -> None:
        self.items.delete(0, tk.END)
        code = getattr(entry, "code", "") or getattr(entry, "country_code", "")
        if self.ftype == "geosite":
            self.detail_label.config(text=f"Домены для {code}")
            for d in entry.domains:
                self.items.insert(tk.END, d.render())
        else:
            self.detail_label.config(text=f"CIDR для {code}")
            for c in entry.cidrs:
                self.items.insert(tk.END, c.to_string())

    def _add_item(self) -> None:
        if not self.dataset:
            return
        sel = self.category_list.curselection()
        if not sel:
            messagebox.showinfo("Категория", "Выберите категорию.")
            return
        entry = self.dataset.entries[sel[0]]

        if self.ftype == "geosite":
            val = simple_prompt(self, "Добавить домен", "Домен (например, google.com):")
            if not val:
                return
            dtype = simple_prompt(self, "Тип домена", "plain / regex / root / full:", default="plain")
            attrs_raw = simple_prompt(self, "Атрибуты", "через запятую, напр. ads,region=us:", default="")
            attrs = []
            if attrs_raw:
                from .models import Attribute

                for part in attrs_raw.split(","):
                    part = part.strip()
                    if not part:
                        continue
                    if "=" not in part:
                        attrs.append(Attribute(key=part, bool_value=True))
                    else:
                        k, v = part.split("=", 1)
                        if v.lower() in {"true", "false"}:
                            attrs.append(Attribute(key=k, bool_value=v.lower() == "true"))
                        else:
                            try:
                                attrs.append(Attribute(key=k, int_value=int(v)))
                            except ValueError:
                                attrs.append(Attribute(key=k, bool_value=True))
            entry.domains.append(Domain(value=val, dtype=dtype or "plain", attributes=attrs))
        else:
            cidr = simple_prompt(self, "Добавить CIDR", "Например 1.2.3.0/24:")
            if not cidr:
                return
            try:
                net = ipaddress.ip_network(cidr, strict=False)
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректный CIDR")
                return
            entry.cidrs.append(CIDR(ip=net.network_address.packed, prefix=net.prefixlen))

        self._refresh_items(entry)

    def _delete_item(self) -> None:
        if not self.dataset:
            return
        sel_cat = self.category_list.curselection()
        sel_item = self.items.curselection()
        if not sel_cat or not sel_item:
            return
        entry = self.dataset.entries[sel_cat[0]]
        idx_item = sel_item[0]
        if self.ftype == "geosite":
            del entry.domains[idx_item]
        else:
            del entry.cidrs[idx_item]
        self._refresh_items(entry)

    def _set_status(self, text: str) -> None:
        self.status.config(text=text)

    # macOS: support dropping files onto the app (OpenDocument event)
    def _maybe_bind_mac_open_docs(self) -> None:
        if sys.platform != "darwin":
            return
        try:
            self.createcommand("::tk::mac::OpenDocument", self._on_mac_open_document)
        except tk.TclError:
            pass

    def _on_mac_open_document(self, *paths: str) -> None:
        # Called by Tcl when user drops file on Dock icon or app icon
        if not paths:
            return
        # take the first path; if multiple, open the first and ignore the rest
        path = paths[0]
        if path:
            self._open_path(path)


def simple_prompt(root: tk.Tk, title: str, label: str, default: str = "") -> str | None:
    dialog = tk.Toplevel(root)
    dialog.title(title)
    dialog.transient(root)
    dialog.grab_set()

    tk.Label(dialog, text=label).pack(anchor="w", padx=8, pady=8)
    var = tk.StringVar(value=default)
    entry = ttk.Entry(dialog, textvariable=var, width=50)
    entry.pack(padx=8, pady=4)
    entry.focus_set()

    result: list[str | None] = [None]

    def on_ok():
        result[0] = var.get().strip()
        dialog.destroy()

    def on_cancel():
        result[0] = None
        dialog.destroy()

    btns = ttk.Frame(dialog)
    btns.pack(pady=8)
    ttk.Button(btns, text="OK", command=on_ok).pack(side="left", padx=4)
    ttk.Button(btns, text="Отмена", command=on_cancel).pack(side="left", padx=4)

    dialog.wait_window()
    return result[0]
