import ctypes
import os
import re
import socket
import subprocess
import sys
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk

APP_NAME = "WifiBackup"
APP_VERSION = "1.1.0"
AUTHOR = "JUALARD"
APP_USER_MODEL_ID = "JUALARD.WifiBackup.Portable.1_1"

I18N = {
    "es": {
        "title": f"{APP_NAME} v{APP_VERSION} — Respaldo Wi-Fi",
        "subtitle": "Claves guardadas, velocidad actual y señales cercanas (solo .TXT)",
        "scan": "Escanear todo",
        "export_txt": "Exportar .TXT",
        "copy_pwd": "Copiar clave",
        "show_all": "Mostrar claves",
        "hide_all": "Ocultar claves",
        "guide": "Guía",
        "tab_saved": "Guardadas + Claves",
        "tab_nearby": "Señales cercanas",
        "col_ssid": "Red (SSID)",
        "col_auth": "Seguridad / Banda",
        "col_pwd": "Clave / Señal",
        "col_speed": "Velocidad",
        "link_speed": "Enlace actual",
        "status_ready": "Listo.",
        "status_done": "{saved} guardada(s) · {near} señal(es) detectada(s).",
        "status_copied": "Clave copiada al portapapeles.",
        "status_saved": "TXT guardado en: {path}",
        "select_row": "Selecciona una red guardada primero.",
        "no_pwd": "Sin clave visible (abierta, corporativa o requiere Admin).",
        "guide_title": "Guía rápida",
        "guide_body": (
            "1. 'Guardadas + Claves': lee perfiles del equipo y su clave (si existe).\n"
            "2. 'Señales cercanas': muestra SSIDs visibles, señal %, canal y Mbps.\n"
            "3. Windows no puede descifrar claves de redes vecinas no guardadas.\n"
            "4. Exporta un único reporte .TXT antes de formatear."
        ),
        "tip_scan": "Actualiza perfiles guardados, enlace y señales cercanas",
        "tip_txt": "Guarda todo el reporte en un archivo .TXT",
        "tip_copy": "Copia la clave de la fila seleccionada",
        "tip_eye": "Muestra u oculta las contraseñas guardadas",
    },
    "en": {
        "title": f"{APP_NAME} v{APP_VERSION} — Wi-Fi Backup",
        "subtitle": "Saved keys, active link speed & nearby signals (.TXT only)",
        "scan": "Scan all",
        "export_txt": "Export .TXT",
        "copy_pwd": "Copy key",
        "show_all": "Show keys",
        "hide_all": "Hide keys",
        "guide": "Guide",
        "tab_saved": "Saved + Keys",
        "tab_nearby": "Nearby signals",
        "col_ssid": "Network (SSID)",
        "col_auth": "Security / Band",
        "col_pwd": "Key / Signal",
        "col_speed": "Speed",
        "link_speed": "Active link",
        "status_ready": "Ready.",
        "status_done": "{saved} saved · {near} nearby signal(s).",
        "status_copied": "Key copied to clipboard.",
        "status_saved": "TXT saved to: {path}",
        "select_row": "Select a saved network first.",
        "no_pwd": "No visible key (open, enterprise, or needs Admin).",
        "guide_title": "Quick Guide",
        "guide_body": (
            "1. 'Saved + Keys': reads stored profiles and passwords when available.\n"
            "2. 'Nearby signals': lists visible SSIDs, signal %, channel & Mbps.\n"
            "3. Windows cannot decrypt passwords of unsaved neighbor Wi-Fi networks.\n"
            "4. Export a single .TXT report before formatting."
        ),
        "tip_scan": "Refresh saved profiles, active link & nearby signals",
        "tip_txt": "Save the full report to a .TXT file",
        "tip_copy": "Copy password of the selected row",
        "tip_eye": "Toggle masking on saved passwords",
    },
}


class Tooltip:
    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tip_win = None
        widget.bind("<Enter>", self._show)
        widget.bind("<Leave>", self._hide)

    def _show(self, _event=None):
        if self.tip_win or not self.text:
            return
        x = self.widget.winfo_rootx() + 8
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.tip_win = win = tk.Toplevel(self.widget)
        win.wm_overrideredirect(True)
        win.wm_geometry(f"+{x}+{y}")
        tk.Label(
            win,
            text=self.text,
            bg="#121d33",
            fg="#7ef9ff",
            padx=8,
            pady=4,
            font=("Segoe UI", 9),
            relief="solid",
            borderwidth=1,
        ).pack()

    def _hide(self, _event=None):
        if self.tip_win:
            self.tip_win.destroy()
            self.tip_win = None


