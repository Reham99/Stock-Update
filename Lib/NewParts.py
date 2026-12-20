#Adding parts to sys_parts file
import csv
import os
import shutil
from loadConfig import load_config


def add_partNumber(NEW_PARTS,BASE_DIR):
    syspartsfile = os.path.join(BASE_DIR, "sys_parts.csv")
    print(syspartsfile)
    # Append to the existing CSV (one column)
    with open(syspartsfile, "a", newline="") as f:
        writer = csv.writer(f)
        for value in NEW_PARTS:
            writer.writerow([value])   # wrap in list → one column
