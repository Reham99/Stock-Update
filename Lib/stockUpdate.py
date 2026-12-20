import pandas as pd
import re
import os
from datetime import datetime
import smtplib
import traceback
from email.message import EmailMessage
import yaml
import os
from loadConfig import load_config
from NewParts import add_partNumber
from Parser import parse_label_parts
from SupplDownload import supplDownload
config = load_config()


# ================= CONFIG =================
BASE_DIR = config['public']['base_dir']
SHOP = config['public']['shop']
IGNORE_SO = config['logic']['ignore_SO']

LISTINGS_FILE = config['paths']['listings_file']
SYS_PARTS_FILE = config['paths']['sys_parts_file']
SYS_FILE = config['paths']['sys_file']
SUPPLIER_COSTS_FILE = config['paths']['supplier_costs_file']
ALTS_FILE = config['paths']['alts_file']
KITS_FILE = config['paths']['kits_file']
S1_FILE = config['paths']['email_supplier_1_file']
S2_FILE = config['paths']['email_supplier_2_file']
WEB_FILE = config['paths']['web_supplier_file']
FTP_FILE = config['paths']['ftp_supplier_file']

########## Suppliers ##########
# Suppliers are named by how their stock file arrives (see SupplDownload.py).
SUPPLIERS = config['suppliers']
S1_DOWNLOAD = config['downloads']['email_supplier_1']
S2_DOWNLOAD = config['downloads']['email_supplier_2']
WEB_DOWNLOAD = config['downloads']['web_supplier']
FTP_DOWNLOAD = config['downloads']['ftp_supplier']
S1_PREFIX = SUPPLIERS['email_supplier_1'].get('part_prefix', '')
S2_PREFIX = SUPPLIERS['email_supplier_2'].get('part_prefix', '')
WEB_PREFIX = SUPPLIERS['web_supplier'].get('part_prefix', '')
WEB_IN_STOCK_QTY = int(SUPPLIERS['web_supplier'].get('in_stock_qty', 10))
supplDownload(config)
########## Output paths ##########
FULL_OUTPUT = f"{BASE_DIR}/All_matched_{SHOP}_FULL.csv"
EBAY_UPLOAD = f"{BASE_DIR}/All_matched_{SHOP}_EBAY.csv"
UNMATCHED_FILE = f"{BASE_DIR}/Unmatched_{SHOP}.csv"
SO_IGNORED_FILE = f"{BASE_DIR}/SO_Ignored_{SHOP}.csv"
########## Email config ##########
EMAIL_TO = config['public']['email_to']
SMTP_SERVER = config['public']['smtp_server']
SMTP_PORT = int(config['public']['smtp_port'])
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
########## Constants ##########
X_INSIDE_SKUS = config['constants']['x_inside_skus']
X_INSIDE_SKUS = {sku.upper() for sku in X_INSIDE_SKUS}
KEEP_ZERO_SKUS = config['constants']['keep_zero_skus']
KEEP_ZERO_SKUS = {sku.upper() for sku in KEEP_ZERO_SKUS}
KNOWN_SUPPLIERS = config['constants']['known_suppliers']
SLASH_INSIDE_SKU = config['constants'].get('slash_inside_skus') or []
NEW_PARTS = config['constants']['new_skus']
if NEW_PARTS:
    add_partNumber(NEW_PARTS,BASE_DIR)



# ================= EMAIL =================
def send_email(subject, body):
    msg = EmailMessage()
    msg["From"] = SMTP_USER
    msg["To"] = ", ".join(EMAIL_TO)
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as s:
        s.starttls()
        s.login(SMTP_USER, SMTP_PASSWORD)
        s.send_message(msg)

def send_error(stage, err):
    send_email(
        "❌ Stock Update FAILED",
        f"Stage: {stage}\n\n{err}\n\n{traceback.format_exc()}"
    )

# ================= Normalization =================
def normalize(x):
    return "" if pd.isna(x) else str(x).strip().upper()


