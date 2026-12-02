"""Interfaz de escritorio de ESimulator."""

from datetime import datetime
from math import ceil
from pathlib import Path
import sys
import tkinter as tk
from tkinter import font, messagebox, ttk
import webbrowser

from .catalog import AREAS, SOURCES, TOPICS
from .exam import Bank, EXAM_BLOCKS, FULL, LETTERS, Profile, SHORT, TOPIC_NAMES
from .library import find_pages, index_size
from .visuals import area_icon, exam_figure


THEMES = {
    "Claro": {
        "bg": "#f1f3fa", "paper": "#ffffff", "text": "#17203a", "muted": "#4d5977",
        "line": "#d8dff0", "accent": "#3e46b9", "accent_text": "#ffffff",
        "soft": "#e9edff", "hero": "#192446", "hero_text": "#ffffff",
        "hero_muted": "#ccdaff", "hero_line": "#29375b", "hero_highlight": "#87e7d2",
        "issue": "#a12739", "issue_fill": "#fce8ee", "success": "#11634f", "success_fill": "#e1f5ee",
        "warn": "#884912", "warn_fill": "#fff2dd",
    },
    "Oscuro": {
        "bg": "#0d1326", "paper": "#172039", "text": "#f2f5ff", "muted": "#bec8e8",
        "line": "#3b496f", "accent": "#b7bdff", "accent_text": "#151c3f",
        "soft": "#28365c", "hero": "#192446", "hero_text": "#f5f7ff",
        "hero_muted": "#ccdaff", "hero_line": "#2a3961", "hero_highlight": "#87e7d2",
        "issue": "#ffb4c7", "issue_fill": "#3c2339", "success": "#91e9cc", "success_fill": "#183c40",
        "warn": "#ffce92", "warn_fill": "#3f312d",
    },
    "Alto contraste": {
        "bg": "#000000", "paper": "#0b0b0b", "text": "#ffffff", "muted": "#e5e5e5",
        "line": "#d9d9d9", "accent": "#f9ed76", "accent_text": "#000000",
        "soft": "#23210c", "hero": "#101010", "hero_text": "#ffffff",
        "hero_muted": "#e5e5e5", "hero_line": "#373737", "hero_highlight": "#f9ed76",
        "issue": "#ffb4a9", "issue_fill": "#301710", "success": "#98f4ca", "success_fill": "#082e22",
        "warn": "#ffe378", "warn_fill": "#302800",
    },
}


def update_scrollbar(scrollbar, target, first, last):
    scrollbar.set(first, last)
    overflow = float(first) > 0 or float(last) < 0.99999
    if overflow and not scrollbar.winfo_manager():
        scrollbar.pack(side="right", fill="y", before=target)
    elif not overflow and scrollbar.winfo_manager():
        scrollbar.pack_forget()


class ScrollFrame(tk.Frame):
    def __init__(self, parent, background, height=None):
        super().__init__(parent, bg=background)
        self.canvas = tk.Canvas(self, bg=background, highlightthickness=0, takefocus=False)
        if height is not None:
            self.canvas.configure(height=height)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="ES.Vertical.TScrollbar")
        self.canvas.configure(yscrollcommand=lambda first, last: update_scrollbar(self.scrollbar, self.canvas, first, last))
        self.canvas.pack(side="left", fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=background)
        self.window = self.canvas.create_window(0, 0, anchor="nw", window=self.content)
        self.content.bind("<Configure>", self.update_region)
        self.canvas.bind("<Configure>", self.update_region)

    def update_region(self, _event=None):
        width = self.canvas.winfo_width()
        if float(self.canvas.itemcget(self.window, "width")) != width:
            self.canvas.itemconfigure(self.window, width=width)
        bounds = self.canvas.bbox(self.window)
        if bounds:
            self.canvas.configure(scrollregion=bounds)

    def scroll(self, units):
        if not self.scrollbar.winfo_manager():
            return False
        self.canvas.yview_scroll(units, "units")
        return True


def percentage(count, total):
    value = count * 100 / total if total else 0
    return f"{value:.1f}".removesuffix(".0").replace(".", ",") + " %"


