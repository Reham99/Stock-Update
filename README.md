# eBay Stock Update

A Python tool that keeps eBay listing quantities in line with warehouse stock.
It reads the eBay "Edit price & quantity" export, works out how many of each listing can be sold
from our stock (plus supplier stock for special-order listings), and produces a file ready to
upload back to eBay. A small Tkinter GUI holds the settings, and a summary is emailed after each run.

## How it works

```
StockUpdateGUI.py  ──saves──▶  Lib/config.yaml  ──read by──▶  Lib/stockUpdate.py
                                                               │
          supplier stock files (email / web / FTP) ◀───────────┤ SupplDownload.py
          eBay listings + stock export + kits + alts ──────────┤ Parser.py
                                                               ▼
                      All_matched_<shop>_EBAY.csv  (upload to eBay)
                      All_matched_<shop>_FULL.csv, Unmatched_<shop>.csv, SO_Ignored_<shop>.csv
                      + summary email
```

1. **Supplier stock** – downloads the latest supplier stock files, depending on the tick boxes.
   Suppliers are named by how their file arrives: two as **email attachments** (IMAP),
   one as a **public CSV** (HTTPS) and one from an **FTPS** server. Subjects, file names, the URL and
   part-number prefixes are set in the `suppliers` section of the config.
2. **Read the listing SKU** – each eBay custom label is split on `|` and parsed by `Parser.py`
   into part numbers and quantities (see below).
3. **Work out stock** for each part:
   - our free stock from the stock export, summed across rows;
   - parts in the **Alts** file share one stock total with their alternatives;
   - parts in **keep_zero_skus** are always 0;
   - listings whose SKU starts with `SO` (special order) also count supplier stock.
4. **Listing quantity** = the number of complete sets we can make:
   `min(stock of each part // quantity needed)`.
5. **Ignore SO** (optional) – SO listings with no supplier stock file and none of our stock are left
   out of the upload, so eBay keeps them as they are.

### SKU formats the parser understands

| Format | Example |
|---|---|
| Location, part, quantity | `DSV004 \| BU567 \| 10 \| NRP` |
| Several parts | `M \| B3185 \| B3186 \| B3187` |
| Part with quantity | `UI038 \| VBJ1042 x4 \| DWD`, `A-BSND016 \| RS410404 x 4` |
| Quantity for the whole listing | `A-DSU034 \| 3M06311 \| FSA023 \| x12` |
| Slash-separated parts | `BSUD058 \| E0900/E2000 \| NRP` |
| Kits | a kit code listed in `kits.csv` |

Part numbers that really contain an `X` or a `/` (e.g. `ABC10X100`, `ABC-100/200`) are listed in
the config so they aren't read as quantities or split. Words like `NRP`, `MIE` and `LL` are ignored.

## Project structure

```
StockUpdateGUI.py          GUI: edit settings, save config, start the update
Lib/
  stockUpdate.py           main pipeline
  Parser.py                SKU label parser
  SupplDownload.py         supplier stock downloads (IMAP, HTTPS, FTPS)
  NewParts.py              adds new part numbers to sys_parts.csv
  loadConfig.py            reads config.yaml (expands environment variables)
  config.example.yaml      settings template
```

## Setup (Windows)

1. Install Python 3.10+ and the packages:
   ```
   pip install -r requirements.txt
   ```
2. Copy `Lib/config.example.yaml` to `Lib/config.yaml` and fill in your paths.
3. Set the passwords as Windows environment variables (they are never stored in the code):

   | Variable | Used for |
   |---|---|
   | `SMTP_USER`, `SMTP_PASSWORD` | summary email, and reading the email suppliers' stock emails |
   | `FTP_SUPPLIER_HOST`, `FTP_SUPPLIER_USER`, `FTP_SUPPLIER_PASS` | FTP supplier stock file |

   ```
   setx SMTP_USER "you@example.com"
   setx SMTP_PASSWORD "..."
   ```

## Running

From the project folder:
```
python StockUpdateGUI.py
```
Check the settings and click **Save Config** – the update starts straight away.
Then upload `All_matched_<shop>_EBAY.csv` in Seller Hub → Reports → Upload.

## Input files

| File | Columns used |
|---|---|
| eBay listings export | `Item number`, `Custom label (SKU)` + the standard price/quantity columns |
| Stock export | 2nd column = part number, 3rd column = free stock |
| sys_parts.csv | `Part Number` |
| Supplier costs file | `Suppl` (supplier code), `Part&Des` (part number) |
| Email supplier 1 | `Item`, `Stock Level` |
| Email supplier 2 | `Item number`, `Quantity Available` |
| Web supplier | `Stock No`, `Available` (Y/N) |
| FTP supplier | `product_code`, `product_stocklevel` |
| kits.csv | `Kits`, `Part number`, `Quantity` |
| Alts.csv | one group of alternative part numbers per row |

Data files are not included in this repository.
