import tkinter as tk

from gui.CreateTooltip import CreateTooltip
from gui.Ionic import IonData
from gui.PeriodicTablePicker import PeriodicTablePicker

ELEMENT_PLACEHOLDER = "Element"
NO_IONIC_DATA = "no ionic radii available"


class SelectedIon(object):
    """
    Ion data widget that contains the information for one ion.
    The user picks an element, then one of that element's
    (charge, coordination) pairs from external_data/ionic_radii.json.
    The chosen pair is stored as numbers (see get_selection) - the
    "(2,VI)" text in the dropdown is only a display label.
    """
    def __init__(self, parent, row_number, column_number):
        """
        Initialize the ion selection widget.

        :param parent: The parent tkinter widget where this widget will be placed.
        :param row_number: The row position in the parent layout.
        :param column_number: The column position in the parent layout.
        """
        self.var_chargeCoord = tk.StringVar()
        # display label "(2,VI)" -> (charge, coordination) for the current element
        self._pairs_by_label = {}

        self.frm_ion = tk.Frame(master=parent)
        self.frm_ion.grid(row=row_number, column=column_number, columnspan=4)

        self.lbl_element = tk.Label(master=self.frm_ion, text="Element")

        self.var_element = tk.StringVar(master=self.frm_ion)
        self.var_element.set(ELEMENT_PLACEHOLDER)
        # Periodic table picker; elements without ionic radii are greyed out.
        self.opt_element = PeriodicTablePicker(self.frm_ion, self.var_element,
                                               enabled=lambda symbol: bool(IonData.IonicRadii.get(symbol)),
                                               placeholder=ELEMENT_PLACEHOLDER, title="Ion element", width=8)
        self.ttp_element = CreateTooltip(self.opt_element,
                                         "Select the element to specify charge and coordination")

        self.lbl_coordination = tk.Label(master=self.frm_ion, text="(charge, coordination)")
        self.ttm_coordination = CreateTooltip(self.lbl_coordination,
                                              "value couple: ion charge and its coordination")

        self.opt_charge = tk.OptionMenu(self.frm_ion, self.var_chargeCoord, [])
        self.ttp_charge = CreateTooltip(self.opt_charge,
                                        "Ionic charge and coordination for the selected element")

        self.var_element.trace_add("write", self.change_charge)

        self.lbl_element.grid(column=0, row=0)
        self.opt_element.grid(column=1, row=0)
        self.lbl_coordination.grid(column=2, row=0)
        self.opt_charge.grid(column=3, row=0)

    def change_charge(self, *args):
        """
        Refills the (charge, coordination) dropdown with the selected
        element's entries. Elements without ionic data show a single
        disabled "no ionic radii available" entry.
        """
        self.var_chargeCoord.set("")
        self._pairs_by_label = {}
        menu = self.opt_charge['menu']
        menu.delete(0, 'end')

        entries = IonData.IonicRadii.get(self.var_element.get(), [])
        if not entries:
            menu.add_command(label=NO_IONIC_DATA, state="disabled")
            self.var_chargeCoord.set(NO_IONIC_DATA)
            return
        for ion in entries:
            label = f"({ion.charge},{ion.coordination})"
            self._pairs_by_label[label] = (ion.charge, ion.coordination)
            menu.add_command(label=label, command=tk._setit(self.var_chargeCoord, label))

    def get_selection(self):
        """
        :return: (tuple|None) (element, charge, coordination), e.g. ("Ca", 2, "VI"),
                 or None if the row is incomplete (no element, no pair chosen, or
                 an element without ionic data).
        """
        element = self.var_element.get()
        pair = self._pairs_by_label.get(self.var_chargeCoord.get())
        if element == ELEMENT_PLACEHOLDER or pair is None:
            return None
        charge, coordination = pair
        return element, charge, coordination

    def delete(self):
        """
        Remove this ion selection widget from the UI.
        """
        self.frm_ion.destroy()
