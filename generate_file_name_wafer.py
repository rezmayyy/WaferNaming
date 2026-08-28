import tkinter as tk
from tkinter import messagebox, ttk

from save_generated_name import create_run_folder

SCAN_TYPES = ["Wide", "Narrow Ap", "Narrow Left Ap", "OD Scan"]
SCAN_ABBREVS = {
    "w": "Wide",
    "wide": "Wide",
    "na": "Narrow Ap",
    "nla": "Narrow Left Ap",
    "od": "OD Scan",
}


class FlowFrame(tk.Frame):
    def __init__(self, master, padx=8, pady=8, **kwargs):
        super().__init__(master, **kwargs)
        self._padx = padx
        self._pady = pady
        self._items = []
        self._last_size = (0, 0)
        self.pack_propagate(False)
        self.bind("<Configure>", self._reflow)

    def add(self, widget):
        self._items.append(widget)

    def _reflow(self, event):
        if event.widget is not self:
            return

        width = event.width
        x = 0
        y = 0
        row_h = 0
        for widget in self._items:
            widget.update_idletasks()
            w = widget.winfo_reqwidth()
            h = widget.winfo_reqheight()
            if x > 0 and x + w > width:
                x = 0
                y += row_h + self._pady
                row_h = 0
            widget.place(x=x, y=y)
            x += w + self._padx
            row_h = max(row_h, h)

        new_height = y + row_h if self._items else 1
        if (width, new_height) == self._last_size:
            return
        self._last_size = (width, new_height)
        if self.winfo_height() != new_height:
            self.configure(height=new_height)


def chamber_code():
    number = chamber_var.get().strip()
    if number[:1].upper() == "C":
        number = number[1:]
    return f"C{number}"


def bake_time_unit(value):
    try:
        return "hrs" if float(value) > 1 else "hr"
    except ValueError:
        return "hr"


def machine_prefix(number):
    if number in {"225", "211", "180"}:
        return "MY"
    if number in {"1", "2"}:
        return "Ag"
    return "M"


def machine_code():
    number = machine_var.get().strip()
    if not number:
        return ""
    return f"{machine_prefix(number)}{number}"


def match_scan_type(typed):
    typed = "".join(typed.lower().split())
    if not typed:
        return "Wide"
    if typed in SCAN_ABBREVS:
        return SCAN_ABBREVS[typed]

    abbrev_matches = [
        name for key, name in SCAN_ABBREVS.items() if key.startswith(typed)
    ]
    unique_abbrevs = list(dict.fromkeys(abbrev_matches))
    if len(unique_abbrevs) == 1:
        return unique_abbrevs[0]

    starts_with = [name for name in SCAN_TYPES if name.lower().startswith(typed)]
    if starts_with:
        return starts_with[0]
    contains = [name for name in SCAN_TYPES if typed in name.lower().replace(" ", "")]
    return contains[0] if contains else None


scan_typed_buffer = ""


def reset_scan_typed(event=None):
    global scan_typed_buffer
    scan_typed_buffer = ""


def autocomplete_scan(event):
    global scan_typed_buffer
    if event.keysym in {
        "Tab", "Return", "KP_Enter", "Escape", "Up", "Down",
        "Left", "Right", "Home", "End", "Shift_L", "Shift_R",
        "Control_L", "Control_R", "Alt_L", "Alt_R",
    }:
        return

    if event.keysym == "BackSpace":
        scan_typed_buffer = scan_typed_buffer[:-1]
        scan_type_var.set(match_scan_type(scan_typed_buffer) if scan_typed_buffer else "Wide")
        return "break"

    if event.char and event.char.isprintable():
        scan_typed_buffer += event.char.lower()
        match = match_scan_type(scan_typed_buffer)
        if match:
            scan_type_var.set(match)
        return "break"


def snap_scan_type(event=None):
    match = match_scan_type(scan_typed_buffer or scan_type_var.get())
    scan_type_var.set(match if match else "Wide")
    reset_scan_typed()


def open_scan_dropdown(event=None):
    scan_type_dropdown.focus_set()
    scan_type_dropdown.event_generate("<Down>")
    return "break"


def toggle_rescan(event=None):
    rescan_var.set(0 if rescan_var.get() else 1)
    return "break"


def reset_create_folder_button():
    create_folder_button.config(text="Create Folder")
    create_folder_button._reset_id = None


def show_created_feedback():
    create_folder_button.config(text="Created!")
    pending = getattr(create_folder_button, "_reset_id", None)
    if pending is not None:
        window.after_cancel(pending)
    create_folder_button._reset_id = window.after(1200, reset_create_folder_button)


def show_exists_feedback():
    create_folder_button.config(text="Already exists")
    pending = getattr(create_folder_button, "_reset_id", None)
    if pending is not None:
        window.after_cancel(pending)
    create_folder_button._reset_id = window.after(1600, reset_create_folder_button)


