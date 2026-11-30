"""
Error window for a failed symmetry-support installation, with the
developer's contact so the problem can be reported.

Two kinds:
  checksum - a downloaded file didn't match its known checksum (possibly a
             corrupted or tampered download); nothing was installed
  failed   - anything else (no internet, no package for this computer, ...)
The text is selectable so the address and log path can be copied.
"""

import tkinter as tk
import webbrowser

from gui import Styles
from gui.SymmetryConsentDialog import center_over

DEVELOPER_EMAIL = "emmanuel.echeverri@upr.edu"

MESSAGES = {
    "checksum": ("Installation stopped: checksum mismatch",
                 "A downloaded file did not match its known checksum, so it was rejected and "
                 "nothing was installed. This can mean a corrupted download or a file that was "
                 "changed on its way to your computer.\n\n"
                 "Please report this bug to the developer, attaching the console log:"),
    "failed": ("Symmetry support could not be installed",
               "The installation did not finish, and nothing was installed. Common causes: no "
               "internet connection, a firewall, or no package available for this computer.\n\n"
               "If the problem persists, please report it to the developer, attaching the console log:"),
}


def show_install_error(parent, kind, log_path):
    """
    :param kind: "checksum" or "failed".
    :param log_path: output.log, mentioned so it can be attached to the report.
    """
    title, message = MESSAGES.get(kind, MESSAGES["failed"])
    window = tk.Toplevel(parent)
    window.title(title)
    window.configure(bg=Styles.PANEL_BG, padx=16, pady=12)
    window.transient(parent.winfo_toplevel())
    window.resizable(False, False)

    tk.Label(window, text=title, bg=Styles.PANEL_BG, fg=Styles.STDERR_FG,
             font=("Helvetica", 10, "bold")).pack(anchor="w")
    tk.Label(window, text=message, bg=Styles.PANEL_BG, fg=Styles.TEXT_FG, justify="left",
             wraplength=480).pack(anchor="w", pady=(6, 6))

    # Read-only Text so the address and the log path can be selected and copied.
    details = tk.Text(window, height=3, width=64, bg=Styles.PANEL_BG, relief="flat",
                      font=("Helvetica", 9))
    details.insert("1.0", f"Developer: {DEVELOPER_EMAIL}\nLog file: {log_path}")
    details.configure(state="disabled")
    details.pack(anchor="w")

    subject = "TheorChem2Blender: symmetry support installation " + kind
    buttons = tk.Frame(window, bg=Styles.PANEL_BG)
    tk.Button(buttons, text="Write e-mail",
              command=lambda: webbrowser.open(f"mailto:{DEVELOPER_EMAIL}?subject={subject.replace(' ', '%20')}")
              ).pack(side="left", padx=(0, 8))
    close_button = tk.Button(buttons, text="Close", width=10, command=window.destroy)
    close_button.pack(side="left")
    buttons.pack(anchor="e", pady=(10, 0))

    window.bind("<Escape>", lambda event: window.destroy())
    center_over(window, parent)
    close_button.focus_set()
    window.grab_set()
    parent.wait_window(window)
