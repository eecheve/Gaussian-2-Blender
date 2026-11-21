"""
A drop-in replacement for element dropdowns: a button that shows the chosen
element symbol and, when clicked, opens a small window with the elements
laid out as in the periodic table (lanthanides and actinides in two rows
underneath). Clicking an element selects it and closes the window; Escape or
clicking outside the window closes it without changing anything.

Selection is by clicking only (no typing), so only valid symbols can ever
be chosen. Elements that make no sense for the current option (e.g. elements
without ionic radii in the Ions tab) are shown greyed out and can't be
clicked - pass an `enabled` function for that.

The widget *is* a tk.Button, so it grids like any other widget and the
GUI's "disable every input while converting" logic (which sets each
widget's state) also stops the picker from opening.

Element positions come from external_data/elements.json.
"""
import tkinter as tk

from gui.CreateTooltip import CreateTooltip
from gui.DataPaths import load_external_json
from gui import Styles

ELEMENTS = load_external_json("elements.json")["elements"]
ELEMENT_SYMBOLS = [e["symbol"] for e in ELEMENTS]       # atomic-number order
ELEMENTS_BY_SYMBOL = {e["symbol"]: e for e in ELEMENTS}

ARROW = " ▾"          # small down-pointing triangle, like a dropdown
CELL_FONT = ("Helvetica", 9)
SELECTED_BG = "#9ec9ff"     # light blue: the element currently chosen
SERIES_ROW = {"lanthanide": 8, "actinide": 9}   # grid rows below the main table (row 7 is a gap)
SERIES_FIRST_COLUMN = 2     # f-block rows start under group 3


class PeriodicTablePicker(tk.Button):
    def __init__(self, parent, variable, enabled=None, placeholder="Element",
                 title="Choose an element", width=8, **button_options):
        """
        :param parent: Parent widget.
        :param variable: (tk.StringVar) Receives the chosen symbol (e.g. "Fe").
                         Anything already watching it (traces) keeps working.
        :param enabled: (callable|None) symbol -> bool. Symbols for which it
                        returns False are greyed out and can't be chosen.
                        None = every element can be chosen.
        :param placeholder: (str) Text shown while the variable holds no valid symbol.
        :param title: (str) Title of the picker window.
        :param width: (int) Button width in characters.
        """
        super().__init__(parent, width=width, anchor="w", command=self.open, **button_options)
        self.variable = variable
        self.enabled = enabled
        self.placeholder = placeholder
        self.title = title
        self.popup = None

        self._trace = self.variable.trace_add("write", lambda *_: self._refresh_text())
        self.bind("<Destroy>", self._on_destroy, add="+")
        self._refresh_text()

    # ------------------------------------------------------------------ text
    def _refresh_text(self):
        value = self.variable.get()
        shown = value if value in ELEMENTS_BY_SYMBOL else self.placeholder
        self.configure(text=f"{shown}{ARROW}")

    def _on_destroy(self, event):
        if event.widget is self:
            try:
                self.variable.trace_remove("write", self._trace)
            except tk.TclError:
                pass
            self.close()

    # ----------------------------------------------------------------- popup
    def is_enabled(self, symbol):
        return self.enabled is None or bool(self.enabled(symbol))

    def open(self):
        """Opens the periodic table window under the button (no-op while disabled)."""
        if str(self.cget("state")) == tk.DISABLED or self.popup is not None:
            return
        popup = tk.Toplevel(self)
        self.popup = popup
        popup.title(self.title)
        popup.resizable(False, False)
        popup.transient(self.winfo_toplevel())
        popup.configure(bg=Styles.PANEL_BG, padx=6, pady=6)

        current = self.variable.get()
        self.cell_buttons = {}
        for element in ELEMENTS:
            symbol = element["symbol"]
            if element["group"] is not None:
                row, column = element["period"] - 1, element["group"] - 1
            else:
                row = SERIES_ROW[element["series"]]
                column = SERIES_FIRST_COLUMN + element["series_column"]
            allowed = self.is_enabled(symbol)
            button = tk.Button(popup, text=symbol, width=3, padx=0, pady=1, font=CELL_FONT,
                               state=tk.NORMAL if allowed else tk.DISABLED,
                               command=lambda s=symbol: self.choose(s))
            if symbol == current:
                button.configure(bg=SELECTED_BG, activebackground=SELECTED_BG, relief=tk.SUNKEN)
            button.grid(row=row, column=column, padx=1, pady=1)
            tip = f"{element['name']} (Z = {element['number']})"
            CreateTooltip(button, tip if allowed else f"{tip} - not available for this option")
            self.cell_buttons[symbol] = button

        # Placeholders in group 3 of periods 6 and 7 pointing to the rows below,
        # and a small gap row between the main table and the f-block rows.
        for row, text in ((5, "57-71"), (6, "89-103")):
            tk.Label(popup, text=text, font=("Helvetica", 7), fg=Styles.MUTED_FG,
                     bg=Styles.PANEL_BG).grid(row=row, column=2)
        tk.Frame(popup, height=6, bg=Styles.PANEL_BG).grid(row=7, column=0)

        popup.bind("<Escape>", lambda e: self.close())
        popup.bind("<Button-1>", self._close_if_outside, add="+")
        popup.protocol("WM_DELETE_WINDOW", self.close)
        self._place_popup(popup)
        popup.grab_set()     # clicks elsewhere in the app come here -> closed by _close_if_outside
        popup.focus_set()

    def _place_popup(self, popup):
        """Positions the window just under the button, kept fully on screen."""
        popup.update_idletasks()
        width, height = popup.winfo_reqwidth(), popup.winfo_reqheight()
        x = self.winfo_rootx()
        y = self.winfo_rooty() + self.winfo_height()
        screen_w, screen_h = popup.winfo_screenwidth(), popup.winfo_screenheight()
        if x + width > screen_w:
            x = max(0, screen_w - width)
        if y + height > screen_h:            # no room below: open above the button
            y = max(0, self.winfo_rooty() - height)
        popup.geometry(f"+{x}+{y}")

    def _close_if_outside(self, event):
        popup = self.popup
        if popup is None:
            return
        inside = (popup.winfo_rootx() <= event.x_root < popup.winfo_rootx() + popup.winfo_width() and
                  popup.winfo_rooty() <= event.y_root < popup.winfo_rooty() + popup.winfo_height())
        if not inside:
            self.close()

    def choose(self, symbol):
        """Selects `symbol` (if allowed) and closes the window."""
        if self.is_enabled(symbol):
            self.variable.set(symbol)
        self.close()

    def close(self):
        """Closes the picker window, if open."""
        popup, self.popup = self.popup, None
        if popup is not None:
            try:
                popup.grab_release()
                popup.destroy()
            except tk.TclError:
                pass