# ================= MAIN =================
def main():
    try:
        report = {
            "total": 0,
            "matched": 0,
            "unmatched": 0,
            "so_ignored": 0,
            "email_supplier_1_so": 0,
            "email_supplier_2_so": 0,
            "web_supplier_so": 0,
            "ftp_supplier_so": 0,
            "supplier_stock": 0,
            "our_stock_only": 0
        }

        # ---- Listings ----
        print("reading listings file")
        df = pd.read_csv(LISTINGS_FILE, dtype={"Item number": str}, skiprows=[0])
        report["total"] = len(df)

        df["FULL_SKU"] = df["Custom label (SKU)"].astype(str).str.upper()
        df["label_parts"] = (
            df["FULL_SKU"]
            .str.split(r"\|")
            .apply(lambda x: [i.strip() for i in x])
        )
        df["Item number"] = df["Item number"].ffill()
        
        # ---- SYS Parts ----
        print("reading sys parts file")
        valid_parts = set(
            pd.read_csv(SYS_PARTS_FILE, dtype=str)["Part Number"]
            .astype(str).str.upper()
        )
        
        # ---- Suppliers ----
        print("reading email supplier 1 file")
        s1_df = pd.read_csv(S1_FILE, dtype=str)
        s1_df["part"] = S1_PREFIX + s1_df["Item"].str.upper()
        s1_stock = dict(zip(s1_df["part"], s1_df["Stock Level"].astype(int)))
        print("reading email supplier 2 file")
        s2_df = pd.read_csv(S2_FILE, dtype=str)
        s2_df["part"] = S2_PREFIX + s2_df["Item number"].str.upper()
        s2_stock = dict(zip(s2_df["part"], s2_df["Quantity Available"].astype(int)))
        print("reading web supplier file")
        web_df = pd.read_csv(WEB_FILE, dtype=str, encoding="cp1252")
        web_df["part"] = WEB_PREFIX + web_df["Stock No"].str.upper()
        web_df["stock"] = web_df["Available"].apply(
            lambda x: WEB_IN_STOCK_QTY if str(x).upper() == "Y" else 0
        )
        web_stock = dict(zip(web_df["part"], web_df["stock"]))
        print("reading FTP supplier file")
        ftp_df = pd.read_csv(FTP_FILE, dtype=str)
        ftp_stock = dict(zip(ftp_df["product_code"], ftp_df["product_stocklevel"].astype(int)))
        
        supplier_parts = set(s1_stock) | set(s2_stock) | set(web_stock) | set(ftp_stock)
        
        print("reading supplier costs file")
        costs_df = pd.read_csv(SUPPLIER_COSTS_FILE, dtype=str)
        costs_df["Part&Des"] = costs_df["Part&Des"].astype(str).str.upper().str.strip()
        part_supplier = dict(zip(costs_df["Part&Des"], costs_df["Suppl"]))


        # ---- Kits ----
        print("reading Kits file")
        kits_df = pd.read_csv(KITS_FILE, dtype=str)
        for c in kits_df.columns:
            kits_df[c] = kits_df[c].map(normalize)
        kits_df["Quantity"] = kits_df["Quantity"].astype(int)

        kit_map = {}
        for _, r in kits_df.iterrows():
            kit_map.setdefault(r["Kits"], []).append(
                {"part": r["Part number"], "qty": r["Quantity"]}
            )

        

        matched, unmatched, so_ignored = [], [], []
            
        # ---- Match ----
        for _, row in df.iterrows():
            parts, is_kit = parse_label_parts(
                row["label_parts"],
                valid_parts,
                kit_map,
                supplier_parts,
                X_INSIDE_SKUS,
                SLASH_INSIDE_SKU
            )
            row["_is_kit"] = is_kit
            if not parts:
                unmatched.append(row)
                report["unmatched"] += 1
                continue

            sku = row["FULL_SKU"]
            starts_so = sku.startswith("SO")

            row["_parts"] = parts
            row["_starts_so"] = starts_so
            row["_has_supplier"] = any(p["part"] in supplier_parts for p in parts)
            matched.append(row)
            report["matched"] += 1

        # ---- SYS Stock ----
        print("reading stock file")
        sys_df = pd.read_csv(SYS_FILE, dtype=str, encoding="latin1")
        sys_df["part"] = sys_df.iloc[:, 1].apply(normalize)
        sys_df["stock"] = sys_df.iloc[:, 2].str.replace(",", "").astype(int)
        # Force zero stock for specific SKUs
        sys_df.loc[sys_df["part"].isin(KEEP_ZERO_SKUS), "stock"] = 0
        sys_stock = sys_df.groupby("part")["stock"].sum().to_dict()
        
        # ---- Alts ----
        alt_df = pd.read_csv(ALTS_FILE, dtype=str, keep_default_na=False)
        groups = []
        for _, r in alt_df.iterrows():
            parts = [normalize(x) for x in r if x.strip()]
            if len(parts) >= 2:
                groups.append(parts)

        part_to_group = {
            part: gid
            for gid, group in enumerate(groups, 1)
            for part in group
        }
        group_stock = {
            gid: sys_df[
            sys_df["part"].isin(
            [p for p, g in part_to_group.items() if g == gid]
            )
            ]["stock"].sum()
            for gid in set(part_to_group.values())
            }
        #-----------------------
        def part_stock(p, row):
            #base = sys_stock.get(p, 0)
            if p in part_to_group:
                gid = part_to_group[p]
                base = group_stock.get(gid, 0)
            else:
                base = sys_stock.get(p, 0)

            if row["_starts_so"]:#if it's not SO, we can't order it and have it in 3 days, so if our stock is 0 keep it 0 till we have stock 
                if p in s1_stock and S1_DOWNLOAD:
                    report["email_supplier_1_so"] += 1
                    return base + s1_stock[p]
                if p in s2_stock and S2_DOWNLOAD:
                    report["email_supplier_2_so"] += 1
                    return base + s2_stock[p]
                if p in web_stock and WEB_DOWNLOAD:
                    report["web_supplier_so"] += 1
                    return base + web_stock[p]
                if p in ftp_stock and FTP_DOWNLOAD:
                    report["ftp_supplier_so"] += 1
                    return base + ftp_stock[p]
            return base

        for r in matched:
            buildable = []
            total_cost = 0
            suppliers_used = set()
            for p in r["_parts"]:
                part = p["part"]
                qty = p["qty"]
            
                # stock calculation
                available = part_stock(part, r)
                buildable.append(available // qty)
            
                # cost calculation
                if part in part_supplier:
                    suppliers_used.add(part_supplier.get(part, ""))
            
            our_stock = min(buildable) if buildable else 0

            r["suppl"] = ",".join(sorted(suppliers_used)).upper()
            
        
            # ---------- SO ignore decision ----------
            if IGNORE_SO:#stop ignoring SOs so we keep our stock regardless what supplier is
                if r["_starts_so"] and not r["_has_supplier"] and r["suppl"] not in KNOWN_SUPPLIERS:
                    if our_stock == 0:#we can order it and it's not in known_suppliers but we don't keep stock
                        r["_ignored"] = True
                        so_ignored.append(r)
                        report["so_ignored"] += 1
                        continue
            
            r["_ignored"] = False
            r["new_stock"] = our_stock
        
            if r["_starts_so"] and r["_has_supplier"]:
                report["supplier_stock"] += 1
            else:
                report["our_stock_only"] += 1

        matched_df = pd.DataFrame(matched)
        matched_df.to_csv(FULL_OUTPUT, index=False)

        ebay_df = matched_df[
            ~matched_df.get("_ignored", False)
        ].copy()
        ebay_df["Available quantity"] = ebay_df["new_stock"]
        ebay_df["Available quantity"] = (
            ebay_df["Available quantity"]
            .fillna(0)
            .astype(int)
        )
        ebay_df = ebay_df[
            ["Action", 
             "Category name", 
             "Item number", "Title",
             "Listing site", "Currency", "Start price",
             "Buy It Now price",
             "Available quantity",
             "Relationship", "Relationship details",
             "Custom label (SKU)"]
        ]
        ebay_df["Action"] = ebay_df["Action"].fillna("Revise")
        ebay_df.to_csv(EBAY_UPLOAD, index=False)

        pd.DataFrame(unmatched).to_csv(UNMATCHED_FILE, index=False)
        if IGNORE_SO:
            pd.DataFrame(so_ignored).to_csv(SO_IGNORED_FILE, index=False)

        send_email(
            f"✅ Ebay {SHOP} Stock Update Completed",
            "\n".join(f"{k}: {v}" for k, v in report.items())
        )
        print("Files generated successfully")
    except Exception as e:
        #send_error("Main", e)
        print(e)
    
    
if __name__ == "__main__":
    main()
