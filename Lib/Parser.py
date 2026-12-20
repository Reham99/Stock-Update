import re
# ================= PARSER =================
def parse_label_parts(label_parts, valid_parts, kit_map, supplier_parts,X_INSIDE_SKUS,SLASH_INSIDE_SKU):
    """
    Fully robust SKU parser.

    Handles:
    - Loc | Part | qty                Ex: DSV004 | BU567 | 10 | NRP
    - Loc | Part | Part               Ex: M | B3185 | B3186 | B3187 | B3190 | B3195
    - SKU X QTY
        - Loc | Part xqty             Ex: UI038 | VBJ1042 x4 | DWD
        - Loc | Part x qty            Ex: A-BSND016 | RS410404 x 4
        - Loc | Part | Part | xqty    Ex: A-DSU034 | 3M06311 | FSA023 | 3MMT36 | x12
        - except some parts defined in X_INSIDE_SKUS
    - Slash-separated SKUs:
        - Loc | Part/Part             Ex: BSUD058 | E0900/E2000 | NRP
        - Loc | Part / Part           Ex: BSUD078 | G1450 / G1525 / G1665
        - Loc | Part / Part xqty      Ex: UW001 | S1860 / 100024 x2 | NRP
    - Kits
    """
    
    tokens = []
    results = []
    is_kit = False

    # --------------------
    # 1. Normalisation
    # --------------------
    for raw in label_parts:
        p = raw.strip().upper()

        # kit shortcut
        if p in kit_map:
            return kit_map[p], True
        # normalise spaced quantity: "X 4" → "X4"
        p = re.sub(r'\s*X\s*(\d+)', r'X\1', p)

        # IMPORTANT:
        # only split on "/" if the FULL token is NOT a known SKU
        if "/" in p and p not in valid_parts and p not in supplier_parts and p not in SLASH_INSIDE_SKU:
            tokens.extend([x.strip() for x in p.split("/")])
        else:
            tokens.append(p)


    # --------------------
    # 2. Parse tokens
    # --------------------
    i = 0
    while i < len(tokens):
        t = tokens[i]
        
        # ---- Case: SKUxQTY ----
        m = re.match(r'^(.+?)X(\d+)$', t)
        if m:
            #Skip the parts that cotain x but not for qty
            if t in X_INSIDE_SKUS:
                qty = 1
                if i + 1 < len(tokens) and tokens[i + 1].isdigit():
                    qty = int(tokens[i + 1])
                    i += 1
                results.append({"part": t, "qty": qty})
                i += 1
                continue
            sku, qty = m.group(1), int(m.group(2))
            if sku in valid_parts or sku in supplier_parts:
                results.append({"part": sku, "qty": qty})
            i += 1
            continue

        # ---- Case: Normal SKU (qty=1 or followed by qty) ----
        if t in valid_parts or t in supplier_parts:
            qty = 1
            if i + 1 < len(tokens) and tokens[i + 1].isdigit():
                qty = int(tokens[i + 1])
                i += 1
            results.append({"part": t, "qty": qty})
            i += 1
            continue

        # ---- Case: Standalone XQTY token ----
        if t.startswith("X") and t[1:].isdigit() and results:
            results[-1]["qty"] *= int(t[1:])
            i += 1
            continue

        # ---- Ignore junk (LL, NRP, etc.) ----
        i += 1
    return results, False