def run_netsh(args: list[str]) -> str:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    res = subprocess.run(
        ["netsh", *args],
        capture_output=True,
        text=True,
        encoding="cp850",
        errors="ignore",
        creationflags=flags,
    )
    return res.stdout


def get_active_link_info() -> tuple[str, str]:
    raw = run_netsh(["wlan", "show", "interfaces"])
    ssid_m = re.search(r"^\s*SSID\s*:\s*(.+)$", raw, re.MULTILINE)
    rx_m = re.search(
        r"(?:Velocidad de recepción|Receive rate \(Mbps\))\s*:\s*([0-9.,]+)", raw
    )
    tx_m = re.search(
        r"(?:Velocidad de transmisión|Transmit rate \(Mbps\))\s*:\s*([0-9.,]+)", raw
    )
    ssid = ssid_m.group(1).strip() if ssid_m else "—"
    speeds = [x for x in (rx_m.group(1) if rx_m else None, tx_m.group(1) if tx_m else None) if x]
    speed_txt = f"{'/'.join(speeds)} Mbps" if speeds else "—"
    return ssid, speed_txt


def scan_saved_profiles() -> list[dict[str, str]]:
    raw = run_netsh(["wlan", "show", "profiles"])
    ssids = re.findall(
        r"(?:Perfil de todos los usuarios|All User Profile)\s*:\s*(.+)", raw
    )
    profiles: list[dict[str, str]] = []
    for raw_ssid in ssids:
        ssid = raw_ssid.strip()
        detail = run_netsh(["wlan", "show", "profile", f"name={ssid}", "key=clear"])
        auth_m = re.search(r"(?:Autenticación|Authentication)\s*:\s*(.+)", detail)
        key_m = re.search(r"(?:Contenido de la clave|Key Content)\s*:\s*(.+)", detail)
        profiles.append(
            {
                "ssid": ssid,
                "auth": auth_m.group(1).strip() if auth_m else "—",
                "key": key_m.group(1).strip() if key_m else "N/A",
                "speed": "—",
            }
        )
    return profiles


def scan_nearby_networks() -> list[dict[str, str]]:
    raw = run_netsh(["wlan", "show", "networks", "mode=bssid"])
    blocks = re.split(r"(?=^SSID\s+\d+\s*:)", raw.strip(), flags=re.MULTILINE)
    nearby: list[dict[str, str]] = []

    for blk in blocks:
        ssid_m = re.search(r"^SSID\s+\d+\s*:\s*(.*)$", blk, re.MULTILINE)
        if not ssid_m:
            continue
        ssid = ssid_m.group(1).strip() or "[SSID oculto]"
        auth_m = re.search(r"(?:Autenticación|Authentication)\s*:\s*(.+)", blk)
        sig_m = re.search(r"(?:Señal|Signal)\s*:\s*(\d+%)", blk)
        ch_m = re.search(r"(?:Canal|Channel)\s*:\s*(\d+)", blk)
        radio_m = re.search(r"(?:Tipo de radio|Radio type)\s*:\s*(.+)", blk)
        rate_m = re.search(
            r"(?:Tasas básicas|Basic rates)[^\n]*:\s*([0-9.,\s]+)", blk
        )

        band_parts = [p for p in (auth_m.group(1).strip() if auth_m else "", f"CH {ch_m.group(1)}" if ch_m else "", radio_m.group(1).strip() if radio_m else "") if p]
        speed_val = "—"
        if rate_m:
            nums = re.findall(r"\d+(?:[.,]\d+)?", rate_m.group(1))
            if nums:
                speed_val = f"max {nums[-1]} Mbps"

        nearby.append(
            {
                "ssid": ssid,
                "auth": " · ".join(band_parts) if band_parts else "—",
                "key": sig_m.group(1) if sig_m else "—",
                "speed": speed_val,
            }
        )

    nearby.sort(key=lambda r: int(r["key"].replace("%", "")) if r["key"].endswith("%") else -1, reverse=True)
    return nearby


def resolve_icon_path() -> str | None:
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "assets", "wifibackup.ico"))
    base_dir = (
        os.path.dirname(sys.executable)
        if getattr(sys, "frozen", False)
        else os.path.dirname(os.path.abspath(__file__))
    )
    candidates.append(os.path.join(base_dir, "assets", "wifibackup.ico"))
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


