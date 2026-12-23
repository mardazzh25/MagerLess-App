import os
from datetime import datetime
from getpass import getpass
from .config import WIDTH

def _in_notebook():
    try:
        from IPython import get_ipython
        shell = get_ipython()
        return shell is not None and "IPKernelApp" in shell.config
    except Exception:
        return False

def clear():
    if _in_notebook():
        from IPython.display import clear_output
        clear_output(wait=False)
    else:
        os.system("cls" if os.name == "nt" else "clear")

def header(title):
    print(f" {title} ".center(WIDTH, "="))

def line():
    print("-" * WIDTH)

def ask(prompt):
    return input(prompt).strip()

def ask_password(prompt):
    try:
        return getpass(prompt)
    except Exception:
        return input(prompt)

def pause(message="[Enter] Kembali"):
    input(f"\n{message}")

def ask_yes_no(prompt):
    while True:
        answer = ask(prompt).lower()
        if answer in ("y", "ya"):
            return True
        if answer in ("n", "t", "tidak"):
            return False
        print("Masukkan y atau n.")

def read_multiline(prompt):
    print(f"{prompt}:")
    return ask("> ")

def now_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def format_duration(minutes):
    hours, mins = divmod(int(minutes), 60)
    parts = []
    if hours:
        parts.append(f"{hours} jam")
    if mins:
        parts.append(f"{mins} menit")
    return " ".join(parts) if parts else "0 menit"

def format_clock(seconds):
    seconds = max(0, int(seconds))
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"
