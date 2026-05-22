import os
import sys
import queue
import re
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

import yt_dlp

def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

logo_yolu = resource_path("logo.png")
# Kivy içinde source=logo_yolu şeklinde kullanabilirsin.


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COOKIE_FILES = ("cookies.txt", "youtube_cookies.txt")


def find_cookie_file():
    for filename in COOKIE_FILES:
        path = os.path.join(BASE_DIR, filename)
        if os.path.exists(path):
            return path
    return None


def sanitize_filename(name):
    cleaned = re.sub(r'[<>:"/\\|?*]+', "_", name).strip().rstrip(".")
    return cleaned or "video"


def build_ydl_opts(save_path, progress_callback):
    base_path, _ = os.path.splitext(save_path)
    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best",
        "outtmpl": f"{base_path}.%(ext)s",
        "merge_output_format": "mp4",
        "progress_hooks": [progress_callback],
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "user_agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0.0.0 Safari/537.36"
        ),
    }

    ffmpeg_path = os.path.join(BASE_DIR, "ffmpeg.exe")
    if os.path.exists(ffmpeg_path):
        ydl_opts["ffmpeg_location"] = BASE_DIR

    cookie_path = find_cookie_file()
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path

    return ydl_opts


class VideoDownloaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("YT Video Indirici")
        self.root.geometry("760x520")
        self.root.minsize(680, 460)
        self.root.configure(bg="#0f1115")

        self.url_var = tk.StringVar()
        self.save_path_var = tk.StringVar(value="Kayit yeri indirme sirasinda sorulacak")
        self.status_var = tk.StringVar(value="Hazir")
        self.log_queue = queue.Queue()
        self.is_downloading = False

        self._setup_theme()
        self._build_ui()
        self.root.after(150, self.process_queue)

    def _setup_theme(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(".", background="#0f1115", foreground="#f3f4f6")
        style.configure("App.TFrame", background="#0f1115")
        style.configure("Card.TFrame", background="#171a21")
        style.configure(
            "Title.TLabel",
            background="#0f1115",
            foreground="#f8fafc",
            font=("Segoe UI", 20, "bold"),
        )
        style.configure(
            "Muted.TLabel",
            background="#0f1115",
            foreground="#9ca3af",
            font=("Segoe UI", 10),
        )
        style.configure(
            "CardMuted.TLabel",
            background="#171a21",
            foreground="#9ca3af",
            font=("Segoe UI", 10),
        )
        style.configure(
            "Section.TLabel",
            background="#171a21",
            foreground="#e5e7eb",
            font=("Segoe UI", 10, "bold"),
        )
        style.configure(
            "App.TEntry",
            fieldbackground="#0b0d12",
            foreground="#f9fafb",
            bordercolor="#2b3240",
            lightcolor="#2b3240",
            darkcolor="#2b3240",
            insertcolor="#f9fafb",
            padding=8,
        )
        style.map("App.TEntry", bordercolor=[("focus", "#22c55e")])
        style.configure(
            "Primary.TButton",
            background="#22c55e",
            foreground="#08110b",
            borderwidth=0,
            focusthickness=3,
            focuscolor="#22c55e",
            padding=(14, 10),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#16a34a"), ("disabled", "#355244")],
            foreground=[("disabled", "#9fb7a8")],
        )
        style.configure(
            "Secondary.TButton",
            background="#232834",
            foreground="#f3f4f6",
            borderwidth=0,
            padding=(14, 10),
            font=("Segoe UI", 10),
        )
        style.map("Secondary.TButton", background=[("active", "#2f3644")])
        style.configure(
            "App.Horizontal.TProgressbar",
            troughcolor="#0b0d12",
            background="#22c55e",
            bordercolor="#0b0d12",
            lightcolor="#22c55e",
            darkcolor="#22c55e",
        )

    def _build_ui(self):
        main = ttk.Frame(self.root, padding=18, style="App.TFrame")
        main.pack(fill="both", expand=True)

        title = ttk.Label(main, text="Video Indirme Uygulamasi", style="Title.TLabel")
        title.pack(anchor="w")

        subtitle = ttk.Label(
            main,
            text="Linki yapistir, indir tusuna bas ve kayit yerini kendin sec.",
            style="Muted.TLabel",
        )
        subtitle.pack(anchor="w", pady=(4, 18))

        card = ttk.Frame(main, padding=18, style="Card.TFrame")
        card.pack(fill="both", expand=True)

        url_frame = ttk.Frame(card, style="Card.TFrame")
        url_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(url_frame, text="Video linki", style="Section.TLabel").pack(anchor="w")
        url_entry = ttk.Entry(url_frame, textvariable=self.url_var, font=("Segoe UI", 11), style="App.TEntry")
        url_entry.pack(fill="x", pady=(6, 0))
        url_entry.focus()

        save_frame = ttk.Frame(card, style="Card.TFrame")
        save_frame.pack(fill="x", pady=(0, 12))

        ttk.Label(save_frame, text="Kayit yeri", style="Section.TLabel").pack(anchor="w")

        save_row = ttk.Frame(save_frame, style="Card.TFrame")
        save_row.pack(fill="x", pady=(6, 0))

        ttk.Entry(save_row, textvariable=self.save_path_var, font=("Segoe UI", 10), style="App.TEntry", state="readonly").pack(
            side="left",
            fill="x",
            expand=True,
        )

        action_row = ttk.Frame(card, style="Card.TFrame")
        action_row.pack(fill="x", pady=(0, 12))

        self.download_button = ttk.Button(
            action_row,
            text="Videoyu Indir",
            command=self.start_download,
            style="Primary.TButton",
        )
        self.download_button.pack(side="left")

        ttk.Button(
            action_row,
            text="Temizle",
            command=self.clear_fields,
            style="Secondary.TButton",
        ).pack(side="left", padx=(8, 0))

        self.progress = ttk.Progressbar(card, mode="indeterminate", style="App.Horizontal.TProgressbar")
        self.progress.pack(fill="x", pady=(0, 10))

        ttk.Label(card, text="Durum", style="Section.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=self.status_var, style="CardMuted.TLabel").pack(anchor="w", pady=(4, 10))

        ttk.Label(card, text="Kayitlar", style="Section.TLabel").pack(anchor="w")
        self.log_box = scrolledtext.ScrolledText(card, height=14, font=("Consolas", 10), state="disabled")
        self.log_box.pack(fill="both", expand=True, pady=(6, 0))
        self.log_box.configure(
            bg="#0b0d12",
            fg="#d1d5db",
            insertbackground="#f9fafb",
            selectbackground="#1f2937",
            relief="flat",
            borderwidth=0,
        )

    def clear_fields(self):
        if self.is_downloading:
            return
        self.url_var.set("")
        self.save_path_var.set("Kayit yeri indirme sirasinda sorulacak")
        self.status_var.set("Hazir")
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state="disabled")

    def log(self, message):
        self.log_queue.put(("log", message))

    def set_status(self, message):
        self.log_queue.put(("status", message))

    def process_queue(self):
        while not self.log_queue.empty():
            event_type, message = self.log_queue.get()
            if event_type == "log":
                self.log_box.configure(state="normal")
                self.log_box.insert(tk.END, message + "\n")
                self.log_box.see(tk.END)
                self.log_box.configure(state="disabled")
            elif event_type == "status":
                self.status_var.set(message)
            elif event_type == "done":
                self.finish_download(message)
            elif event_type == "prompt_save":
                self.prompt_save_location(message["url"], message["title"])
        self.root.after(150, self.process_queue)

    def start_download(self):
        if self.is_downloading:
            return

        url = self.url_var.get().strip()

        if not url:
            messagebox.showwarning("Eksik bilgi", "Lutfen bir video linki gir.")
            return

        self.is_downloading = True
        self.download_button.configure(state="disabled")
        self.progress.start(10)
        self.set_status("Video bilgisi aliniyor...")
        self.log(f"Indirme basladi: {url}")

        worker = threading.Thread(
            target=self.prepare_download,
            args=(url,),
            daemon=True,
        )
        worker.start()

    def finish_download(self, success_message):
        self.is_downloading = False
        self.download_button.configure(state="normal")
        self.progress.stop()
        self.status_var.set(success_message)
        if success_message.startswith("Tamamlandi"):
            messagebox.showinfo("Basarili", success_message)
        else:
            messagebox.showerror("Hata", success_message)

    def progress_hook(self, data):
        status = data.get("status")
        if status == "downloading":
            filename = os.path.basename(data.get("filename", "video"))
            percent = data.get("_percent_str", "").strip()
            speed = data.get("_speed_str", "").strip()
            eta = data.get("_eta_str", "").strip()
            message = f"Indiriliyor: {filename}"
            if percent:
                message += f" | {percent}"
            if speed:
                message += f" | {speed}"
            if eta:
                message += f" | ETA {eta}"
            self.set_status(message)
        elif status == "finished":
            filename = os.path.basename(data.get("filename", "video"))
            self.log(f"Indirme tamamlandi, birlestirme yapiliyor: {filename}")
            self.set_status("Dosya indirildi, son islem yapiliyor...")

    def prepare_download(self, url):
        try:
            preview_opts = build_ydl_opts(os.path.join(BASE_DIR, "video.mp4"), self.progress_hook)
            with yt_dlp.YoutubeDL(preview_opts) as ydl:
                info = ydl.extract_info(url, download=False)
            title = sanitize_filename(info.get("title") or "video")
            self.log(f"Bulunan icerik: {title}")
            self.log_queue.put(("prompt_save", {"url": url, "title": title}))
        except Exception as exc:
            self.log(f"Hata: {exc}")
            self.log_queue.put(("done", f"Hata olustu: {exc}"))

    def prompt_save_location(self, url, title):
        initial_dir = os.path.join(BASE_DIR, "downloads")
        os.makedirs(initial_dir, exist_ok=True)

        save_path = filedialog.asksaveasfilename(
            title="Videoyu Kaydet",
            initialdir=initial_dir,
            initialfile=f"{title}.mp4",
            defaultextension=".mp4",
            filetypes=[("MP4 Video", "*.mp4"), ("Tum Dosyalar", "*.*")],
        )

        if not save_path:
            self.progress.stop()
            self.is_downloading = False
            self.download_button.configure(state="normal")
            self.set_status("Kaydetme iptal edildi.")
            self.log("Kullanici kaydetme islemini iptal etti.")
            return

        self.save_path_var.set(save_path)
        self.log(f"Kayit konumu secildi: {save_path}")
        self.set_status("Video indiriliyor...")

        worker = threading.Thread(
            target=self.download_video,
            args=(url, save_path),
            daemon=True,
        )
        worker.start()

    def download_video(self, url, save_path):
        try:
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            ydl_opts = build_ydl_opts(save_path, self.progress_hook)

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            self.log("Islem basariyla tamamlandi.")
            self.log_queue.put(("done", f"Tamamlandi: Video kaydedildi -> {save_path}"))
        except Exception as exc:
            self.log(f"Hata: {exc}")
            self.log_queue.put(("done", f"Hata olustu: {exc}"))


def main():
    root = tk.Tk()
    app = VideoDownloaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
