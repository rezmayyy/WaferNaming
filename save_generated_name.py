import re
from pathlib import Path

RESULTS_ROOT = Path(r"C:Foo\Bar")


def chamber_number(raw):
    number = (raw or "").strip()
    if number[:1].upper() == "C":
        number = number[1:]
    return number


def chamber_folder_name(raw):
    number = chamber_number(raw)
    return f"Chamber {number}" if number else ""


def safe_filename(name):
    cleaned = re.sub(r'[<>:"/\\|?*]', "_", name).rstrip(" .")
    return cleaned or "untitled"


def folder_name_from_display(displayed, chamber_raw, run="", spec="", cwl="", customer=""):
    displayed = (displayed or "").strip()
    if displayed:
        return safe_filename(displayed.split(" - ")[0].strip())
    return run_folder_name(chamber_raw, run, spec, cwl, customer)


def save_directory(chamber_raw, run="", spec="", cwl="", customer="", displayed=""):
    chamber = chamber_folder_name(chamber_raw)
    run_folder = folder_name_from_display(displayed, chamber_raw, run, spec, cwl, customer)
    return RESULTS_ROOT / chamber / run_folder


def run_folder_name(chamber_raw, run="", spec="", cwl="", customer=""):
    number = chamber_number(chamber_raw)
    if not number:
        return ""

    name = f"C{number}-{run.strip()}_{spec.strip()}"
    cwl = cwl.strip()
    customer = customer.strip()
    if cwl:
        name += f"_{cwl}"
    if customer:
        name += f" {customer}"
    return safe_filename(name)


def create_run_folder(chamber_raw, run="", spec="", cwl="", customer="", displayed=""):
    folder = chamber_folder_name(chamber_raw)
    if not folder:
        raise ValueError("missing_chamber")

    dest_dir = save_directory(chamber_raw, run, spec, cwl, customer, displayed)
    if dest_dir.exists():
        return dest_dir, False

    dest_dir.mkdir(parents=True, exist_ok=True)
    return dest_dir, True
