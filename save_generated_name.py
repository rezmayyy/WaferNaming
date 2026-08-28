import re
from pathlib import Path


def desktop_dir():
    for path in (Path.home() / "OneDrive" / "Desktop", Path.home() / "Desktop"):
        if path.is_dir():
            return path
    return Path.home() / "Desktop"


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


def save_directory(chamber_raw, run="", spec="", cwl="", customer=""):
    chamber = chamber_folder_name(chamber_raw)
    run_folder = run_folder_name(chamber_raw, run, spec, cwl, customer)
    return desktop_dir() / "temp" / chamber / run_folder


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


def create_run_folder(chamber_raw, run="", spec="", cwl="", customer=""):
    folder = chamber_folder_name(chamber_raw)
    if not folder:
        raise ValueError("missing_chamber")

    dest_dir = save_directory(chamber_raw, run, spec, cwl, customer)
    dest_dir.mkdir(parents=True, exist_ok=True)
    return dest_dir