class App:
    def __init__(self, root, bank=None, profile=None):
        self.root = root
        self.bank = bank or Bank()
        self.profile = profile or Profile()
        self.view = ""
        self.timer = None
        self.exam_scroll = None
        self.root.title("ESimulator · EGEL Plus ISOFT")
        self.dpi_scale = max(1, self.root.winfo_fpixels("1i") / 96)
        screen_w, screen_h = root.winfo_screenwidth(), root.winfo_screenheight()
        width = min(round(1536 * self.dpi_scale), round(screen_w * .9))
        height = min(round(1000 * self.dpi_scale), round(screen_h * .88))
        self.root.geometry(f"{width}x{height}+{(screen_w - width) // 2}+{(screen_h - height) // 3}")
        self.root.minsize(min(width, round(760 * self.dpi_scale)), min(height, round(520 * self.dpi_scale)))
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<MouseWheel>", self.on_wheel)
        self.root.bind("<Alt-Left>", lambda event: self.navigate_delta(-1))
        self.root.bind("<Alt-Right>", lambda event: self.navigate_delta(1))
        self.root.bind("<Control-p>", lambda event: self.toggle_pause())
        self.root.bind("<F6>", lambda event: self.focus_question())
        self.root.bind("<FocusIn>", self.on_focus, add="+")
        for letter in LETTERS:
            self.root.bind(f"<Alt-KeyPress-{letter.lower()}>", lambda event, i=LETTERS.index(letter): self.choose(i))
        self.apply_preferences()
        self.home()
        self.root.after(180, self.tick)

    @property
    def active(self):
        return self.profile.active

    def apply_preferences(self):
        prefs = self.profile.preferences
        colors = THEMES[prefs["theme"]]
        brightness = prefs["brightness"] / 100

        def adjust(color):
            components = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
            return "#" + "".join(f"{round(component * brightness):02x}" for component in components)

        self.colors = {name: adjust(color) for name, color in colors.items()}
        sizes = {"brand": 18, "hero": 36, "title": 27, "section": 17, "body": 12,
                 "strong": 12, "small": 10, "tiny": 9, "clock": 17, "number": 24,
                 "symbol": 16, "figure": 29, "question": 15}
        self.fonts = {
            key: font.Font(self.root, family="Segoe UI" if key != "clock" else "Consolas",
                           size=round(value * prefs["size"] / 100),
                           weight="bold" if key in ("brand", "hero", "title", "section", "strong",
                                                    "clock", "number", "figure", "question") else "normal")
            for key, value in sizes.items()
        }
        self.root.configure(bg=self.colors["bg"])
        style = ttk.Style(self.root)
        style.theme_use("clam")
        colors = self.colors
        style.configure("ES.Treeview", font=self.fonts["small"], rowheight=self.fonts["small"].metrics("linespace") + 15,
                        background=colors["paper"], fieldbackground=colors["paper"], foreground=colors["text"],
                        borderwidth=0, bordercolor=colors["line"], relief="flat")
        style.map("ES.Treeview", background=[("selected", colors["accent"])],
                  foreground=[("selected", colors["accent_text"])])
        style.configure("ES.Treeview.Heading", font=self.fonts["strong"], padding=(9, 8),
                        background=colors["soft"], foreground=colors["text"], relief="flat",
                        bordercolor=colors["line"], lightcolor=colors["soft"], darkcolor=colors["soft"])
        style.map("ES.Treeview.Heading", background=[("active", colors["soft"])])
        style.configure("ES.Vertical.TScrollbar", background=colors["line"], troughcolor=colors["bg"],
                        bordercolor=colors["bg"], arrowcolor=colors["muted"], lightcolor=colors["line"],
                        darkcolor=colors["line"], arrowsize=12)
        style.configure("TCombobox", fieldbackground=colors["paper"], background=colors["soft"],
                        foreground=colors["text"], arrowcolor=colors["text"], bordercolor=colors["line"],
                        selectbackground=colors["soft"], selectforeground=colors["text"])
        style.map("TCombobox", fieldbackground=[("readonly", colors["paper"])],
                  foreground=[("readonly", colors["text"])])

    def frame(self, parent, tone="bg", **kwargs):
        return tk.Frame(parent, bg=self.colors[tone], **kwargs)

    def label(self, parent, text, size="body", color="text", tone=None, **kwargs):
        return tk.Label(parent, text=text, font=self.fonts[size], fg=self.colors[color],
                        bg=self.colors[tone] if tone else parent.cget("bg"), anchor="w", justify="left", **kwargs)

    def wrap(self, container, widget, space=12):
        def update(event):
            width = max(90, (event.width - space) // 4 * 4)
            if int(widget.cget("wraplength")) != width:
                widget.configure(wraplength=width)
        container.bind("<Configure>", update, add="+")

    def block_text(self, parent, text, size="body", color="text", padx=0, pady=0, auto_wrap=True):
        holder = self.frame(parent)
        holder.configure(bg=parent.cget("bg"))
        holder.pack(fill="x", padx=padx, pady=pady)
        label = self.label(holder, text, size, color)
        label.pack(fill="x")
        if auto_wrap:
            self.wrap(holder, label, 3)
        return label

    def button(self, parent, title, command, kind="plain", small=False, **kwargs):
        fill, ink, border = {
            "primary": ("accent", "accent_text", "accent"),
            "plain": ("paper", "text", "line"),
            "soft": ("soft", "text", "line"),
            "hero": ("paper", "text", "paper"),
        }[kind]
        settings = {
            "text": title, "command": command, "font": self.fonts["small" if small else "strong"],
            "bg": self.colors[fill], "fg": self.colors[ink], "activebackground": self.colors["soft"],
            "activeforeground": self.colors["text"], "relief": "flat", "bd": 1, "highlightthickness": 1,
            "highlightbackground": self.colors[border], "highlightcolor": self.colors["accent"],
            "padx": 8 if small else 14, "pady": 3 if small else 7, "cursor": "hand2", "takefocus": True,
            "disabledforeground": self.colors["muted"],
        }
        settings.update(kwargs)
        button = tk.Button(parent, **settings)
        button.bind("<Return>", lambda event: button.invoke())
        button.bind("<FocusIn>", lambda event: button.configure(relief="solid"))
        button.bind("<FocusOut>", lambda event: button.configure(relief="flat"))
        return button

    def card(self, parent):
        return self.frame(parent, "paper", highlightthickness=1, highlightbackground=self.colors["line"])

    def reset(self, name, exam_header=False):
        self.view = name
        self.timer = None
        self.exam_scroll = None
        for child in self.root.winfo_children():
            child.destroy()
        bar = self.frame(self.root, "paper", highlightthickness=1, highlightbackground=self.colors["line"])
        bar.pack(fill="x")
        actions = self.frame(bar, "paper")
        actions.pack(side="right", padx=25, pady=10)
        if exam_header:
            active = self.active
            if active.pausable:
                if active.state == "running":
                    self.button(actions, "Pausar", self.toggle_pause, "soft", small=True).pack(side="right")
                self.timer = self.label(actions, "", "clock", "accent")
                self.timer.pack(side="right", padx=14)
                self.refresh_clock()
            else:
                if active.state == "running":
                    self.button(actions, "Guardar y salir", self.home, small=True).pack(side="right", padx=(12, 0))
                self.label(actions, "Sin cronómetro", "small", "muted").pack(side="right")
        else:
            self.button(actions, "Accesibilidad", self.settings, small=True).pack(side="right")
            if name != "home":
                self.button(actions, "Inicio", self.home, small=True).pack(side="right", padx=8)
            if name == "home":
                self.button(actions, "Biblioteca", self.library, small=True).pack(side="right", padx=7)
                self.button(actions, "Historial", self.history, small=True).pack(side="right")
        mark = self.label(bar, "ES", "strong", "accent_text", tone="accent", padx=7, pady=4)
        mark.pack(side="left", padx=(25, 10), pady=10)
        brand = self.label(bar, "ESimulator", "brand")
        brand.pack(side="left", padx=(0, 15), pady=10)
        subtitle = self.label(bar, "EGEL Plus  /  ISOFT", "small", "muted")
        subtitle.pack(side="left")

        def fit_header(event):
            needed = actions.winfo_reqwidth() + mark.winfo_reqwidth() + brand.winfo_reqwidth() + subtitle.winfo_reqwidth() + 115
            if event.width >= needed and not subtitle.winfo_manager():
                subtitle.pack(side="left")
            elif event.width < needed and subtitle.winfo_manager():
                subtitle.pack_forget()
        bar.bind("<Configure>", fit_header, add="+")

    def page(self, fixed=False):
        if fixed:
            body = self.frame(self.root)
            body.pack(fill="both", expand=True, pady=(15, 12))
        else:
            scroll = ScrollFrame(self.root, self.colors["bg"])
            scroll.pack(fill="both", expand=True, pady=(15, 12))
            body = scroll.content
        content = self.frame(body, padx=24)
        content.pack(fill="both" if fixed else "x", expand=fixed)

        def center(event):
            pad = max(24, (event.width - round(1400 * self.dpi_scale)) // 2)
            if int(content.cget("padx")) != pad:
                content.configure(padx=pad)
        body.bind("<Configure>", center, add="+")
        return content

    def home(self):
        self.reset("home")
        page = self.page()
        hero = self.frame(page, "hero")
        hero.pack(fill="x", pady=(5, 13))
        figure = exam_figure(hero, self.colors, self.fonts)
        figure.pack(side="right", padx=(6, 18), pady=14)
        overview = self.frame(hero, "hero")
        overview.pack(side="left", fill="both", expand=True, padx=(25, 5), pady=19)
        self.label(overview, "PREPARACIÓN PARA EL EGEL PLUS", "tiny", "hero_highlight").pack(anchor="w")
        self.block_text(overview, "Ingeniería de Software", "hero", "hero_text", pady=(5, 3))
        self.block_text(overview, "Practica por tema o recorre las dos sesiones del examen.",
                        "body", "hero_muted", pady=(0, 10))
        self.label(overview, "9 horas en el simulacro con cronómetro", "small", "hero_text").pack(anchor="w")
        if self.active:
            self.button(overview, "Continuar intento", self.show_attempt, "hero", small=True).pack(anchor="w", pady=(10, 0))

        def fit_hero(event):
            size = self.profile.preferences["size"] / 100
            draw_width = min(round(470 * self.dpi_scale * size), round(event.width * .43))
            enough = draw_width >= round(345 * self.dpi_scale * size)
            available_height = max(self.root.winfo_height(), self.root.winfo_reqheight())
            compact = available_height / self.dpi_scale < 725
            figure_height = 168 if compact else 214
            if int(figure.cget("height")) != figure_height:
                figure.configure(height=figure_height)
            if enough:
                if not figure.winfo_manager():
                    figure.pack(side="right", padx=(6, 18), pady=14, before=overview)
                if int(figure.cget("width")) != draw_width:
                    figure.configure(width=draw_width)
            elif figure.winfo_manager():
                figure.pack_forget()
        hero.bind("<Configure>", fit_hero, add="+")

        modes = self.frame(page)
        modes.pack(fill="x", pady=(0, 15))
        modes.columnconfigure((0, 1), weight=1, uniform="mode")
        mode_cards = (
            ("Simulacro completo", "203 reactivos en dos sesiones. Revisa tus respuestas al entregar.",
             "Iniciar simulacro", self.begin_exam,
             "Entrena con el formato completo. Resuelve tres bloques que suman hasta 9 horas si activas el cronómetro. "
             "La clave y las explicaciones aparecen al terminar para mantener las condiciones del simulacro."),
            ("Práctica mixta", "Preguntas de todas las áreas, sin límite de tiempo y con explicación inmediata.",
             "Iniciar práctica mixta", self.begin_practice,
             "Combina Ingeniería de Software, comprensión lectora y redacción en un solo bloque. "
             "Selecciona una opción para guardarla o haz doble clic para comprobarla y leer la explicación."),
        )
        summaries = []
        for column, (title, summary, action, command, detail) in enumerate(mode_cards):
            panel = self.card(modes)
            panel.grid(row=0, column=column, sticky="nsew", padx=(0, 6) if column == 0 else (6, 0))
            self.frame(panel, "accent" if column == 0 else "success", height=3).pack(fill="x")
            header = self.frame(panel, "paper")
            header.pack(fill="x", padx=16, pady=(8, 0))
            info = self.button(header, "ⓘ", lambda t=title, d=detail: self.mode_help(t, d), "soft", small=True,
                               font=self.fonts["symbol"], padx=5, pady=0)
            info.pack(side="right")
            self.label(header, title, "section").pack(side="left")
            summaries.append(self.block_text(panel, summary, "small", "muted", padx=16, pady=(3, 10), auto_wrap=False))
            self.button(panel, action, command, "primary" if column == 0 else "soft",
                        small=True, pady=5).pack(anchor="w", padx=16, pady=(0, 12))

        def fit_modes(event):
            room = max(100, event.width // 2 - 56)
            for summary in summaries:
                if int(summary.cget("wraplength")) != room:
                    summary.configure(wraplength=room)
        modes.bind("<Configure>", fit_modes, add="+")

        heading = self.frame(page)
        heading.pack(fill="x", pady=(4, 6))
        self.label(heading, "Practicar por área", "section").pack(side="left")
        self.label(heading, f"{len(self.bank.questions)} reactivos en el banco", "small", "accent",
                   tone="soft", padx=9, pady=4).pack(side="right")
        grid = self.frame(page)
        grid.pack(fill="x", pady=(0, 12))
        for column in range(3):
            grid.columnconfigure(column, weight=1, uniform="areas")
        descriptions = (
            "Requisitos, elicitación y trazabilidad",
            "Arquitectura, componentes e interfaces",
            "Lenguajes, entornos, datos y plataformas",
            "Planeación, calidad y metodologías",
            "Identificación, interpretación y evaluación",
            "Claridad, gramática y ortografía",
        )
        cells = []
        captions = []
        for index, (code, title) in enumerate(AREAS.items()):
            cell = self.card(grid)
            cells.append(cell)
            cell.grid(row=index // 3, column=index % 3, sticky="nsew", padx=(0, 8), pady=(0, 8))
            row = self.frame(cell, "paper")
            row.pack(fill="x", padx=11, pady=11)
            area_icon(row, code, self.colors, round(34 * self.dpi_scale)).pack(side="left", anchor="n", padx=(0, 8))
            lines = self.frame(row, "paper")
            lines.pack(side="left", fill="x", expand=True)
            action = self.button(lines, f"{title} →", lambda c=code: self.begin_practice(area=c),
                                 anchor="w", justify="left", padx=0, pady=1, fg=self.colors["accent"])
            action.pack(fill="x")
            captions.append(action)
            captions.append(self.block_text(lines, descriptions[index], "small", "muted", auto_wrap=False))

        previous_count = 3
        previous_width = 0

        def fit_grid(event):
            nonlocal previous_count, previous_width
            count = 3 if event.width >= round(870 * self.dpi_scale * self.profile.preferences["size"] / 100) else 2
            width = max(100, event.width // count - round(76 * self.dpi_scale))
            if width != previous_width:
                previous_width = width
                for caption in captions:
                    caption.configure(wraplength=width)
            if count != previous_count:
                previous_count = count
                grid.columnconfigure(2, weight=int(count == 3), uniform="areas" if count == 3 else "")
                for index, cell in enumerate(cells):
                    cell.grid_configure(row=index // count, column=index % count)
        grid.bind("<Configure>", fit_grid, add="+")
        foot = self.frame(page)
        foot.pack(fill="x", pady=(0, 12))
        self.label(foot, "Proyecto independiente de preparación", "small", "muted").pack(side="left")
        self.button(foot, "Guía de Ceneval", lambda: webbrowser.open(SOURCES["egel"][1]), small=True).pack(side="right")

    def mode_help(self, title, detail):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.configure(bg=self.colors["paper"])
        dialog.transient(self.root)
        dialog.resizable(False, False)
        self.label(dialog, title, "section", padx=22, pady=15).pack(fill="x")
        text = self.label(dialog, detail, wraplength=round(410 * self.dpi_scale), padx=22, pady=3)
        text.pack(fill="x")
        action = self.button(dialog, "Entendido", dialog.destroy, "primary")
        action.pack(anchor="e", padx=22, pady=16)
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_reqheight()) // 3
        dialog.geometry(f"+{max(0, x)}+{max(0, y)}")
        dialog.grab_set()
        action.focus_set()

    def confirm_replace(self):
        return not self.active or messagebox.askyesno(
            "Reemplazar intento", "Hay un intento guardado. ¿Deseas descartarlo y empezar uno nuevo?", parent=self.root)

    def begin_exam(self):
        if self.confirm_replace():
            self.profile.active = self.bank.new_exam(self.profile.preferences["timed"])
            self.profile.save()
            self.show_attempt()

    def begin_practice(self, area=None, topic=None):
        if self.confirm_replace():
            self.profile.active = self.bank.new_practice(area, topic)
            self.profile.active.start_block()
            self.profile.save()
            self.show_attempt()

    def show_attempt(self):
        attempt = self.active
        if attempt and attempt.state == "paused" and not attempt.pausable:
            attempt.resume()
            self.profile.save()
        if attempt is None:
            self.home()
        elif attempt.state == "done":
            self.results(self.profile.finish())
        elif attempt.state == "running" and not attempt.can_answer():
            self.finish_block(force=True)
        elif attempt.state == "running":
            self.exam()
        else:
            self.intermission()

    def intermission(self):
        attempt = self.active
        self.reset("intermission", exam_header=True)
        page = self.page()
        card = self.card(page)
        card.pack(fill="x", padx=34, pady=32)
        if attempt.state == "ready":
            title = "Tu simulacro"
            text = ("Tendrás una sesión disciplinar de 4 h 30 min y una segunda sesión con 2 h 30 min "
                    "disciplinares y 2 h de Lenguaje y Comunicación. Puedes marcar reactivos y revisarlos dentro de cada bloque.")
            if attempt.current["seconds"] is None:
                text += " Este intento está configurado sin cronómetro."
            action, command = "Comenzar la primera sesión", self.start_block
        elif attempt.state == "paused":
            title = "Intento en pausa"
            text = "Reanuda el intento para volver a ver el reactivo y contestar. Puedes salir al inicio y conservar tu progreso."
            action, command = "Reanudar", self.toggle_pause
        else:
            title = "Receso entre sesiones" if attempt.block == 0 else "Fin de la parte disciplinar"
            next_block = attempt.blocks[attempt.block + 1]
            duration = f" · {next_block['seconds'] // 60} min" if next_block["seconds"] is not None else " · sin cronómetro"
            text = f"A continuación: {next_block['label']}{duration}. El bloque anterior ya está entregado."
            action, command = "Continuar al siguiente bloque", self.start_block
        self.block_text(card, title, "title", padx=25, pady=(22, 6))
        self.block_text(card, text, "body", "muted", padx=25, pady=(4, 18))
        row = self.frame(card, "paper")
        row.pack(fill="x", padx=25, pady=(0, 23))
        primary = self.button(row, action, command, "primary")
        primary.pack(side="left")
        self.button(row, "Volver al inicio", self.home).pack(side="left", padx=8)
        primary.focus_set()

    def start_block(self):
        if self.active and self.active.start_block():
            self.profile.save()
            self.show_attempt()

    def toggle_pause(self):
        if self.view not in ("exam", "intermission") or self.active is None or not self.active.pausable:
            return
        if self.active.state == "running":
            changed = self.active.pause()
        elif self.active.state == "paused":
            changed = self.active.resume()
        else:
            return
        if changed:
            self.profile.save()
        self.show_attempt()

    def refresh_clock(self):
        if not self.timer or not self.active:
            return
        seconds = self.active.remaining()
        if self.profile.preferences["hide_clock"]:
            display = {"ready": "Tiempo oculto", "running": "Tiempo oculto", "paused": "En pausa",
                       "break": "Bloque entregado"}.get(self.active.state, "")
        else:
            if seconds is None:
                seconds = self.active.current["seconds"] if self.active.state == "ready" else 0
            minutes, second = divmod(ceil(seconds), 60)
            hour, minute = divmod(minutes, 60)
            display = f"{hour:02d}:{minute:02d}:{second:02d}"
            if self.active.state == "break":
                display = "Bloque entregado"
        color = "warn" if seconds is not None and seconds <= 300 and self.active.state == "running" else "accent"
        self.timer.configure(text=display, fg=self.colors[color])

    def tick(self):
        if self.active and self.active.state == "running" and not self.active.can_answer():
            self.finish_block(force=True)
        self.refresh_clock()
        self.root.after(180, self.tick)

    def exam(self, scroll_to=0):
        attempt = self.active
        self.reset("exam", exam_header=True)
        layout = self.page(fixed=True)
        side = self.card(layout)
        side.pack(side="right", anchor="n", padx=(14, 0))
        main = self.card(layout)
        main.pack(side="left", fill="both", expand=True)
        current = attempt.current
        strip = self.frame(main, "soft")
        strip.pack(fill="x")
        self.label(strip, current["label"], "small", "accent", padx=17, pady=8).pack(side="left")
        self.exam_scroll = ScrollFrame(main, self.colors["paper"])
        self.exam_scroll.pack(fill="both", expand=True, padx=(15, 9), pady=(9, 1))
        self.question_card(self.exam_scroll.content, attempt, attempt.position, allow_answer=True)
        if scroll_to:
            self.exam_scroll.after_idle(self.exam_scroll.canvas.yview_moveto, scroll_to)

        bottom = self.frame(main, "paper")
        bottom.pack(fill="x", padx=9, pady=9)
        first, last = current["start"], current["end"] - 1
        previous = self.button(bottom, "← Anterior", lambda: self.navigate_delta(-1), small=True)
        previous.pack(side="left", padx=4)
        previous.configure(state="disabled" if attempt.position == first else "normal")
        question_id = attempt.question_id
        self.clear_button = self.check_button = None
        if question_id not in attempt.revealed:
            self.clear_button = self.button(bottom, "Quitar respuesta", self.skip, small=True)
            self.clear_button.pack(side="left", padx=4)
        if attempt.mode == SHORT and question_id not in attempt.revealed:
            self.check_button = self.button(bottom, "Comprobar", self.check, "soft", small=True)
            self.check_button.pack(side="left", padx=4)
        if attempt.position == last:
            self.button(bottom, "Entregar", self.finish_block, "primary", small=True).pack(side="right", padx=4)
        else:
            self.button(bottom, "Siguiente →", lambda: self.navigate_delta(1), "primary", small=True).pack(side="right", padx=4)

        self.label(side, "Progreso del bloque", "section").pack(anchor="w", padx=13, pady=(13, 4))
        self.progress_label = self.label(side, "", "small", "muted")
        self.progress_label.pack(anchor="w", padx=13)
        track, self.progress_fill = self.meter(side)
        track.pack(fill="x", padx=13, pady=(7, 12))
        self.label(side, "✓ Contestada    * Marcada", "tiny", "muted").pack(anchor="w", padx=13, pady=(0, 6))
        grid = self.frame(side, "paper")
        grid.pack(fill="x", padx=10, pady=(0, 4))
        controls = self.frame(side, "paper")
        controls.pack(fill="x", padx=11, pady=(0, 9))
        self.make_navigator(grid, controls, first, last)
        self.button(side, "Entregar bloque" if attempt.mode == FULL else "Finalizar práctica",
                    self.finish_block, "soft", small=True).pack(side="bottom", fill="x", padx=11, pady=10)
        self.update_selection()

    def meter(self, parent, color="accent"):
        track = self.frame(parent, "soft", height=5)
        fill = self.frame(track, color)
        fill.place(relwidth=0, relheight=1)
        return track, fill

    def make_navigator(self, grid, controls, first, last):
        columns = 5
        capacity = columns * 5
        pages = ceil((last - first + 1) / capacity)
        self.nav_buttons = {}
        for col in range(columns):
            grid.columnconfigure(col, weight=1)
        info = self.label(controls, "", "small", "muted")
        info.pack(side="left", padx=3)
        current_page = (self.active.position - first) // capacity

        def show(page):
            nonlocal current_page
            current_page = page
            for child in grid.winfo_children():
                child.destroy()
            self.nav_buttons.clear()
            start = first + page * capacity
            end = min(start + capacity, last + 1)
            for pos in range(start, end):
                caption, kind = self.nav_style(pos)
                tile = self.button(grid, caption, lambda p=pos: self.go(p), kind, small=True, width=5, padx=0)
                tile.grid(row=(pos - start) // columns, column=(pos - start) % columns, sticky="ew", padx=2, pady=2)
                self.nav_buttons[pos] = tile
            info.configure(text=f"{start + 1}–{end}")
            previous.configure(state="normal" if page else "disabled")
            following.configure(state="normal" if page + 1 < pages else "disabled")

        following = self.button(controls, "→", lambda: show(current_page + 1), "soft", small=True)
        previous = self.button(controls, "←", lambda: show(current_page - 1), "soft", small=True)
        if pages > 1:
            following.pack(side="right")
            previous.pack(side="right", padx=3)
        show(current_page)

    def nav_style(self, pos):
        attempt = self.active
        item_id = attempt.items[pos][0]
        status = "✓" if item_id in attempt.answers else ""
        if item_id in attempt.revealed and attempt.status(pos) == "Errónea":
            status = "×"
        if item_id in attempt.marked:
            status += "*"
        return f"{pos + 1}{status}", "primary" if pos == attempt.position else "soft" if status else "plain"

    def question_card(self, page, attempt, position, allow_answer=False):
        question_id, order = attempt.items[position]
        q = self.bank.questions[question_id]
        selected = attempt.answers.get(question_id)
        review = not allow_answer or question_id in attempt.revealed
        heading = self.frame(page, "paper")
        heading.pack(fill="x", padx=8, pady=(3, 11))
        self.label(heading, f"Reactivo {position + 1} de {len(attempt.items)}", "section", "accent").pack(side="left")
        if allow_answer:
            marked = question_id in attempt.marked
            self.button(heading, "Marcada · quitar" if marked else "Marcar para revisar",
                        self.mark, "soft" if marked else "plain", small=True).pack(side="right")
        else:
            status = attempt.status(position)
            color = {"Correcta": "success", "Errónea": "issue", "Omitida": "warn"}[status]
            self.label(heading, status, "small", color, tone=f"{color}_fill", padx=10, pady=5).pack(side="right")
        if q.passage:
            passage = self.frame(page, "soft")
            passage.pack(fill="x", padx=8, pady=(3, 10))
            self.frame(passage, "accent", height=2).pack(fill="x")
            self.block_text(passage, q.passage_title, "strong", padx=13, pady=(9, 1))
            self.block_text(passage, q.passage_body, padx=13, pady=(2, 10))
        self.focus_target = self.block_text(page, q.stem, "question", padx=8, pady=(3, 14))
        self.focus_target.configure(takefocus=True, highlightthickness=1,
                                    highlightbackground=self.colors["paper"], highlightcolor=self.colors["accent"])
        self.answer_buttons = []
        for index, option in enumerate(order):
            prefix = LETTERS[index]
            if review and option == 0:
                prefix += " · Correcta"
            if review and index == selected:
                prefix += " · Tu respuesta"
            holder = self.frame(page, "paper")
            holder.pack(fill="x", padx=8, pady=4)
            if allow_answer and not review:
                widget = self.button(holder, "", lambda i=index: self.choose(i), "plain",
                                     anchor="w", justify="left", wraplength=580, padx=12, pady=10, font=self.fonts["body"])
                self.answer_buttons.append((holder, widget, q.options[option]))
                if attempt.mode == SHORT:
                    widget.bind("<Double-Button-1>", lambda event, i=index: self.verify_choice(i))
            else:
                color = "success" if option == 0 else "issue" if selected == index else None
                holder.configure(bg=self.colors[color or "line"])
                widget = self.label(holder, f"{prefix}     {q.options[option]}", "body", color or "text",
                                    tone=f"{color}_fill" if color else "paper", padx=12, pady=9)
            widget.pack(fill="x", padx=1, pady=1)
            self.wrap(holder, widget, 35)
        if review:
            status = attempt.status(position)
            color = {"Correcta": "success", "Errónea": "issue", "Omitida": "warn"}[status]
            feedback = self.frame(page, f"{color}_fill")
            feedback.pack(fill="x", padx=8, pady=(11, 8))
            self.block_text(feedback, "Explicación", "strong", color, padx=13, pady=(9, 2))
            self.block_text(feedback, q.explanation, padx=13, pady=(0, 8))
            self.block_text(page, f"{AREAS[q.area]} · {TOPIC_NAMES[q.topic]} · {q.skill}", "small", "muted", padx=8)
            self.button(page, q.source, lambda url=q.url: webbrowser.open(url), "soft", small=True).pack(
                anchor="w", padx=8, pady=(6, 10))
        elif attempt.mode == SHORT:
            self.block_text(page, "Doble clic en una opción para comprobarla.", "small", "muted", padx=8, pady=(6, 4))

    def view_position(self):
        return self.exam_scroll.canvas.yview()[0] if self.exam_scroll else 0

    def choose(self, choice):
        if self.view == "exam" and self.active.select(choice):
            self.profile.save()
            self.update_selection()

    def update_selection(self):
        attempt = self.active
        choice = attempt.answers.get(attempt.question_id)
        for index, (outline, button, response) in enumerate(self.answer_buttons):
            selected = index == choice
            outline.configure(bg=self.colors["accent" if selected else "line"])
            button.configure(text=f"{LETTERS[index]}{'  ✓' if selected else ''}     {response}",
                             bg=self.colors["soft" if selected else "paper"])
        for button in (self.clear_button, self.check_button):
            if button is not None:
                button.configure(state="normal" if choice is not None else "disabled")
        tile = self.nav_buttons.get(attempt.position)
        if tile:
            caption, _ = self.nav_style(attempt.position)
            tile.configure(text=caption)
        first, end = attempt.current["start"], attempt.current["end"]
        answered = sum(attempt.items[i][0] in attempt.answers for i in range(first, end))
        self.progress_label.configure(text=f"{answered} de {end - first} contestadas")
        self.progress_fill.place_configure(relwidth=answered / (end - first))

    def verify_choice(self, choice):
        if self.view == "exam" and self.active.mode == SHORT and self.active.select(choice):
            self.check()
        return "break"

    def skip(self):
        if self.view == "exam" and self.active.skip():
            self.profile.save()
            self.update_selection()

    def mark(self):
        if self.view == "exam" and self.active.toggle_mark():
            offset = self.view_position()
            self.profile.save()
            self.exam(offset)

    def check(self):
        if self.view == "exam" and self.active.check():
            self.profile.save()
            self.exam(self.view_position())
            self.exam_scroll.after_idle(self.exam_scroll.canvas.yview_moveto, 1)

    def go(self, position):
        if self.view == "exam" and self.active.go(position):
            self.profile.save()
            self.exam()
            self.focus_question()

    def navigate_delta(self, delta):
        if self.active and self.view == "exam":
            self.go(self.active.position + delta)

    def focus_question(self):
        if self.view in ("exam", "review") and self.focus_target.winfo_exists():
            self.focus_target.focus_set()

    def finish_block(self, force=False):
        attempt = self.active
        if attempt is None or attempt.state != "running":
            return
        if not force:
            current = attempt.current
            unanswered = sum(attempt.items[i][0] not in attempt.answers for i in range(current["start"], current["end"]))
            prompt = f"Quedarán {unanswered} reactivos omitidos en este bloque. ¿Confirmas la entrega?" if unanswered else (
                "Ya respondiste todos los reactivos del bloque. ¿Confirmas la entrega?")
            if not messagebox.askyesno("Entregar bloque", prompt, parent=self.root):
                return
            if self.active is not attempt or attempt.state != "running":
                return
        attempt.close_block()
        self.profile.save()
        self.show_attempt()

    def on_wheel(self, event):
        widget = event.widget
        while widget is not None:
            if isinstance(widget, ttk.Treeview):
                return
            if isinstance(widget, ScrollFrame):
                if widget.scroll(-1 if event.delta > 0 else 1):
                    return "break"
            widget = getattr(widget, "master", None)

    def on_focus(self, event):
        widget = event.widget
        parent = widget
        while parent is not None:
            if isinstance(parent, ScrollFrame):
                canvas = parent.canvas
                canvas.update_idletasks()
                size = parent.content.winfo_height()
                view = canvas.winfo_height()
                if size > view:
                    top = widget.winfo_rooty() - parent.content.winfo_rooty()
                    bottom = top + widget.winfo_height()
                    visible_top = canvas.canvasy(0)
                    if top < visible_top or bottom > visible_top + view:
                        canvas.yview_moveto(max(0, (top - 7) / size))
                return
            parent = getattr(parent, "master", None)

    def settings(self):
        self.reset("settings")
        page = self.page()
        self.block_text(page, "Accesibilidad", "title", pady=(6, 10))
        form = self.card(page)
        form.pack(fill="x", pady=(0, 12))
        settings = self.profile.preferences
        timed = tk.BooleanVar(self.root, settings["timed"])
        hidden = tk.BooleanVar(self.root, settings["hide_clock"])
        theme = tk.StringVar(self.root, settings["theme"])
        size = tk.StringVar(self.root, str(settings["size"]))
        brightness = tk.IntVar(self.root, settings["brightness"])
        self.block_text(form, "Cronómetro", "section", padx=18, pady=(15, 4))
        for label, variable in (("Cronometrar los simulacros nuevos", timed), ("Ocultar el tiempo restante", hidden)):
            option = tk.Checkbutton(form, text=label, variable=variable, font=self.fonts["body"],
                                    bg=self.colors["paper"], fg=self.colors["text"], selectcolor=self.colors["paper"],
                                    activebackground=self.colors["paper"], activeforeground=self.colors["text"],
                                    highlightcolor=self.colors["accent"], anchor="w", takefocus=True)
            option.pack(anchor="w", padx=17, pady=3)
        self.block_text(form, "Apariencia", "section", padx=18, pady=(15, 4))
        options = self.frame(form, "paper")
        options.pack(fill="x", padx=18)
        for title, value, values in (("Tema", theme, tuple(THEMES)), ("Tamaño de letra (%)", size, ("90", "100", "115", "125", "140"))):
            control = self.frame(options, "paper")
            control.pack(side="left", padx=(0, 20), pady=5)
            self.label(control, title, "strong").pack(anchor="w")
            box = ttk.Combobox(control, textvariable=value, values=values, state="readonly", font=self.fonts["body"], width=15)
            box.pack(anchor="w", pady=5)
        self.label(form, "Brillo de la aplicación (%)", "strong").pack(anchor="w", padx=18, pady=(8, 0))
        slider = tk.Scale(form, orient="horizontal", from_=75, to=100, variable=brightness, length=240,
                          bg=self.colors["paper"], fg=self.colors["text"], troughcolor=self.colors["soft"],
                          highlightcolor=self.colors["accent"], font=self.fonts["small"])
        slider.pack(anchor="w", padx=18, pady=(0, 14))
        keys = ("Tab y Mayús+Tab para cambiar de control · Alt+A/B/C para responder · Alt+←/→ para navegar · "
                "Ctrl+P para pausar un intento cronometrado · F6 para enfocar el enunciado")
        self.block_text(form, "Teclado", "section", padx=18, pady=(6, 3))
        self.block_text(form, keys, "small", "muted", padx=18, pady=(0, 15))

        def save():
            self.profile.preferences.update(timed=timed.get(), hide_clock=hidden.get(), theme=theme.get(),
                                            size=int(size.get()), brightness=brightness.get())
            self.profile.save()
            self.apply_preferences()
            self.home()

        self.button(page, "Guardar preferencias", save, "primary").pack(anchor="w")

    def results(self, attempt):
        self.reset("results")
        page = self.page()
        totals, areas, topics = attempt.report(self.bank)
        total = len(attempt.items)
        right, wrong, skipped = totals["Correcta"], totals["Errónea"], totals["Omitida"]
        heading = self.frame(page, "hero")
        heading.pack(fill="x", pady=(4, 13))
        summary = self.frame(heading, "hero")
        summary.pack(side="left", fill="x", expand=True, padx=18, pady=13)
        self.label(summary, "Resultados", "title", "hero_text").pack(anchor="w")
        self.block_text(summary, f"{attempt.mode} · {percentage(right, total)} de aciertos · {self.date(attempt)}",
                        "small", "hero_muted", pady=(3, 0))
        self.button(heading, "Revisar reactivos →", lambda: self.review_list(attempt), "hero").pack(side="right", padx=17)
        metrics = self.frame(page)
        metrics.pack(fill="x", pady=(0, 14))
        kinds = (("Contestadas", right + wrong, "accent"), ("Correctas", right, "success"),
                 ("Erróneas", wrong, "issue"), ("Omitidas", skipped, "warn"))
        for col, (label, count, color) in enumerate(kinds):
            metrics.columnconfigure(col, weight=1, uniform="metrics")
            panel = self.card(metrics)
            panel.grid(row=0, column=col, sticky="nsew", padx=(0, 8))
            self.frame(panel, color, height=3).pack(fill="x")
            self.label(panel, str(count), "number", color).pack(anchor="w", padx=14, pady=(8, 0))
            self.label(panel, label, "small", "muted").pack(anchor="w", padx=14, pady=(0, 9))

        middle = self.frame(page)
        middle.pack(fill="x", pady=(0, 15))
        middle.columnconfigure(0, weight=1, uniform="report")
        middle.columnconfigure(1, weight=1, uniform="report")
        areas_card, focus_card = self.card(middle), self.card(middle)
        areas_card.grid(row=0, column=0, padx=(0, 8), sticky="nsew")
        focus_card.grid(row=0, column=1, padx=(0, 8), sticky="nsew")
        self.block_text(areas_card, "Aciertos por área", "section", padx=13, pady=(10, 4))
        for code, label in AREAS.items():
            if code in areas:
                counts = areas[code]
                amount = sum(counts.values())
                line = f"{label} · {counts['Correcta']}/{amount} ({percentage(counts['Correcta'], amount)})"
                self.block_text(areas_card, line, "small", padx=13, pady=(4, 2))
                track, fill = self.meter(areas_card, "success")
                track.pack(fill="x", padx=14, pady=(0, 4))
                fill.place_configure(relwidth=counts["Correcta"] / amount)
        if attempt.mode == FULL:
            for title, codes in (("Disciplinar", "1234"), ("Lenguaje y Comunicación", "LR")):
                counts = [areas[code] for code in codes]
                amount = sum(sum(count.values()) for count in counts)
                correct = sum(count["Correcta"] for count in counts)
                self.block_text(areas_card, f"{title} · {correct}/{amount}", "strong", padx=13, pady=5)
        self.block_text(focus_card, "Temas para reforzar", "section", padx=13, pady=(10, 4))
        pending = []
        for code, counts in topics.items():
            missed = counts["Errónea"] + counts["Omitida"]
            if missed:
                pending.append((missed / sum(counts.values()), missed, code, counts))
        pending.sort(key=lambda row: (-row[0], -row[1], row[2]))
        for _, _, code, counts in pending[:6]:
            row = self.frame(focus_card, "paper")
            row.pack(fill="x", padx=12, pady=3)
            self.button(row, "Practicar", lambda c=code: self.begin_practice(topic=c), small=True).pack(side="right", padx=(6, 0))
            self.block_text(row, f"{TOPIC_NAMES[code]} · {counts['Errónea']} err. · {counts['Omitida']} omit.", "small")
        if not pending:
            self.block_text(focus_card, "Acertaste todos los reactivos de este intento.", "small", "muted", padx=13, pady=6)
        self.block_text(page, "El porcentaje se calcula sobre este intento de práctica.", "small", "muted", pady=(0, 8))

    def date(self, attempt):
        return datetime.fromtimestamp(attempt.ended or attempt.created).strftime("%d/%m/%Y · %H:%M")

    def review_list(self, attempt, selected_filter=None):
        self.reset("review-list")
        page = self.page(fixed=True)
        bar = self.frame(page)
        bar.pack(fill="x", pady=(5, 6))
        self.label(bar, "Revisar reactivos", "title").pack(side="left")
        self.button(bar, "Volver a resultados", lambda: self.results(attempt), small=True).pack(side="right")
        buttons = self.frame(page)
        buttons.pack(fill="x", pady=(0, 10))
        for label, status in (("Todos", None), ("Erróneos", "Errónea"), ("Omitidos", "Omitida"), ("Correctos", "Correcta")):
            self.button(buttons, label, lambda s=status: self.review_list(attempt, s),
                        "primary" if selected_filter == status else "plain", small=True).pack(side="left", padx=(0, 6))
        positions = [i for i in range(len(attempt.items)) if selected_filter is None or attempt.status(i) == selected_filter]
        if not positions:
            self.block_text(page, "Este filtro no tiene reactivos.", "body", "muted")
            return
        tree = self.table(page, (("number", "Núm.", 65), ("status", "Resultado", 132),
                                 ("area", "Área", 280), ("skill", "Tema del reactivo", 365)), height=2, expand=True)
        for row, i in enumerate(positions):
            q = self.bank.questions[attempt.items[i][0]]
            tree.insert("", "end", iid=str(i), values=(i + 1, attempt.status(i), AREAS[q.area], q.skill),
                        tags=("alternate",) if row % 2 else ())

        def open_question(*_args):
            if tree.selection():
                self.review_question(attempt, positions, positions.index(int(tree.selection()[0])), selected_filter)

        tree.bind("<Double-1>", open_question)
        tree.bind("<Return>", open_question)
        tree.selection_set(str(positions[0]))
        tree.focus(str(positions[0]))
        self.button(page, "Ver respuesta y explicación", open_question, "primary").pack(anchor="w", pady=9)

    def review_question(self, attempt, positions, index, selected_filter):
        self.reset("review")
        page = self.page()
        bar = self.frame(page)
        bar.pack(fill="x", pady=(4, 12))
        self.button(bar, "← Volver a la lista", lambda: self.review_list(attempt, selected_filter), "soft", small=True).pack(side="left")
        for text, next_index in (("Siguiente", index + 1), ("Anterior", index - 1)):
            btn = self.button(bar, text, lambda i=next_index: self.review_question(attempt, positions, i, selected_filter), small=True)
            btn.pack(side="right", padx=4)
            if not 0 <= next_index < len(positions):
                btn.configure(state="disabled")
        card = self.card(page)
        card.pack(fill="x")
        self.frame(card, "accent", height=3).pack(fill="x", pady=(0, 8))
        self.question_card(card, attempt, positions[index])
        self.focus_question()

    def history(self):
        self.reset("history")
        page = self.page(fixed=True)
        self.block_text(page, "Historial", "title", pady=(5, 10))
        if not self.profile.history:
            self.block_text(page, "Los resultados aparecerán aquí al finalizar una práctica o simulacro.", "body", "muted")
            return
        tree = self.table(page, (("date", "Fecha", 170), ("mode", "Intento", 200),
                                 ("right", "Correctas", 110), ("wrong", "Erróneas", 110), ("skipped", "Omitidas", 110)),
                          height=2, expand=True)
        for index, attempt in enumerate(self.profile.history):
            total, _, _ = attempt.report(self.bank)
            tree.insert("", "end", iid=str(index), values=(self.date(attempt), attempt.mode, total["Correcta"],
                                                          total["Errónea"], total["Omitida"]))

        def open_report(*_args):
            if tree.selection():
                self.results(self.profile.history[int(tree.selection()[0])])

        tree.bind("<Double-1>", open_report)
        tree.bind("<Return>", open_report)
        tree.selection_set("0")
        tree.focus("0")
        self.button(page, "Abrir resultados", open_report, "primary").pack(anchor="w", pady=9)

    def table(self, parent, columns, height, expand=False):
        frame = self.card(parent)
        frame.pack(fill="both" if expand else "x", expand=expand)
        ids = [name for name, _, _ in columns]
        tree = ttk.Treeview(frame, columns=ids, show="headings", selectmode="browse", height=height, style="ES.Treeview")
        tree.tag_configure("alternate", background=self.colors["bg"])
        for name, label, width in columns:
            tree.heading(name, text=label)
            tree.column(name, width=width, minwidth=55, stretch=True)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview, style="ES.Vertical.TScrollbar")

        tree.configure(yscrollcommand=lambda first, last: update_scrollbar(scroll, tree, first, last))
        tree.pack(side="left", fill="both", expand=True)
        return tree

    def library(self):
        self.reset("library")
        page = self.page()
        self.block_text(page, "Biblioteca local", "title", pady=(4, 8))
        size = index_size()
        if size is None:
            self.block_text(page, "Aún no hay PDF indexados en este equipo. En el repositorio se explica cómo preparar tu biblioteca.",
                            "body", "muted", pady=(0, 8))
            self.button(page, "Abrir el repositorio", lambda: webbrowser.open("https://github.com/Valenciaadev/ESimulator"),
                        small=True).pack(anchor="w")
            return
        self.block_text(page, f"{size[0]} archivos de origen · {size[1]} folios tras deduplicar", "small", "muted", pady=(0, 7))
        command = self.frame(page)
        command.pack(fill="x", pady=(4, 10))
        entry = tk.Entry(command, font=self.fonts["body"], bg=self.colors["paper"], fg=self.colors["text"],
                         insertbackground=self.colors["text"], width=24)
        self.label(command, "Buscar texto", "small").pack(side="left", padx=(0, 5))
        entry.pack(side="left", padx=(0, 8))
        subjects = {"Todas las subáreas": None}
        subjects.update({f"{code} · {label}": code for code, label in TOPIC_NAMES.items()})
        given = tk.StringVar(self.root, "Todas las subáreas")
        combo = ttk.Combobox(command, values=tuple(subjects), textvariable=given, state="readonly",
                             width=22, font=self.fonts["small"])
        combo.pack(side="left", padx=(0, 7))
        tree = self.table(page, (("name", "Documento", 340), ("page", "Página PDF", 95),
                                 ("excerpt", "Extracto del texto", 510)), height=11)
        matches = []
        selected = self.block_text(page, "", "small", "muted", pady=(8, 7))

        def search(*_args):
            matches[:] = find_pages(entry.get(), subjects[given.get()])
            tree.delete(*tree.get_children())
            for i, (title, _, number, excerpt) in enumerate(matches):
                tree.insert("", "end", iid=str(i), values=(title, number, excerpt or "Folio gráfico"))
            suffix = " · afina la búsqueda para ver otros resultados" if len(matches) == 150 else ""
            selected.configure(text=f"{len(matches)} coincidencias{suffix}")

        def show_excerpt(*_args):
            if tree.selection():
                title, _, number, excerpt = matches[int(tree.selection()[0])]
                selected.configure(text=f"{title} · página {number}\n{excerpt or 'Esta página no tiene texto extraíble.'}")

        def open_pdf(*_args):
            if tree.selection():
                _, filename, number, _ = matches[int(tree.selection()[0])]
                pdf = Path(filename)
                if pdf.is_file():
                    webbrowser.open(f"{pdf.as_uri()}#page={number}")
                else:
                    messagebox.showinfo("Documento movido", "Vuelve a indexar la carpeta donde están los PDF.", parent=self.root)

        entry.bind("<Return>", search)
        combo.bind("<<ComboboxSelected>>", search)
        self.button(command, "Buscar", search, "primary", small=True).pack(side="left")
        tree.bind("<<TreeviewSelect>>", show_excerpt)
        tree.bind("<Double-1>", open_pdf)
        tree.bind("<Return>", open_pdf)
        self.button(page, "Abrir PDF en esta página", open_pdf, small=True).pack(anchor="w", pady=(0, 8))
        search()

    def close(self):
        if self.active and self.active.state == "running" and self.active.pausable:
            if not self.active.pause():
                self.active.close_block()
                if self.active.state == "done":
                    self.profile.finish()
        self.profile.save()
        self.root.destroy()


def run():
    if sys.platform == "win32":
        from ctypes import WinDLL, get_last_error, wintypes

        WinDLL("user32").SetProcessDPIAware()
        kernel32 = WinDLL("kernel32", use_last_error=True)
        mutex = kernel32.CreateMutexW
        mutex.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
        mutex.restype = wintypes.HANDLE
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = (wintypes.HANDLE,)
        close_handle.restype = wintypes.BOOL
        handle = mutex(None, False, "Local\\ESimulator")
        already_open = get_last_error() == 183
        if handle:
            try:
                start_window(already_open)
            finally:
                close_handle(handle)
            return
    start_window()


def start_window(already_open=False):
    root = tk.Tk()
    if already_open:
        root.withdraw()
        messagebox.showinfo("ESimulator", "La aplicación ya está abierta en esta sesión de Windows.", parent=root)
        root.destroy()
        return
    App(root)
    root.mainloop()