class WifiBackupApp(ctk.CTk):
    def __init__(self):
        if sys.platform == "win32":
            try:
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
            except Exception:
                pass

        super().__init__()
        ctk.set_appearance_mode("dark")

        self.lang = "es"
        self.reveal_keys = False
        self.active_tab = "saved"
        self.saved_profiles: list[dict[str, str]] = []
        self.nearby_profiles: list[dict[str, str]] = []
        self.active_ssid = "—"
        self.active_speed = "—"
        self.selected_idx: int | None = None
        self.row_frames: list[ctk.CTkFrame] = []

        self.geometry("880x580")
        self.minsize(740, 460)
        self.configure(fg_color="#0b101b")

        self._apply_window_icon()
        self.after(150, self._apply_window_icon)

        self._build_ui()
        self.refresh_scan()

    def _apply_window_icon(self):
        ico = resolve_icon_path()
        if not ico:
            return
        try:
            self.iconbitmap(default=ico)
            self.wm_iconbitmap(ico)
        except Exception:
            pass

    def t(self, key: str, **kwargs) -> str:
        text = I18N[self.lang][key]
        return text.format(**kwargs) if kwargs else text

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header con acento cian/esmeralda
        header = ctk.CTkFrame(
            self,
            fg_color="#111a2e",
            border_color="#1f4e78",
            border_width=1,
            corner_radius=14,
        )
        header.grid(row=0, column=0, padx=16, pady=(14, 10), sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        self.lbl_title = ctk.CTkLabel(
            header,
            text=self.t("title"),
            font=("Segoe UI Semibold", 19),
            text_color="#f0f6fc",
            anchor="w",
        )
        self.lbl_title.grid(row=0, column=0, padx=18, pady=(12, 0), sticky="w")

        self.lbl_sub = ctk.CTkLabel(
            header,
            text=self.t("subtitle"),
            font=("Segoe UI", 12),
            text_color="#67e8f9",
            anchor="w",
        )
        self.lbl_sub.grid(row=1, column=0, padx=18, pady=(0, 12), sticky="w")

        right_hdr = ctk.CTkFrame(header, fg_color="transparent")
        right_hdr.grid(row=0, column=1, rowspan=2, padx=16, sticky="e")

        self.btn_guide = ctk.CTkButton(
            right_hdr,
            width=74,
            height=30,
            fg_color="#192844",
            hover_color="#253b63",
            border_color="#38bdf8",
            border_width=1,
            text=self.t("guide"),
            command=self.open_guide,
        )
        self.btn_guide.pack(side="right", padx=(8, 0))

        self.lang_switch = ctk.CTkSegmentedButton(
            right_hdr,
            values=["ES", "EN"],
            width=86,
            selected_color="#06b6d4",
            selected_hover_color="#22d3ee",
            command=self.on_lang_change,
        )
        self.lang_switch.set("ES")
        self.lang_switch.pack(side="right")

        # Barra de acciones y pestañas
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=1, column=0, padx=16, pady=(0, 8), sticky="ew")

        self.tab_switch = ctk.CTkSegmentedButton(
            bar,
            values=[self.t("tab_saved"), self.t("tab_nearby")],
            selected_color="#10b981",
            selected_hover_color="#34d399",
            command=self.on_tab_change,
        )
        self.tab_switch.set(self.t("tab_saved"))
        self.tab_switch.pack(side="left", padx=(0, 10))

        self.btn_scan = ctk.CTkButton(
            bar,
            height=34,
            fg_color="#0284c7",
            hover_color="#0ea5e9",
            text=self.t("scan"),
            command=self.refresh_scan,
        )
        self.btn_scan.pack(side="left", padx=(0, 6))
        Tooltip(self.btn_scan, self.t("tip_scan"))

        self.btn_eye = ctk.CTkButton(
            bar,
            height=34,
            fg_color="#17233b",
            hover_color="#24375c",
            text=self.t("show_all"),
            command=self.toggle_keys,
        )
        self.btn_eye.pack(side="left", padx=(0, 6))
        Tooltip(self.btn_eye, self.t("tip_eye"))

        self.btn_copy = ctk.CTkButton(
            bar,
            height=34,
            fg_color="#17233b",
            hover_color="#24375c",
            text=self.t("copy_pwd"),
            command=self.copy_selected_key,
        )
        self.btn_copy.pack(side="left")
        Tooltip(self.btn_copy, self.t("tip_copy"))

        self.btn_txt = ctk.CTkButton(
            bar,
            height=34,
            fg_color="#10b981",
            hover_color="#059669",
            text_color="#041310",
            font=("Segoe UI Semibold", 12),
            text=self.t("export_txt"),
            command=self.export_txt,
        )
        self.btn_txt.pack(side="right")
        Tooltip(self.btn_txt, self.t("tip_txt"))

        # Panel principal
        panel = ctk.CTkFrame(
            self,
            fg_color="#101829",
            border_color="#1e2d4a",
            border_width=1,
            corner_radius=14,
        )
        panel.grid(row=2, column=0, padx=16, pady=(0, 10), sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(1, weight=1)

        cols = ctk.CTkFrame(panel, fg_color="#16223a", corner_radius=9)
        cols.grid(row=0, column=0, padx=10, pady=(10, 6), sticky="ew")
        cols.grid_columnconfigure(0, weight=3)
        cols.grid_columnconfigure(1, weight=3)
        cols.grid_columnconfigure(2, weight=2)
        cols.grid_columnconfigure(3, weight=2)

        self.hdr_ssid = ctk.CTkLabel(cols, text=self.t("col_ssid"), font=("Segoe UI Semibold", 12), anchor="w")
        self.hdr_auth = ctk.CTkLabel(cols, text=self.t("col_auth"), font=("Segoe UI Semibold", 12), anchor="w")
        self.hdr_pwd = ctk.CTkLabel(cols, text=self.t("col_pwd"), font=("Segoe UI Semibold", 12), anchor="w")
        self.hdr_spd = ctk.CTkLabel(cols, text=self.t("col_speed"), font=("Segoe UI Semibold", 12), anchor="w")

        self.hdr_ssid.grid(row=0, column=0, padx=12, pady=8, sticky="w")
        self.hdr_auth.grid(row=0, column=1, padx=12, pady=8, sticky="w")
        self.hdr_pwd.grid(row=0, column=2, padx=12, pady=8, sticky="w")
        self.hdr_spd.grid(row=0, column=3, padx=12, pady=8, sticky="w")

        self.scroll = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self.scroll.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        # Footer
        footer = ctk.CTkFrame(
            self,
            fg_color="#111a2e",
            border_color="#1e2d4a",
            border_width=1,
            corner_radius=12,
        )
        footer.grid(row=3, column=0, padx=16, pady=(0, 14), sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        self.lbl_status = ctk.CTkLabel(
            footer, text=self.t("status_ready"), font=("Segoe UI", 11), text_color="#cbd5e1", anchor="w"
        )
        self.lbl_status.grid(row=0, column=0, padx=14, pady=8, sticky="w")

        self.lbl_link = ctk.CTkLabel(
            footer, text="", font=("Consolas", 11), text_color="#34d399", anchor="e"
        )
        self.lbl_link.grid(row=0, column=1, padx=14, pady=8, sticky="e")

    def on_lang_change(self, value: str):
        self.lang = "en" if value == "EN" else "es"
        self.lbl_title.configure(text=self.t("title"))
        self.lbl_sub.configure(text=self.t("subtitle"))
        self.btn_guide.configure(text=self.t("guide"))
        self.btn_scan.configure(text=self.t("scan"))
        self.btn_copy.configure(text=self.t("copy_pwd"))
        self.btn_txt.configure(text=self.t("export_txt"))
        self.btn_eye.configure(text=self.t("hide_all") if self.reveal_keys else self.t("show_all"))
        self.hdr_ssid.configure(text=self.t("col_ssid"))
        self.hdr_auth.configure(text=self.t("col_auth"))
        self.hdr_pwd.configure(text=self.t("col_pwd"))
        self.hdr_spd.configure(text=self.t("col_speed"))
        values = [self.t("tab_saved"), self.t("tab_nearby")]
        self.tab_switch.configure(values=values)
        self.tab_switch.set(values[0] if self.active_tab == "saved" else values[1])
        self._update_link_label()
        self.render_rows()

    def on_tab_change(self, value: str):
        self.active_tab = "nearby" if value == self.t("tab_nearby") else "saved"
        self.selected_idx = 0 if self._current_rows() else None
        self.render_rows()

    def _current_rows(self) -> list[dict[str, str]]:
        return self.nearby_profiles if self.active_tab == "nearby" else self.saved_profiles

    def _update_link_label(self):
        self.lbl_link.configure(
            text=f"{self.t('link_speed')}: {self.active_ssid} · {self.active_speed}"
        )

    def refresh_scan(self):
        self.active_ssid, self.active_speed = get_active_link_info()
        self.saved_profiles = scan_saved_profiles()
        self.nearby_profiles = scan_nearby_networks()
        self.selected_idx = 0 if self._current_rows() else None
        self._update_link_label()
        self.render_rows()
        self.lbl_status.configure(
            text=self.t("status_done", saved=len(self.saved_profiles), near=len(self.nearby_profiles))
        )

    def render_rows(self):
        for f in self.row_frames:
            f.destroy()
        self.row_frames.clear()

        rows = self._current_rows()
        is_saved = self.active_tab == "saved"

        for idx, item in enumerate(rows):
            sel = idx == self.selected_idx
            bg = "#17385c" if sel else ("#141e33" if idx % 2 == 0 else "#101829")
            border = "#22d3ee" if sel else "#1c2b47"

            row = ctk.CTkFrame(self.scroll, fg_color=bg, border_color=border, border_width=1, corner_radius=9)
            row.grid(row=idx, column=0, pady=2, sticky="ew")
            row.grid_columnconfigure(0, weight=3)
            row.grid_columnconfigure(1, weight=3)
            row.grid_columnconfigure(2, weight=2)
            row.grid_columnconfigure(3, weight=2)

            if is_saved:
                pwd_txt = item["key"] if (self.reveal_keys or item["key"] == "N/A") else "••••••••"
                pwd_color = "#38bdf8"
            else:
                pwd_txt = item["key"]
                pwd_color = "#34d399"

            l1 = ctk.CTkLabel(row, text=item["ssid"], anchor="w", font=("Segoe UI Semibold", 12))
            l2 = ctk.CTkLabel(row, text=item["auth"], anchor="w", font=("Segoe UI", 11), text_color="#94a3b8")
            l3 = ctk.CTkLabel(row, text=pwd_txt, anchor="w", font=("Consolas", 12), text_color=pwd_color)
            l4 = ctk.CTkLabel(row, text=item["speed"], anchor="w", font=("Consolas", 11), text_color="#fbbf24")

            l1.grid(row=0, column=0, padx=12, pady=8, sticky="ew")
            l2.grid(row=0, column=1, padx=12, pady=8, sticky="ew")
            l3.grid(row=0, column=2, padx=12, pady=8, sticky="ew")
            l4.grid(row=0, column=3, padx=12, pady=8, sticky="ew")

            for w in (row, l1, l2, l3, l4):
                w.bind("<Button-1>", lambda _e, i=idx: self._select_row(i))

            self.row_frames.append(row)

    def _select_row(self, idx: int):
        self.selected_idx = idx
        self.render_rows()

    def toggle_keys(self):
        self.reveal_keys = not self.reveal_keys
        self.btn_eye.configure(text=self.t("hide_all") if self.reveal_keys else self.t("show_all"))
        self.render_rows()

    def copy_selected_key(self):
        if self.active_tab != "saved" or self.selected_idx is None or not self.saved_profiles:
            messagebox.showinfo(APP_NAME, self.t("select_row"))
            return
        pwd = self.saved_profiles[self.selected_idx]["key"]
        if pwd == "N/A":
            messagebox.showinfo(APP_NAME, self.t("no_pwd"))
            return
        self.clipboard_clear()
        self.clipboard_append(pwd)
        self.lbl_status.configure(text=self.t("status_copied"))

    def export_txt(self):
        host = socket.gethostname()
        default_name = f"wifi_respaldo_{host}.txt"
        base_dir = (
            os.path.dirname(sys.executable)
            if getattr(sys, "frozen", False)
            else os.path.dirname(os.path.abspath(__file__))
        )
        path = filedialog.asksaveasfilename(
            initialdir=base_dir,
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
        )
        if not path:
            return

        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            "=" * 60,
            f"{APP_NAME} v{APP_VERSION} — {AUTHOR}",
            f"Equipo: {host}  |  Fecha: {now}",
            f"Enlace actual: {self.active_ssid} ({self.active_speed})",
            "=" * 60,
            "",
            "[PERFILES GUARDADOS Y CLAVES]",
        ]
        for p in self.saved_profiles:
            lines.append(f"- {p['ssid']} | {p['auth']} | Clave: {p['key']}")

        lines += ["", "[SEÑALES CERCANAS DETECTADAS]"]
        for n in self.nearby_profiles:
            lines.append(f"- {n['ssid']} | Señal: {n['key']} | Vel: {n['speed']} | {n['auth']}")

        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        self.lbl_status.configure(text=self.t("status_saved", path=path))

    def open_guide(self):
        messagebox.showinfo(self.t("guide_title"), self.t("guide_body"))


if __name__ == "__main__":
    app = WifiBackupApp()
    app.mainloop()