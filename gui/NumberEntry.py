"""
A text box that only accepts numbers.

Checking happens in two layers:
1. While typing: keystrokes that could never be part of a number are
   rejected (Tk "key" validation, see _is_allowed_text).
2. When the box loses focus or Enter is pressed: the text is tidied into a
   clean number ("2." -> "2.0", "" or "-" or "." -> the fallback value), so
   nothing half-typed can reach the conversion.
"""

import re
import tkinter as tk


class NumberEntry(tk.Entry):
    """tk.Entry restricted to decimal (or whole) numbers."""

    def __init__(self, parent, initial_value=0.0, allow_negative=True, allow_decimal=True,
                 fallback_value=0.0, width=6, **entry_options):
        """
        :param parent: parent widget.
        :param initial_value: number shown at start.
        :param allow_negative: accept a leading "-".
        :param allow_decimal: accept one "." (otherwise whole numbers only).
        :param fallback_value: value used when the box is left empty or unusable.
        :param width: width in characters.
        :param entry_options: any other tk.Entry option (bg, fg, ...).
        """
        super().__init__(parent, width=width, justify="right", **entry_options)
        self.allow_decimal = allow_decimal
        self.fallback_value = fallback_value
        self.allowed_pattern = self._build_pattern(allow_negative, allow_decimal)

        # register() turns the Python method into a Tcl command; "%P" passes
        # the text the box WOULD contain if the keystroke were accepted.
        validate_command = self.register(self._is_allowed_text)
        self.configure(validate="key", validatecommand=(validate_command, "%P"))

        self.set_value(initial_value)
        self.bind("<FocusOut>", self._tidy_text)
        self.bind("<Return>", self._tidy_text)

    @staticmethod
    def _build_pattern(allow_negative, allow_decimal):
        """
        Regular expression for text that is a number, or a number still being
        typed. With both options on it is  -?\\d*\\.?\\d*  : an optional minus,
        digits, an optional single dot, more digits. Empty text also matches,
        so the box can be cleared before typing a new value.
        """
        pattern = ""
        if allow_negative:
            pattern += "-?"
        pattern += r"\d*"
        if allow_decimal:
            pattern += r"\.?\d*"
        return pattern

    def _is_allowed_text(self, proposed_text):
        """Tk asks this before every edit; returning False rejects the keystroke."""
        return re.fullmatch(self.allowed_pattern, proposed_text) is not None

    def _tidy_text(self, event=None):
        self.set_value(self.get_value())

    def get_value(self):
        """
        :return: the number in the box (float, or int for whole-number boxes);
                 the fallback value if the box holds no usable number.
        """
        text = self.get()
        try:
            value = float(text)
        except ValueError:
            value = self.fallback_value
        if self.allow_decimal:
            return float(value)
        return int(value)

    def format_number(self, value):
        """
        Writes a number the way the box accepts it: no exponent ("1e-05"
        would be rejected by the typing check), at most 4 decimals, and
        trailing zeros removed except one ("2.5000" -> "2.5", "2" -> "2.0").
        """
        if not self.allow_decimal:
            return str(int(value))
        text = f"{float(value):.4f}".rstrip("0")
        if text.endswith("."):
            text += "0"
        if text == "-0.0":
            text = "0.0"
        return text

    def set_value(self, value):
        """Replaces the text with the given number, written cleanly."""
        text = self.format_number(value)
        # Disabled boxes ignore edits, so enable briefly and restore the state.
        previous_state = self.cget("state")
        self.configure(state=tk.NORMAL)
        self.delete(0, tk.END)
        self.insert(0, text)
        self.configure(state=previous_state)
