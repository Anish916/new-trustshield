"""
Generates the TrustShield 360 bulk upload Excel template (.xlsx)
with data-validation dropdowns for Services and Photos Required.
Uses only Python standard library (zipfile + XML strings).

OOXML worksheet child-element order (strict):
  sheetViews → sheetFormatPr → cols → sheetData → dataValidations
"""

import io
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree


# ── helpers ───────────────────────────────────────────────────────────────────

def xe(s: str) -> str:
    """XML-escape a string for element content."""
    return (
        s.replace("&",  "&amp;")
         .replace("<",  "&lt;")
         .replace(">",  "&gt;")
         .replace('"',  "&quot;")
         .replace("'",  "&apos;")
    )


def col_letter(n: int) -> str:
    """0-indexed → Excel column letter (A, B … Z, AA …)."""
    result, n = "", n + 1
    while n:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result


# ── Column definitions ────────────────────────────────────────────────────────
# (header, hint, validation: None | "services" | "yesno")
COLUMNS = [
    ("Corporate Name",               "Legal business name as per records (required)",             None),
    ("Customer Code",                "Internal code e.g. VEND-001 (optional)",                    None),
    ("Legal Entity",                     "Corporate Entity  OR  Non-Corporate Entity",      "services"),
    ("Address",                      "Street name, building number or landmark",                  None),
    ("State",                        "State or Union Territory of operation",                     None),
    ("City and Pincode",             "City name followed by 6-digit pincode e.g. Mumbai 400001",  None),
    ("GSTIN",                        "Valid GST or GSTIN number (required)",                      None),
    ("Photos Required for Facility", "Yes  OR  No",                                            "yesno"),
]

SERVICE_LIST = "Corporate Entity,Non-Corporate Entity"
YESNO_LIST   = "Yes,No"
DV_LAST_ROW  = 1002   # data-validation applies to rows 3–1002


# ── Static XML parts ──────────────────────────────────────────────────────────

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
    '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
    '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
    '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
    '</Types>'
)

RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
    '</Relationships>'
)

WORKBOOK_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
    '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    '</Relationships>'
)

WORKBOOK = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
    '<sheets>'
    '<sheet name="Bulk Upload" sheetId="1" r:id="rId1"/>'
    '</sheets>'
    '</workbook>'
)

# Styles:
#   font 0 – default dark
#   font 1 – bold white (header)
#   font 2 – italic grey (hint)
#
#   fill 0 – none (required placeholder)
#   fill 1 – gray125 (required placeholder)
#   fill 2 – dark red  #B91C1C  (header bg)
#   fill 3 – off-white #FAFAFA  (hint bg)
#
#   border 0 – none
#   border 1 – medium red  (header)
#   border 2 – thin grey   (data/hint)
#
#   xf 0 – default
#   xf 1 – header  (font1 + fill2 + border1)
#   xf 2 – hint    (font2 + fill3 + border2 + wrap)
#   xf 3 – data    (font0 + fill0 + border2)
STYLES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
    '<fonts count="3">'
    '<font><sz val="11"/><name val="Calibri"/></font>'
    '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
    '<font><i/><sz val="10"/><color rgb="FF94A3B8"/><name val="Calibri"/></font>'
    '</fonts>'
    '<fills count="4">'
    '<fill><patternFill patternType="none"/></fill>'
    '<fill><patternFill patternType="gray125"/></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFB91C1C"/></patternFill></fill>'
    '<fill><patternFill patternType="solid"><fgColor rgb="FFFAFAFA"/></patternFill></fill>'
    '</fills>'
    '<borders count="3">'
    '<border><left/><right/><top/><bottom/><diagonal/></border>'
    '<border>'
    '<left style="medium"><color rgb="FFB91C1C"/></left>'
    '<right style="medium"><color rgb="FFB91C1C"/></right>'
    '<top style="medium"><color rgb="FFB91C1C"/></top>'
    '<bottom style="medium"><color rgb="FFB91C1C"/></bottom>'
    '</border>'
    '<border>'
    '<left style="thin"><color rgb="FFE2E8F0"/></left>'
    '<right style="thin"><color rgb="FFE2E8F0"/></right>'
    '<top style="thin"><color rgb="FFE2E8F0"/></top>'
    '<bottom style="thin"><color rgb="FFE2E8F0"/></bottom>'
    '</border>'
    '</borders>'
    '<cellStyleXfs count="1">'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'
    '</cellStyleXfs>'
    '<cellXfs count="4">'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
    '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0"'
    ' applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
    '<alignment vertical="center"/></xf>'
    '<xf numFmtId="0" fontId="2" fillId="3" borderId="2" xfId="0"'
    ' applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
    '<alignment wrapText="1" vertical="center"/></xf>'
    '<xf numFmtId="0" fontId="0" fillId="0" borderId="2" xfId="0"'
    ' applyBorder="1" applyAlignment="1">'
    '<alignment vertical="center"/></xf>'
    '</cellXfs>'
    '</styleSheet>'
)


# ── Builders ──────────────────────────────────────────────────────────────────

