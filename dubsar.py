import json
import subprocess
import sys
import threading

try:
    import customtkinter as ctk
except ImportError:
    print("CustomTkinter not found. Install with:")
    print("  pip install customtkinter")
    sys.exit(1)

from tkinter import filedialog



def find_ytdlp_cmd():
    try:
        subprocess.run(["yt-dlp", "--version"], capture_output=True, check=True)
        return ["yt-dlp"]
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    try:
        subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--version"],
            capture_output=True, check=True
        )
        return [sys.executable, "-m", "yt_dlp"]
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass
    return None


def get_chapters(url: str, cmd: list[str]) -> tuple[str, list[dict], str]:
    result = subprocess.run(
        cmd + ["--dump-json", "--no-download", url],
        capture_output=True, text=True, check=True
    )
    data = json.loads(result.stdout)
    title = data.get("title", "")
    chapters = data.get("chapters") or []
    description = data.get("description", "")
    return title, chapters, description


def format_time(seconds: float) -> str:
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def format_chapters(title: str, chapters: list[dict], fmt: str) -> str:
    lines = []
    if title:
        lines.append(f"# {title}")
        lines.append("")
    for i, ch in enumerate(chapters):
        t = format_time(ch["start_time"])
        name = ch.get("title", f"Chapter {i + 1}")
        if fmt == "numbered":
            lines.append(f"{i + 1}. {name} {t}")
        elif fmt == "dash":
            lines.append(f"{t} – {name}")
        else:
            lines.append(f"{t} {name}")
    return "\n".join(lines)



C = {
    "bg":           "#F5EDE0",
    "bg_dark":      "#EBE1D1",
    "card":         "#FAF6EF",
    "card_border":  "#DDD5C5",
    "text":         "#3D352A",
    "text_dim":     "#8A7E6E",
    "text_light":   "#B5AA97",
    "accent":       "#B85C38",
    "accent_hover": "#A04E2E",
    "accent_light": "#D4956B",
    "success":      "#6B8F5E",
    "error":        "#B54A4A",
}


