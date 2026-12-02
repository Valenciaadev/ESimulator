"""Dibujos nativos de la interfaz y visualización del formato ISOFT."""

import tkinter as tk


def area_icon(parent, code, colors, size=38):
    canvas = tk.Canvas(parent, width=size, height=size, bg=colors["soft"], highlightthickness=0)
    ink = colors["accent"]
    s = size / 38

    def line(*points):
        canvas.create_line(*(point * s for point in points), fill=ink, width=max(1, round(2 * s)),
                           capstyle="round", joinstyle="round")

    def rect(x1, y1, x2, y2):
        canvas.create_rectangle(x1 * s, y1 * s, x2 * s, y2 * s, outline=ink, width=max(1, round(s)))

    if code == "1":
        rect(11, 9, 27, 29)
        line(15, 15, 23, 15)
        line(15, 20, 23, 20)
        line(15, 24, 20, 24)
    elif code == "2":
        rect(15, 9, 23, 15)
        rect(8, 23, 16, 29)
        rect(22, 23, 30, 29)
        line(19, 15, 19, 19, 12, 19, 12, 23)
        line(19, 19, 26, 19, 26, 23)
    elif code == "3":
        line(14, 13, 8, 19, 14, 25)
        line(24, 13, 30, 19, 24, 25)
        line(21, 11, 17, 27)
    elif code == "4":
        line(9, 29, 29, 29)
        line(13, 25, 13, 19)
        line(19, 25, 19, 14)
        line(25, 25, 25, 9)
    elif code == "L":
        line(19, 12, 14, 9, 8, 10, 8, 26, 14, 25, 19, 28, 24, 25, 30, 26, 30, 10, 24, 9, 19, 12, 19, 28)
    else:
        line(10, 28, 12, 21, 24, 9, 29, 14, 17, 26, 10, 28)
        line(21, 12, 26, 17)
    return canvas


def exam_figure(parent, colors, fonts):
    canvas = tk.Canvas(parent, width=370, height=214, bg=colors["hero"], highlightthickness=0)

    def paint(event):
        canvas.delete("all")
        width, height = event.width, event.height
        if min(width, height) < 40:
            return
        grid = colors["hero_line"]
        for x in range(2, width, 24):
            canvas.create_line(x, 1, x, height, fill=grid)
        for y in range(2, height, 24):
            canvas.create_line(1, y, width, y, fill=grid)
        cx, cy = width * .28, height / 2
        radius = min(height * .36, width * .19)
        ring = (cx - radius, cy - radius, cx + radius, cy + radius)
        canvas.create_oval(*ring, outline=colors["hero_text"], width=9)
        canvas.create_arc(*ring, start=90, extent=-360 * 143 / 203, style="arc", width=9,
                          outline=colors["hero_highlight"])
        canvas.create_text(cx, cy - 12, text="203", font=fonts["figure"], fill=colors["hero_text"])
        canvas.create_text(cx, cy + 25, text="reactivos", font=fonts["tiny"], fill=colors["hero_muted"])
        for y, color, title, detail in (
            (cy - 34, colors["hero_highlight"], "143 disciplinares", "Ingeniería de Software"),
            (cy + 34, colors["hero_text"], "60 transversales", "Lenguaje y Comunicación"),
        ):
            x = width * .53
            canvas.create_oval(x - 5, y - 5, x + 5, y + 5, fill=color, outline="")
            canvas.create_text(x + 15, y - 6, anchor="w", text=title, font=fonts["strong"], fill=colors["hero_text"])
            canvas.create_text(x + 15, y + 15, anchor="w", text=detail, font=fonts["tiny"], fill=colors["hero_muted"])

    canvas.bind("<Configure>", paint)
    return canvas
