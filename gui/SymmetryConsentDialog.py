"""
"Install symmetry support?" - the consent window shown before anything is
downloaded (from the install button, or when "show symmetry operations" is
checked without symmetry support).

It says what will be installed, from where, into which folder, how big it
is and how to undo it, with links to the library's own site. Cancel is the
default: it has the keyboard focus, and Escape or closing the window
cancels. Only the Install button returns True.
"""

import os
import tkinter as tk
import webbrowser
from pathlib import Path

from gui import Styles

PYMATGEN_WEBSITE = "https://pymatgen.org"
PYMATGEN_REPOSITORY = "https://github.com/materialsproject/pymatgen"
LICENCES_FILE = "THIRD_PARTY_LICENSES.md"
WRAP_LENGTH = 520
LINK_FG = "#0645ad"


def center_over(window, parent):
    """Places a dialog in the middle of the main window."""
    window.update_idletasks()
    main_window = parent.winfo_toplevel()
    x = main_window.winfo_rootx() + (main_window.winfo_width() - window.winfo_reqwidth()) // 2
    y = main_window.winfo_rooty() + (main_window.winfo_height() - window.winfo_reqheight()) // 3
    window.geometry(f"+{max(x, 0)}+{max(y, 0)}")


def add_link(parent, text, target):
    """A clickable, underlined label that opens ``target`` in the browser."""
    link = tk.Label(parent, text=text, fg=LINK_FG, bg=Styles.PANEL_BG, cursor="hand2",
                    font=("Helvetica", 9, "underline"))
    link.bind("<Button-1>", lambda event: webbrowser.open(target))
    return link


def ask_install_consent(parent, target_folder, packages, size_text, t2b_folder):
    """
    Shows the consent window and waits for an answer.

    :param target_folder: where the packages will go.
    :param packages: ["pymatgen-core==2026.10.31", ...] shown under "show details".
    :param size_text: e.g. "about 50 MB to download, about 200 MB on disk".
    :return: True only if the user clicked Install.
    """
    window = tk.Toplevel(parent)
    window.title("Install symmetry support?")
    window.configure(bg=Styles.PANEL_BG, padx=16, pady=12)
    window.transient(parent.winfo_toplevel())
    window.resizable(False, False)
    answer = {"install": False}

    def label(text, row, bold=False, column=0, columnspan=1, fg=Styles.TEXT_FG):
        font = ("Helvetica", 9, "bold") if bold else None
        widget = tk.Label(window, text=text, bg=Styles.PANEL_BG, fg=fg, justify="left",
                          wraplength=WRAP_LENGTH, font=font)
        widget.grid(row=row, column=column, columnspan=columnspan, sticky="nw", pady=1)
        return widget

    label("Install symmetry support?", 0, bold=True, columnspan=2)
    label("The Symmetry tab needs pymatgen, a free, open-source library (MIT licence) "
          "that detects the point group of molecules. It is installed only if you click Install.",
          1, columnspan=2)

    label("What:", 2, bold=True)
    label(f"{packages[0]} and {len(packages) - 1} packages it needs", 2, column=1)
    details_frame = tk.Frame(window, bg=Styles.PANEL_BG)
    details_text = tk.Label(details_frame, text="\n".join(packages), bg=Styles.PANEL_BG,
                            fg=Styles.MUTED_FG, justify="left")
    details_button = tk.Button(window, text="show details ▾")

    def toggle_details():
        if details_frame.winfo_ismapped():
            details_frame.grid_remove()
            details_button.configure(text="show details ▾")
        else:
            details_frame.grid()
            details_button.configure(text="hide details ▴")

    details_button.configure(command=toggle_details)
    details_button.grid(row=3, column=1, sticky="w")
    details_text.pack(anchor="w")
    details_frame.grid(row=4, column=1, sticky="w")
    details_frame.grid_remove()

    label("From:", 5, bold=True)
    label("the Python Package Index (pypi.org), over HTTPS. Every file is checked against "
          "its known checksum; a file that doesn't match is rejected.", 5, column=1)
    label("Where:", 6, bold=True)
    label(f"{target_folder}\nNothing else on your computer or in Blender is changed.", 6, column=1)
    label("Size:", 7, bold=True)
    label(size_text, 7, column=1)
    label("Undo:", 8, bold=True)
    label("'remove symmetry support' in the Symmetry tab deletes that folder.", 8, column=1)

    label("More information:", 9, bold=True)
    links = tk.Frame(window, bg=Styles.PANEL_BG)
    add_link(links, "pymatgen website", PYMATGEN_WEBSITE).pack(side="left")
    tk.Label(links, text="  ·  ", bg=Styles.PANEL_BG).pack(side="left")
    add_link(links, "source code (GitHub)", PYMATGEN_REPOSITORY).pack(side="left")
    licences_path = os.path.join(t2b_folder, LICENCES_FILE)
    if os.path.isfile(licences_path):
        tk.Label(links, text="  ·  ", bg=Styles.PANEL_BG).pack(side="left")
        add_link(links, "licences", Path(licences_path).as_uri()).pack(side="left")
    links.grid(row=9, column=1, sticky="w")

    def choose(install):
        answer["install"] = install
        window.grab_release()
        window.destroy()

    buttons = tk.Frame(window, bg=Styles.PANEL_BG)
    cancel_button = tk.Button(buttons, text="Cancel", width=10, command=lambda: choose(False))
    install_button = tk.Button(buttons, text="Install", width=10, command=lambda: choose(True))
    cancel_button.pack(side="left", padx=(0, 8))
    install_button.pack(side="left")
    buttons.grid(row=10, column=0, columnspan=2, sticky="e", pady=(12, 0))

    def press_focused_button(event):
        focused = window.focus_get()
        if isinstance(focused, tk.Button):
            focused.invoke()

    # Cancel is the default: focused, and Return presses whichever button has focus.
    window.bind("<Escape>", lambda event: choose(False))
    window.bind("<Return>", press_focused_button)
    window.protocol("WM_DELETE_WINDOW", lambda: choose(False))
    center_over(window, parent)
    window.grab_set()
    cancel_button.focus_set()
    parent.wait_window(window)
    return answer["install"]
