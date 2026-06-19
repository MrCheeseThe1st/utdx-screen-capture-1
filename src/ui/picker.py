import threading
import tkinter as tk
from tkinter import ttk
from typing import Callable
from PIL import ImageTk

from core.window import WindowInfo, get_visible_windows, capture_window_thumbnail


class WindowPicker:
    def __init__(self, on_select: Callable[[WindowInfo], None]):
        self._on_select = on_select

    def show(self):
        root = tk.Tk()
        root.title("Pick a Window")
        root.geometry("520x420")
        root.resizable(False, False)
        root.attributes('-topmost', True)

        tk.Label(root, text="Click a window to track:", font=('Segoe UI', 10, 'bold')).pack(
            anchor='w', padx=12, pady=(10, 4)
        )

        container = tk.Frame(root)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        canvas = tk.Canvas(container, highlightthickness=0)
        scrollbar = ttk.Scrollbar(container, orient=tk.VERTICAL, command=canvas.yview)
        inner = tk.Frame(canvas)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        windows = get_visible_windows()
        _refs: list = []  # prevent GC of ImageTk objects

        for win in windows:
            row = tk.Frame(inner, cursor="hand2", relief=tk.FLAT, bd=1,
                           highlightbackground="#d1d5db", highlightthickness=1)
            row.pack(fill=tk.X, padx=4, pady=3)

            thumb = capture_window_thumbnail(win.handle, (120, 90))
            if thumb:
                tk_img = ImageTk.PhotoImage(thumb)
                _refs.append(tk_img)
                tk.Label(row, image=tk_img, bg='white').pack(side=tk.LEFT, padx=6, pady=6)

            tk.Label(
                row, text=win.title, anchor=tk.W,
                wraplength=340, font=('Segoe UI', 9)
            ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)

            def _bind_row(w: WindowInfo, r: tk.Frame):
                def select(event=None):
                    self._on_select(w)
                    root.destroy()
                for widget in [r] + r.winfo_children():
                    widget.bind("<Button-1>", select)
                    widget.bind("<Enter>", lambda e, fr=r: fr.configure(bg='#f0f9ff'))
                    widget.bind("<Leave>", lambda e, fr=r: fr.configure(bg='SystemButtonFace'))

            _bind_row(win, row)

        root.mainloop()

    @classmethod
    def open_in_thread(cls, on_select: Callable[[WindowInfo], None]):
        threading.Thread(target=cls(on_select).show, daemon=True).start()
