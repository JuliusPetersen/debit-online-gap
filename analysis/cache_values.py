"""Store computed values next to the formulas in the workbook, so previews that do not
recalculate (Quick Look, mail previews) still show numbers. Excel recalculates on open anyway.
Values come from the `formulas` package, the same engine the tests use."""
import html
import pathlib
import re
import shutil
import tempfile
import zipfile

import formulas
import numpy as np
from formulas.tokens.operand import XlError

CELL = re.compile(r'<c r="([A-Z]+[0-9]+)"( s="[0-9]+")?><f>(.*?)</f><v></v></c>')


def _sheet_files(z):
    wb = z.read("xl/workbook.xml").decode()
    rels = z.read("xl/_rels/workbook.xml.rels").decode()
    target = dict(re.findall(r'Id="(rId[0-9]+)"[^>]*Target="/?(?:xl/)?([^"]+)"', rels))
    target.update({k: v for v, k in re.findall(r'Target="/?(?:xl/)?([^"]+)"[^>]*Id="(rId[0-9]+)"', rels)})
    return {name: "xl/" + target[rid] for name, rid in re.findall(r'name="([^"]+)"[^>]*r:id="(rId[0-9]+)"', wb)}


def cache(path):
    path = pathlib.Path(path)
    sol = formulas.ExcelModel().loads(str(path)).finish().calculate()
    book = f"[{path.name}]".upper()
    values = {}
    for key, rng in sol.items():
        m = re.match(r"'(\[[^\]]+\])([^']+)'!([A-Z]+[0-9]+)$", key)
        if m and m.group(1).upper() == book:
            v = np.asarray(rng.value).ravel()
            if v.size == 1:
                values[(m.group(2).upper(), m.group(3))] = v[0]

    def cell_xml(sheet, ref, style, formula):
        v = values.get((sheet, ref))
        if v is None or isinstance(v, XlError):  # leave errors for Excel to show
            return None
        if isinstance(v, (bool, np.bool_)):
            return f'<c r="{ref}"{style or ""} t="b"><f>{formula}</f><v>{int(v)}</v></c>'
        if isinstance(v, (int, float, np.integer, np.floating)):
            if not np.isfinite(v):
                return None
            return f'<c r="{ref}"{style or ""}><f>{formula}</f><v>{repr(float(v))}</v></c>'
        if isinstance(v, str):
            return f'<c r="{ref}"{style or ""} t="str"><f>{formula}</f><v>{html.escape(v, quote=False)}</v></c>'
        return None

    filled = 0
    with zipfile.ZipFile(path) as zin:
        sheets = _sheet_files(zin)
        tmp = pathlib.Path(tempfile.mkstemp(suffix=".xlsx")[1])
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                sheet = next((n for n, f in sheets.items() if f == item.filename), None)
                if sheet:
                    def sub(m):
                        nonlocal filled
                        new = cell_xml(sheet.upper(), m.group(1), m.group(2), m.group(3))
                        if new is None:
                            return m.group(0)
                        filled += 1
                        return new
                    data = CELL.sub(sub, data.decode()).encode()
                zout.writestr(item, data)
    shutil.move(tmp, path)
    return filled


if __name__ == "__main__":
    import sys
    print("cached", cache(sys.argv[1] if len(sys.argv) > 1 else "public/downloads/debit-online-gap-model.xlsx"), "values")