def create_folder(event=None):
    displayed = result_entry.get()
    try:
        dest_dir, created = create_run_folder(
            chamber_var.get(),
            run_var.get(),
            spec_var.get(),
            cwl_var.get(),
            customer_var.get(),
            displayed,
        )
    except ValueError:
        messagebox.showwarning("Missing chamber", "Enter a chamber number before creating a folder.")
        return
    except OSError as error:
        messagebox.showerror("Create folder failed", str(error))
        return

    if created:
        show_created_feedback()
    else:
        show_exists_feedback()
        messagebox.showinfo("Folder exists", f"This folder already exists:\n{dest_dir}")


def update_filename(*args):
    if "result_entry" in globals() and window.focus_get() is result_entry:
        return

    run = run_var.get().strip()
    spec = spec_var.get().strip()
    cwl = cwl_var.get().strip()
    customer = customer_var.get().strip()
    scan_type = scan_type_var.get().strip()
    bake_temp = bake_temp_var.get().strip()
    bake_time = bake_time_var.get().strip()
    unit = bake_time_unit(bake_time)

    filename = f"{chamber_code()}-{run}_{spec}"
    if cwl:
        filename += f"_{cwl}"
    if customer:
        filename += f" {customer}"

    extra_parts = []
    if scan_type and scan_type != "Wide":
        extra_parts.append(scan_type)
    temp_part = f"Bake{bake_temp}" if bake_temp else ""
    time_part = f"{bake_time}{unit}" if bake_time else ""
    bake_part = "_".join(part for part in (temp_part, time_part) if part)
    if bake_part:
        extra_parts.append(bake_part)
    if rescan_var.get():
        extra_parts.append("Rescan")
    machine = machine_code()
    if machine:
        extra_parts.append(machine)

    if extra_parts:
        filename += " - " + " - ".join(extra_parts)

    result_var.set(filename)


def reset_copy_button():
    copy_button.config(text="Copy")
    copy_button._reset_id = None


def show_copied_feedback():
    copy_button.config(text="Copied!")
    pending = getattr(copy_button, "_reset_id", None)
    if pending is not None:
        window.after_cancel(pending)
    copy_button._reset_id = window.after(1200, reset_copy_button)


def copy_filename(event=None):
    try:
        text = result_entry.selection_get()
    except tk.TclError:
        text = result_var.get()

    if not text:
        return

    window.clipboard_clear()
    window.clipboard_append(text)
    window.update()
    show_copied_feedback()


def show_copy_menu(event):
    try:
        copy_menu.tk_popup(event.x_root, event.y_root)
    finally:
        copy_menu.grab_release()


def clear_inputs(event=None):
    bake_time_entry.config(state="disabled")
    window.focus_set()
    window.update_idletasks()

    chamber_var.set("")
    run_var.set("")
    spec_var.set("")
    cwl_var.set("")
    customer_var.set("")
    scan_type_var.set("Wide")
    bake_temp_var.set("")
    bake_time_var.set("")
    rescan_var.set(0)
    machine_var.set("")

    for entry in (
        chamber_entry,
        run_entry,
        spec_entry,
        cwl_entry,
        customer_entry,
        bake_temp_entry,
        machine_entry,
    ):
        entry.delete(0, tk.END)

    bake_time_entry.config(state="normal")
    bake_time_entry.delete(0, tk.END)
    bake_time_var.set("")
    reset_copy_button()
    reset_create_folder_button()
    update_filename()
    chamber_entry.focus_set()


# Create the main window
window = tk.Tk()
window.title("Wafer File Name Generator")
window.geometry("820x300")
window.minsize(420, 240)


fields = FlowFrame(window)
fields.pack(fill=tk.X, pady=(16, 4), padx=12)


# Chamber number
chamber_col = tk.Frame(fields)
fields.add(chamber_col)

tk.Label(chamber_col, text="Chamber Number:").pack()

chamber_input = tk.Frame(chamber_col)
chamber_input.pack()

tk.Label(chamber_input, text="C").pack(side=tk.LEFT)

chamber_var = tk.StringVar()
chamber_entry = tk.Entry(chamber_input, textvariable=chamber_var, width=10)
chamber_entry.pack(side=tk.LEFT)


# Run number
run_col = tk.Frame(fields)
fields.add(run_col)

tk.Label(run_col, text="Run Number:").pack()

run_var = tk.StringVar()
run_entry = tk.Entry(run_col, textvariable=run_var, width=12)
run_entry.pack()


# Spec number
spec_col = tk.Frame(fields)
fields.add(spec_col)

tk.Label(spec_col, text="Spec Number:").pack()

spec_var = tk.StringVar()
spec_entry = tk.Entry(spec_col, textvariable=spec_var, width=12)
spec_entry.pack()