class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("yt-chapters")
        self.geometry("660x560")
        self.minsize(520, 440)
        self.configure(fg_color=C["bg"])

        ctk.set_appearance_mode("light")

        self.ytdlp_cmd = find_ytdlp_cmd()
        self.current_title = ""
        self.current_chapters = []

        self.grid_rowconfigure(4, weight=1)
        self.grid_columnconfigure(0, weight=1)

        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.grid(row=0, column=0, padx=28, pady=(24, 0), sticky="w")

        ctk.CTkLabel(
            title_frame, text="yt-chapters",
            font=ctk.CTkFont(family="Georgia", size=24, slant="italic"),
            text_color=C["text"]
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame, text="paste a youtube url, get chapters",
            font=ctk.CTkFont(family="Helvetica", size=12),
            text_color=C["text_dim"]
        ).pack(anchor="w", pady=(2, 0))

        url_frame = ctk.CTkFrame(self, fg_color="transparent")
        url_frame.grid(row=1, column=0, padx=28, pady=(18, 0), sticky="ew")
        url_frame.grid_columnconfigure(0, weight=1)

        self.url_entry = ctk.CTkEntry(
            url_frame,
            placeholder_text="https://www.youtube.com/watch?v=...",
            font=ctk.CTkFont(family="Menlo", size=13),
            height=40, corner_radius=10, border_width=1,
            fg_color=C["card"], border_color=C["card_border"],
            text_color=C["text"], placeholder_text_color=C["text_light"]
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self.url_entry.bind("<Return>", lambda e: self.fetch())

        self.fetch_btn = ctk.CTkButton(
            url_frame, text="Fetch", width=90, height=40,
            corner_radius=10,
            font=ctk.CTkFont(family="Helvetica", size=13, weight="bold"),
            fg_color=C["accent"], hover_color=C["accent_hover"],
            text_color="#FAF6EF", command=self.fetch
        )
        self.fetch_btn.grid(row=0, column=1)

        mid_frame = ctk.CTkFrame(self, fg_color="transparent")
        mid_frame.grid(row=2, column=0, padx=28, pady=(12, 0), sticky="ew")

        ctk.CTkLabel(
            mid_frame, text="format:",
            font=ctk.CTkFont(family="Helvetica", size=12),
            text_color=C["text_dim"]
        ).pack(side="left")

        self.fmt_var = ctk.StringVar(value="plain")
        for val, label in [("plain", "0:00 Title"), ("numbered", "1. Title 0:00"), ("dash", "0:00 – Title")]:
            ctk.CTkRadioButton(
                mid_frame, text=label,
                variable=self.fmt_var, value=val,
                font=ctk.CTkFont(family="Menlo", size=11),
                text_color=C["text_dim"],
                fg_color=C["accent"], hover_color=C["accent_light"],
                border_color=C["card_border"],
                radiobutton_width=16, radiobutton_height=16,
                command=self.reformat
            ).pack(side="left", padx=(14, 0))

        self.status_label = ctk.CTkLabel(
            mid_frame, text="",
            font=ctk.CTkFont(family="Helvetica", size=11),
            text_color=C["text_dim"]
        )
        self.status_label.pack(side="right")

        ctk.CTkFrame(
            self, fg_color=C["card_border"], height=1
        ).grid(row=3, column=0, padx=28, pady=(14, 0), sticky="ew")

        output_card = ctk.CTkFrame(
            self, fg_color=C["card"],
            corner_radius=12, border_width=1,
            border_color=C["card_border"]
        )
        output_card.grid(row=4, column=0, padx=28, pady=(14, 0), sticky="nsew")
        output_card.grid_rowconfigure(0, weight=1)
        output_card.grid_columnconfigure(0, weight=1)

        self.output = ctk.CTkTextbox(
            output_card,
            font=ctk.CTkFont(family="Menlo", size=12),
            fg_color=C["card"], text_color=C["text"],
            corner_radius=10, border_width=0, wrap="word",
            activate_scrollbars=True,
            scrollbar_button_color=C["card_border"],
            scrollbar_button_hover_color=C["text_light"]
        )
        self.output.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)

        self.output.insert("0.0", "chapters will appear here…")
        self.output.configure(text_color=C["text_light"])
        self._placeholder = True

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=5, column=0, padx=28, pady=(14, 22), sticky="ew")

        btn_kw = dict(
            height=36, corner_radius=9,
            font=ctk.CTkFont(family="Helvetica", size=12),
            border_width=1
        )

        ctk.CTkButton(
            btn_frame, text="Copy", width=80,
            fg_color=C["bg_dark"], hover_color=C["card_border"],
            text_color=C["text"], border_color=C["card_border"],
            command=self.copy, **btn_kw
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_frame, text="Save as .txt", width=110,
            fg_color=C["bg_dark"], hover_color=C["card_border"],
            text_color=C["text"], border_color=C["card_border"],
            command=self.save, **btn_kw
        ).pack(side="left")

        ctk.CTkButton(
            btn_frame, text="Clear", width=70,
            fg_color="transparent", hover_color=C["bg_dark"],
            text_color=C["text_light"], border_color=C["card_border"],
            command=self.clear, **btn_kw
        ).pack(side="right")

        if not self.ytdlp_cmd:
            self.set_status("yt-dlp not found — pip install yt-dlp", error=True)
            self.fetch_btn.configure(state="disabled")


    def set_status(self, text, error=False, success=False):
        color = C["text_dim"]
        if error:
            color = C["error"]
        elif success:
            color = C["success"]
        self.status_label.configure(text=text, text_color=color)

    def _clear_placeholder(self):
        if self._placeholder:
            self.output.delete("0.0", "end")
            self.output.configure(text_color=C["text"])
            self._placeholder = False

    def set_output(self, text):
        self._clear_placeholder()
        self.output.delete("0.0", "end")
        self.output.insert("0.0", text)


    def fetch(self):
        url = self.url_entry.get().strip()
        if not url:
            self.set_status("paste a url first")
            return

        self.set_status("fetching…")
        self.fetch_btn.configure(state="disabled")
        self._clear_placeholder()
        self.output.delete("0.0", "end")

        def work():
            try:
                title, chapters, description = get_chapters(url, self.ytdlp_cmd)
                self.after(0, lambda: self.on_result(title, chapters, description))
            except subprocess.CalledProcessError as e:
                err = e.stderr.strip() if e.stderr else str(e)
                self.after(0, lambda: self.on_error(err))
            except Exception as e:
                self.after(0, lambda: self.on_error(str(e)))

        threading.Thread(target=work, daemon=True).start()

    def on_result(self, title, chapters, description):
        self.fetch_btn.configure(state="normal")
        self.current_title = title
        self.current_chapters = chapters

        if chapters:
            self.set_status(f"{len(chapters)} chapters", success=True)
            self.set_output(format_chapters(title, chapters, self.fmt_var.get()))
        else:
            self.set_status("no chapters — showing description")
            if description:
                self.set_output(f"# {title}\n\n{description}")
            else:
                self.set_output("no chapters or description found")

    def on_error(self, err):
        self.fetch_btn.configure(state="normal")
        self.set_status("error", error=True)
        self.set_output(f"Error:\n{err}")

    def reformat(self):
        if not self.current_chapters:
            return
        self.set_output(
            format_chapters(self.current_title, self.current_chapters, self.fmt_var.get())
        )

    def copy(self):
        text = self.output.get("0.0", "end").strip()
        if text and not self._placeholder:
            self.clipboard_clear()
            self.clipboard_append(text)
            self.set_status("copied", success=True)

    def save(self):
        text = self.output.get("0.0", "end").strip()
        if not text or self._placeholder:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")],
            initialfile="chapters.txt"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            self.set_status("saved", success=True)

    def clear(self):
        self.url_entry.delete(0, "end")
        self.output.delete("0.0", "end")
        self.output.insert("0.0", "chapters will appear here…")
        self.output.configure(text_color=C["text_light"])
        self._placeholder = True
        self.set_status("")
        self.current_title = ""
        self.current_chapters = []


if __name__ == "__main__":
    app = App()
    app.mainloop()