def build_shared_strings(strings: list) -> tuple:
    index_map = {s: i for i, s in enumerate(strings)}
    items = "".join(
        f'<si><t xml:space="preserve">{xe(s)}</t></si>'
        for s in strings
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        f' count="{len(strings)}" uniqueCount="{len(strings)}">'
        f'{items}'
        '</sst>'
    )
    return xml, index_map


def build_sheet(columns: list, si: dict) -> str:
    NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    num_cols = len(columns)

    # ── sheetViews (MUST be first) ────────────────────────────────────────────
    sheet_views = (
        '<sheetViews>'
        '<sheetView tabSelected="1" workbookViewId="0">'
        '<pane ySplit="2" topLeftCell="A3" activePane="bottomLeft" state="frozen"/>'
        '<selection pane="topLeft" activeCell="A1" sqref="A1"/>'
        '<selection pane="bottomLeft" activeCell="A3" sqref="A3"/>'
        '</sheetView>'
        '</sheetViews>'
    )

    # ── sheetFormatPr ─────────────────────────────────────────────────────────
    sheet_format = '<sheetFormatPr defaultRowHeight="18" customHeight="1"/>'

    # ── cols ─────────────────────────────────────────────────────────────────
    col_nodes = "".join(
        f'<col min="{i+1}" max="{i+1}" width="30" customWidth="1"/>'
        for i in range(num_cols)
    )
    cols = f'<cols>{col_nodes}</cols>'

    # ── sheetData ─────────────────────────────────────────────────────────────
    # Row 1: header (style 1)
    hdr_cells = "".join(
        f'<c r="{col_letter(i)}1" t="s" s="1"><v>{si[name]}</v></c>'
        for i, (name, _, _) in enumerate(columns)
    )
    row1 = f'<row r="1" ht="24" customHeight="1">{hdr_cells}</row>'

    # Row 2: hint (style 2) — importer always skips this row
    hint_cells = "".join(
        f'<c r="{col_letter(i)}2" t="s" s="2"><v>{si[hint]}</v></c>'
        for i, (_, hint, _) in enumerate(columns)
    )
    row2 = f'<row r="2" ht="20" customHeight="1">{hint_cells}</row>'

    sheet_data = f'<sheetData>{row1}{row2}</sheetData>'

    # ── dataValidations (rows 3 onwards — after hint row) ────────────────────
    dv_nodes = []
    for i, (_, _, vtype) in enumerate(columns):
        if vtype is None:
            continue
        letter = col_letter(i)
        sqref  = f"{letter}3:{letter}{DV_LAST_ROW}"
        lst    = SERVICE_LIST if vtype == "services" else YESNO_LIST
        dv_nodes.append(
            f'<dataValidation type="list" allowBlank="1" showDropDown="0"'
            f' showInputMessage="1" showErrorMessage="1"'
            f' sqref="{sqref}">'
            f'<formula1>&quot;{xe(lst)}&quot;</formula1>'
            f'</dataValidation>'
        )

    dv_block = ""
    if dv_nodes:
        dv_block = f'<dataValidations count="{len(dv_nodes)}">' + "".join(dv_nodes) + '</dataValidations>'

    # ── assemble in OOXML required order ──────────────────────────────────────
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{NS}">'
        f'{sheet_views}'
        f'{sheet_format}'
        f'{cols}'
        f'{sheet_data}'
        f'{dv_block}'
        '</worksheet>'
    )


def build_xlsx(columns: list) -> bytes:
    seen, all_strings = set(), []
    for name, hint, _ in columns:
        for s in (name, hint):
            if s not in seen:
                all_strings.append(s)
                seen.add(s)

    ss_xml, si = build_shared_strings(all_strings)
    sheet_xml  = build_sheet(columns, si)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml",        CONTENT_TYPES)
        zf.writestr("_rels/.rels",                RELS)
        zf.writestr("xl/workbook.xml",            WORKBOOK)
        zf.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_RELS)
        zf.writestr("xl/styles.xml",              STYLES)
        zf.writestr("xl/sharedStrings.xml",       ss_xml)
        zf.writestr("xl/worksheets/sheet1.xml",   sheet_xml)
    return buf.getvalue()


# ── Validate every XML part ───────────────────────────────────────────────────

def validate(raw: bytes) -> bool:
    ok = True
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for name in z.namelist():
            if not (name.endswith(".xml") or name.endswith(".rels")):
                continue
            try:
                ElementTree.fromstring(z.read(name))
                print(f"  PASS  {name}")
            except ElementTree.ParseError as exc:
                print(f"  FAIL  {name}: {exc}")
                ok = False
    return ok


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Building...")
    raw = build_xlsx(COLUMNS)

    print("Validating XML parts:")
    if not validate(raw):
        raise SystemExit("XML validation failed — template NOT written.")

    out = Path(__file__).parent.parent / "static" / "bulk_template.xlsx"
    out.write_bytes(raw)
    print(f"Done. {out.name}  ({out.stat().st_size} bytes)")
    print("Columns:", [c[0] for c in COLUMNS])