# CWL
cwl_col = tk.Frame(fields)
fields.add(cwl_col)

tk.Label(cwl_col, text="CWL:").pack()

cwl_var = tk.StringVar()
cwl_entry = tk.Entry(cwl_col, textvariable=cwl_var, width=12)
cwl_entry.pack()


# Customer
customer_col = tk.Frame(fields)
fields.add(customer_col)

tk.Label(customer_col, text="Customer:").pack()

customer_var = tk.StringVar()
customer_entry = tk.Entry(customer_col, textvariable=customer_var, width=12)
customer_entry.pack()


# Scan type
scan_type_col = tk.Frame(fields)
fields.add(scan_type_col)

tk.Label(scan_type_col, text="Scan Type:").pack()

scan_type_var = tk.StringVar(value="Wide")
scan_type_dropdown = ttk.Combobox(
    scan_type_col,
    textvariable=scan_type_var,
    values=SCAN_TYPES,
    width=14
)
scan_type_dropdown.pack()
scan_type_dropdown.bind("<KeyPress>", autocomplete_scan)
scan_type_dropdown.bind("<Return>", open_scan_dropdown)
scan_type_dropdown.bind("<KP_Enter>", open_scan_dropdown)
scan_type_dropdown.bind("<FocusIn>", reset_scan_typed)
scan_type_dropdown.bind("<FocusOut>", snap_scan_type)
scan_type_dropdown.bind("<<ComboboxSelected>>", reset_scan_typed)


# Bake temp
bake_temp_col = tk.Frame(fields)
fields.add(bake_temp_col)

tk.Label(bake_temp_col, text="Bake Temp:").pack()

bake_temp_var = tk.StringVar()
bake_temp_entry = tk.Entry(bake_temp_col, textvariable=bake_temp_var, width=12)
bake_temp_entry.pack()


# Bake time
bake_time_col = tk.Frame(fields)
fields.add(bake_time_col)

tk.Label(bake_time_col, text="Bake Time:").pack()

bake_time_var = tk.StringVar()
bake_time_entry = tk.Entry(bake_time_col, textvariable=bake_time_var, width=12)
bake_time_entry.pack()


# Machine
machine_col = tk.Frame(fields)
fields.add(machine_col)

tk.Label(machine_col, text="Machine:").pack()

machine_var = tk.StringVar()
machine_entry = tk.Entry(machine_col, textvariable=machine_var, width=12)
machine_entry.pack()


# Rescan
rescan_col = tk.Frame(fields)
fields.add(rescan_col)

tk.Label(rescan_col, text="Rescan:").pack()

rescan_var = tk.IntVar(value=0)
rescan_check = tk.Checkbutton(rescan_col, variable=rescan_var)
rescan_check.pack()
rescan_check.bind("<Return>", toggle_rescan)
rescan_check.bind("<KP_Enter>", toggle_rescan)


# Display result
result_row = tk.Frame(window)
result_row.pack(fill=tk.X, padx=16, pady=12)

tk.Label(result_row, text="Filename:", font=("Arial", 12)).pack(side=tk.LEFT, padx=(0, 8))

create_folder_button = tk.Button(result_row, text="Create Folder", command=create_folder)
create_folder_button.pack(side=tk.RIGHT)
create_folder_button.bind("<Return>", create_folder)
create_folder_button.bind("<KP_Enter>", create_folder)

copy_button = tk.Button(result_row, text="Copy", command=copy_filename)
copy_button.pack(side=tk.RIGHT, padx=(8, 8))
copy_button.bind("<Return>", copy_filename)
copy_button.bind("<KP_Enter>", copy_filename)

result_var = tk.StringVar()
result_entry = tk.Entry(
    result_row,
    textvariable=result_var,
    font=("Arial", 12),
    justify="left"
)
result_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

clear_button = tk.Button(window, text="Clear", command=clear_inputs)
clear_button.pack(pady=(0, 16))
clear_button.bind("<Return>", clear_inputs)
clear_button.bind("<KP_Enter>", clear_inputs)

copy_menu = tk.Menu(window, tearoff=0)
copy_menu.add_command(label="Copy", command=copy_filename)
result_entry.bind("<Button-3>", show_copy_menu)

chamber_var.trace_add("write", update_filename)
run_var.trace_add("write", update_filename)
spec_var.trace_add("write", update_filename)
cwl_var.trace_add("write", update_filename)
customer_var.trace_add("write", update_filename)
scan_type_var.trace_add("write", update_filename)
machine_var.trace_add("write", update_filename)
bake_temp_var.trace_add("write", update_filename)
bake_time_var.trace_add("write", update_filename)
rescan_var.trace_add("write", update_filename)
update_filename()


# Start the application
window.mainloop()
