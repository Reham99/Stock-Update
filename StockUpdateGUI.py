import tkinter as tk
from tkinter import ttk, filedialog
import yaml
import os
import subprocess
from Lib.loadConfig import load_config

config = load_config()

# ---------- DEFAULTS (taken from Lib/config.yaml) ----------
PUB = config.get("public", {})
PATHS = config.get("paths", {})
CONSTS = config.get("constants", {})
DL = config.get("downloads", {})
OUT = config.get("outputs", {})

DEFAULT_BASE_DIR = PUB.get("base_dir", "")
DEFAULT_SHOP = PUB.get("shop", "myshop")
DEFAULT_SMTP_SERVER = PUB.get("smtp_server", "smtp.example.com")
DEFAULT_SMTP_PORT = PUB.get("smtp_port", 587)
DEFAULT_IMAP_SERVER = PUB.get("imap_server", "imap.example.com")
DEFAULT_SAVE_DIR = PUB.get("save_dir", DEFAULT_BASE_DIR)
DEFAULT_EMAIL_TO = (PUB.get("email_to") or [""])[0]

def default_path(key, filename):
    return PATHS.get(key) or os.path.join(DEFAULT_BASE_DIR, filename)

DEFAULT_LISTINGS_FILE = default_path("listings_file", "ebay_listings.csv")
DEFAULT_SYS_PARTS_FILE = default_path("sys_parts_file", "sys_parts.csv")
DEFAULT_SYS_FILE = default_path("sys_file", "stock.csv")
DEFAULT_SUPPLIER_COSTS_FILE = default_path("supplier_costs_file", "supplier_costs.csv")
DEFAULT_ALTS_FILE = default_path("alts_file", "Alts.csv")
DEFAULT_KITS_FILE = default_path("kits_file", "kits.csv")
DEFAULT_S1_FILE = default_path("email_supplier_1_file", "email_supplier_1.csv")
DEFAULT_S2_FILE = default_path("email_supplier_2_file", "email_supplier_2.csv")
DEFAULT_WEB_FILE = default_path("web_supplier_file", "web_supplier.csv")
DEFAULT_FTP_FILE = default_path("ftp_supplier_file", "ftp_supplier.csv")

DEFAULT_X_INSIDE_SKUS = CONSTS.get("x_inside_skus") or []
DEFAULT_KEEP_ZERO_SKUS = CONSTS.get("keep_zero_skus") or []
DEFAULT_NEW_SKUS = CONSTS.get("new_skus") or []
DEFAULT_KNOWN_SUPPLIERS = CONSTS.get("known_suppliers") or []


# ---------- GUI LOGIC ----------

def browse_dir(var):
    path = filedialog.askdirectory()
    if path:
        var.set(path)

def browse_file(var):
    path = filedialog.askopenfilename()
    if path:
        var.set(path)
def add_path_row(frame, r, label, var, browse=True):
    ttk.Label(frame, text=label).grid(row=r, column=0, sticky="w")
    ttk.Entry(frame, textvariable=var, width=70).grid(row=r, column=1, sticky="we")
    if browse:
        ttk.Button(frame, text="Browse", command=lambda: browse_file(var)).grid(row=r, column=2, padx=5)
def save_config():
    # Build config dict from GUI values
    cfg = {
        "public": {
            "base_dir": base_dir_var.get(),
            "shop": shop_var.get(),
            "smtp_server": smtp_server_var.get(),
            "smtp_port": int(smtp_port_var.get() or DEFAULT_SMTP_PORT),
            "imap_server": imap_server_var.get(),
            "email_to": [email_to_var.get()] if email_to_var.get() else [],
            "save_dir": save_dir_var.get(),
        },
        "paths": {
            "listings_file": listings_file_var.get(),
            "sys_parts_file": sys_parts_file_var.get(),
            "sys_file": sys_file_var.get(),
            "supplier_costs_file": supplier_costs_file_var.get(),
            "alts_file": alts_file_var.get(),
            "kits_file": kits_file_var.get(),
            "email_supplier_1_file": s1_file_var.get(),
            "email_supplier_2_file": s2_file_var.get(),
            "web_supplier_file": web_file_var.get(),
            "ftp_supplier_file": ftp_file_var.get(),
        },
        "suppliers": config.get("suppliers", {}),   # subjects, URL, prefixes: edit in config.yaml
        "downloads": {
            "email_supplier_1": s1_var.get(),
            "email_supplier_2": s2_var.get(),
            "web_supplier": web_var.get(),
            "ftp_supplier": ftp_var.get(),
        },
        "outputs": {
            "full": full_var.get(),
            "ebay": ebay_var.get(),
            "unmatched": unmatched_var.get()
        },
        "logic": {
            "ignore_SO": ignore_so_var.get(),
        },
        "constants": {
            "x_inside_skus": x_inside_skus_text.get("1.0", "end").strip().splitlines(),
            "keep_zero_skus": keep_zero_skus_text.get("1.0", "end").strip().splitlines(),
            "new_skus": new_skus_text.get("1.0","end").strip().splitlines(),
            "known_suppliers": known_suppliers_text.get("1.0", "end").strip().splitlines(),
            "slash_inside_skus": CONSTS.get("slash_inside_skus") or [],
        },
    }

    with open("Lib/config.yaml", "w", encoding="utf-8") as f:
        yaml.dump(cfg, f, sort_keys=False, allow_unicode=True)

    status_label.config(text="Config saved successfully", foreground="green")

    print("stockUpdate started")
    subprocess.Popen(["python","Lib/stockUpdate.py"])

# ---------- BUILD GUI ----------

root = tk.Tk()
root.title("Stock Pipeline Configuration")
root.geometry("900x700")

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=5, pady=5)

# --- TAB 1: Public & Paths ---
tab_public = ttk.Frame(notebook)
notebook.add(tab_public, text="General & Paths")

# General frame
general_frame = ttk.LabelFrame(tab_public, text="General Settings")
general_frame.pack(fill="x", padx=5, pady=5)

base_dir_var = tk.StringVar(value=DEFAULT_BASE_DIR)
shop_var = tk.StringVar(value=DEFAULT_SHOP)
smtp_server_var = tk.StringVar(value=DEFAULT_SMTP_SERVER)
smtp_port_var = tk.StringVar(value=str(DEFAULT_SMTP_PORT))
imap_server_var = tk.StringVar(value=DEFAULT_IMAP_SERVER)
email_to_var = tk.StringVar(value=DEFAULT_EMAIL_TO)
save_dir_var = tk.StringVar(value=DEFAULT_SAVE_DIR)
listings_file_var = tk.StringVar(value=DEFAULT_LISTINGS_FILE)
sys_file_var = tk.StringVar(value=DEFAULT_SYS_FILE)
row = 0

ttk.Label(general_frame, text="Shop:").grid(row=row, column=0, sticky="w")
ttk.Entry(general_frame, textvariable=shop_var, width=20).grid(row=row, column=1, sticky="w")
row += 1

ttk.Label(general_frame, text="Email TO:").grid(row=row, column=0, sticky="w")
ttk.Entry(general_frame, textvariable=email_to_var, width=40).grid(row=row, column=1, sticky="w")
row += 1

add_path_row(general_frame, row, "Listings file:", listings_file_var) 
row += 1
add_path_row(general_frame, row, "Stock file:", sys_file_var)
row +=1


logic_frame = ttk.LabelFrame(tab_public, text="Logic")
logic_frame.pack(fill="x", padx=5, pady=5)

ignore_so_var = tk.BooleanVar(value=config.get("logic", {}).get("ignore_SO", False))
ttk.Checkbutton(logic_frame, text="Ignore SO items when conditions match", variable=ignore_so_var).pack(anchor="w")

# --- TAB 2: Downloads & Outputs ---
tab_steps = ttk.Frame(notebook)
notebook.add(tab_steps, text="Downloads & Outputs")

downloads_frame = ttk.LabelFrame(tab_steps, text="Supplier Downloads")
downloads_frame.pack(fill="x", padx=5, pady=5)

s1_var = tk.BooleanVar(value=DL.get("email_supplier_1", False))
s2_var = tk.BooleanVar(value=DL.get("email_supplier_2", False))
web_var = tk.BooleanVar(value=DL.get("web_supplier", False))
ftp_var = tk.BooleanVar(value=DL.get("ftp_supplier", False))

ttk.Checkbutton(downloads_frame, text="Download email supplier 1 file", variable=s1_var).pack(anchor="w")
ttk.Checkbutton(downloads_frame, text="Download email supplier 2 file", variable=s2_var).pack(anchor="w")
ttk.Checkbutton(downloads_frame, text="Download web supplier file", variable=web_var).pack(anchor="w")
ttk.Checkbutton(downloads_frame, text="Download FTP supplier file", variable=ftp_var).pack(anchor="w")

outputs_frame = ttk.LabelFrame(tab_steps, text="Output Files")
outputs_frame.pack(fill="x", padx=5, pady=5)

full_var = tk.BooleanVar(value=OUT.get("full", True))
ebay_var = tk.BooleanVar(value=OUT.get("ebay", True))
unmatched_var = tk.BooleanVar(value=OUT.get("unmatched", True))

ttk.Checkbutton(outputs_frame, text="Produce FULL output file", variable=full_var).pack(anchor="w")
ttk.Checkbutton(outputs_frame, text="Produce EBAY upload file", variable=ebay_var).pack(anchor="w")
ttk.Checkbutton(outputs_frame, text="Produce UNMATCHED file", variable=unmatched_var).pack(anchor="w")


# --- TAB 3: Columns & Constants ---
tab_columns = ttk.Frame(notebook)
notebook.add(tab_columns, text="Columns & Constants")

columns_frame = ttk.LabelFrame(tab_columns, text="Columns in FULL Output")
columns_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)

ttk.Label(columns_frame, text="Keep Zero SKUs (one per line):").pack(anchor="w")
keep_zero_skus_text = tk.Text(columns_frame, width=40, height=10)
keep_zero_skus_text.pack(fill="both", expand=True, padx=2, pady=2)
keep_zero_skus_text.insert("1.0", "\n".join(DEFAULT_KEEP_ZERO_SKUS))


ttk.Label(columns_frame, text="New SKUs to add to sys_parts (one per line):").pack(anchor="w")
new_skus_text = tk.Text(columns_frame, width=40, height=10)
new_skus_text.pack(fill="both", expand=True, padx=2, pady=2)
new_skus_text.insert("1.0", "\n".join(DEFAULT_NEW_SKUS))


constants_frame = ttk.LabelFrame(tab_columns, text="Constants")
constants_frame.pack(side="right", fill="both", expand=True, padx=5, pady=5)

ttk.Label(constants_frame, text="X_INSIDE_SKUS (one per line):").pack(anchor="w")
x_inside_skus_text = tk.Text(constants_frame, width=40, height=10)
x_inside_skus_text.pack(fill="both", expand=True, padx=2, pady=2)
x_inside_skus_text.insert("1.0", "\n".join(DEFAULT_X_INSIDE_SKUS))

ttk.Label(constants_frame, text="KNOWN_SUPPLIERS (one per line):").pack(anchor="w")
known_suppliers_text = tk.Text(constants_frame, width=40, height=5)
known_suppliers_text.pack(fill="both", expand=True, padx=2, pady=2)
known_suppliers_text.insert("1.0", "\n".join(DEFAULT_KNOWN_SUPPLIERS))



# --- TAB 4: Advanced ---
tab_advnced = ttk.Frame(notebook)
notebook.add(tab_advnced, text="Advanced")

# Advanced frame
Advanced_frame = ttk.LabelFrame(tab_advnced, text="Advanced config")
Advanced_frame.pack(fill="x", padx=5, pady=5)


ttk.Label(Advanced_frame, text="Base directory:").grid(row=row, column=0, sticky="w")
ttk.Entry(Advanced_frame, textvariable=base_dir_var, width=60).grid(row=row, column=1, sticky="we")
ttk.Button(Advanced_frame, text="Browse", command=lambda: browse_dir(base_dir_var)).grid(row=row, column=2, padx=5)
row += 1

ttk.Label(Advanced_frame, text="Save directory:").grid(row=row, column=0, sticky="w")
ttk.Entry(Advanced_frame, textvariable=save_dir_var, width=60).grid(row=row, column=1, sticky="we")
ttk.Button(Advanced_frame, text="Browse", command=lambda: browse_dir(save_dir_var)).grid(row=row, column=2, padx=5)
row += 1


# Paths frame
paths_frame = ttk.LabelFrame(tab_advnced, text="File Paths")
paths_frame.pack(fill="both", expand=True, padx=5, pady=5)


sys_parts_file_var = tk.StringVar(value=DEFAULT_SYS_PARTS_FILE)

supplier_costs_file_var = tk.StringVar(value=DEFAULT_SUPPLIER_COSTS_FILE)
alts_file_var = tk.StringVar(value=DEFAULT_ALTS_FILE)
kits_file_var = tk.StringVar(value=DEFAULT_KITS_FILE)
s1_file_var = tk.StringVar(value=DEFAULT_S1_FILE)
s2_file_var = tk.StringVar(value=DEFAULT_S2_FILE)
web_file_var = tk.StringVar(value=DEFAULT_WEB_FILE)
ftp_file_var = tk.StringVar(value=DEFAULT_FTP_FILE)

row = 0

add_path_row(paths_frame, row, "SYS parts file:", sys_parts_file_var); row += 1
add_path_row(paths_frame, row, "Supplier costs file:", supplier_costs_file_var); row += 1
add_path_row(paths_frame, row, "Alts file:", alts_file_var); row += 1
add_path_row(paths_frame, row, "Kits file:", kits_file_var); row += 1
add_path_row(paths_frame, row, "Email supplier 1 file:", s1_file_var); row += 1
add_path_row(paths_frame, row, "Email supplier 2 file:", s2_file_var); row += 1
add_path_row(paths_frame, row, "Web supplier file:", web_file_var); row += 1
add_path_row(paths_frame, row, "FTP supplier file:", ftp_file_var); row += 1



# --- BOTTOM: Save button & status ---
bottom_frame = ttk.Frame(root)
bottom_frame.pack(fill="x", padx=5, pady=5)

ttk.Button(bottom_frame, text="Save Config", command=save_config).pack(side="right")
status_label = ttk.Label(bottom_frame, text="", foreground="green")
status_label.pack(side="left", padx=10)

root.mainloop()
