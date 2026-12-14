"""Stdlib-only OOXML R05 Workbook Builder, Formula Evaluator & Parity Verifier.

Pure ``zipfile`` + ``xml.etree.ElementTree`` implementation requiring zero
third-party spreadsheet dependencies (no ``openpyxl`` or headless LibreOffice).

Supports two complementary workflows:
1. ``upgrade_r05_workbook(orig_xlsx_path, candidate_xlsx_path, out_xlsx_path)``:
   Preserves all 5 canonical worksheets and 64 original formula strings verbatim
   from the original canonical workbook while upgrading ``R05 UPS scenarios`` and
   ``R05 UPS budgets`` for ``R05-AF-02`` (strict integer / non-blank admission)
   and ``R05-AF-05`` (explicit ``Opening launch pool UPS`` carry-forward column
   + multi-epoch ``mint == 0`` carry-forward scenario), syncing cached ``<v>``
   values deterministically.
2. ``build_synthetic_r05_workbook(...)`` + ``verify_r05_workbook_parity(...)``:
   Self-contained OOXML builder and independent recursive-descent Excel formula
   evaluator used in CI tests to prove cell-for-cell agreement between OOXML
   formulas and Python ``model_case()`` / ``admit_scenario_inputs()``.
"""

from __future__ import annotations

import hashlib
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from .r05_closed_economy import (
    CANONICAL_ORIG_WORKBOOK_SHA256,
    Budget,
    admit_scenario_inputs,
    model_case,
)

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"

NS = {"x": MAIN_NS, "r": REL_NS}

DEFAULT_R05_BUDGETS: Tuple[Budget, ...] = (
    Budget("A", 8_000, 1_500, 500, 3, 1_000, 1_000),
    Budget("B", 14_000, 3_000, 1_000, 4, 2_000, 3_000),
    Budget("C", 30_000, 5_000, 2_000, 6, 5_000, 8_000),
)

# 13 canonical scenarios + 1 multi-epoch carry-forward (mint == 0) scenario (AF-05)
# Tuple format:
# (name, open_sats, opening_ups, settled_sats, operating_cost_sats, buffer_sats,
#  eligible_profit_cap_sats, sats_per_ups, requested_mint, reinvest_bps,
#  opening_launch_pool_ups)
DEFAULT_R05_SCENARIOS: Tuple[Tuple[Any, ...], ...] = (
    ("1 BTC eligible", 0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 1_000_000, 8_000, 0),
    ("2 BTC eligible", 0, 0, 200_000_000, 0, 0, 200_000_000, 1_000, 1_000_000, 8_000, 0),
    ("0.5 BTC eligible", 0, 0, 50_000_000, 0, 0, 50_000_000, 1_000, 1_000_000, 8_000, 0),
    ("Operating cost + buffer", 0, 0, 100_000_000, 30_000_000, 20_000_000, 70_000_000, 1_000, 1_000_000, 8_000, 0),
    ("Unpaid costs: no sweep", 0, 0, 10_000_000, 30_000_000, 0, 0, 1_000, 1_000_000, 8_000, 0),
    ("Existing supply and BTC", 100_000_000, 80_000, 50_000_000, 0, 0, 50_000_000, 1_000, 1_000_000, 8_000, 0),
    ("Issue smaller than capacity", 0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 40_000, 8_000, 0),
    ("No authorization to mint", 0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 0, 8_000, 0),
    ("10% allocation", 0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 1_000_000, 1_000, 0),
    ("100% allocation", 0, 0, 100_000_000, 0, 0, 100_000_000, 1_000, 1_000_000, 10_000, 0),
    ("Other candidate rate", 0, 0, 100_000_000, 0, 0, 100_000_000, 777, 1_000_000, 8_000, 0),
    ("No net eligible profit", 0, 0, 100_000_000, 0, 0, 0, 1_000, 1_000_000, 8_000, 0),
    ("No settled receipts", 0, 0, 0, 0, 0, 0, 1_000, 1_000_000, 8_000, 0),
    ("Carry-forward when mint == 0", 100_000_000, 100_000, 0, 0, 0, 0, 1_000, 0, 8_000, 29_000),
)

SCENARIO_HEADERS: Tuple[str, ...] = (
    "Scenario",
    "Opening reserve sats",
    "Opening UPS",
    "Settled earned sats",
    "External cost sats",
    "Operating buffer sats",
    "Eligible profit cap sats",
    "Scenario sats / UPS",
    "Authorized issue UPS",
    "Hub reinvest bps",
    "Opening launch pool UPS",
    "Paid ext. sats",
    "Unpaid ext. sats",
    "Sweep sats",
    "Closing reserve sats",
    "Retained op sats",
    "Backing cap UPS",
    "Mint UPS",
    "Closing UPS",
    "Headroom UPS",
    "Launch pool UPS",
    "Fund A UPS",
    "Fund B UPS",
    "Fund C UPS",
    "Total committed UPS",
    "Carry UPS",
    "Funded count",
    "Sats delta",
    "UPS delta",
    "Admission",
)

BUDGET_HEADERS: Tuple[str, ...] = (
    "Candidate ID",
    "Development UPS",
    "Compute / period",
    "Service / period",
    "Runway periods",
    "Compliance UPS",
    "Contingency UPS",
    "Requested UPS",
)

OUTPUT_KEYS: Tuple[str, ...] = (
    "paid",
    "unpaid",
    "sweep",
    "reserve",
    "operating_retained",
    "cap",
    "mint",
    "supply",
    "headroom",
    "pool",
    "fund_a",
    "fund_b",
    "fund_c",
    "committed",
    "carry",
    "funded",
    "sat_delta",
    "ups_delta",
)


@dataclass(frozen=True)
class WorkbookParityReport:
    """Structured parity report comparing OOXML evaluation to Python R05.1."""

    workbook_sha256: str
    original_formula_count: int
    original_formulas_preserved: bool
    scenarios_checked: int
    pass_scenarios: int
    hold_scenarios: int
    numeric_cells_verified: int
    admission_cells_verified: int
    budget_cells_verified: int
    errors: Tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.errors and self.original_formulas_preserved


class _Blank:
    """Sentinel distinguishing blank Excel cells from numeric 0."""


BLANK = _Blank()


class _ExcelError(Exception):
    def __init__(self, code: str = "#VALUE!") -> None:
        super().__init__(code)
        self.code = code


def _col_to_index(col: str) -> int:
    idx = 0
    for ch in col.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx


def _index_to_col(idx: int) -> str:
    chars: List[str] = []
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        chars.append(chr(ord("A") + rem))
    return "".join(reversed(chars))


def _split_cell_ref(ref: str) -> Tuple[int, int]:
    cleaned = ref.replace("$", "").strip().upper()
    m = re.fullmatch(r"([A-Z]+)([0-9]+)", cleaned)
    if m is None:
        raise ValueError(f"invalid cell ref: {ref!r}")
    return _col_to_index(m.group(1)), int(m.group(2))


def _expand_range(start_ref: str, end_ref: str) -> List[str]:
    c1, r1 = _split_cell_ref(start_ref)
    c2, r2 = _split_cell_ref(end_ref)
    if c1 > c2:
        c1, c2 = c2, c1
    if r1 > r2:
        r1, r2 = r2, r1
    return [f"{_index_to_col(c)}{r}" for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


@dataclass
class _SheetData:
    name: str
    formulas: Dict[str, str]
    values: Dict[str, Any]


def extract_workbook_formulas(xlsx_path: Union[str, Path]) -> Dict[str, Dict[str, str]]:
    """Return ``{sheet_name: {cell_ref: formula_text}}`` for every sheet."""
    with zipfile.ZipFile(xlsx_path) as zf:
        book = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        targets = {x.attrib["Id"]: x.attrib["Target"] for x in rels}
        out: Dict[str, Dict[str, str]] = {}
        for sh in book.findall(".//x:sheet", NS):
            rid = sh.attrib[f"{{{REL_NS}}}id"]
            target = targets[rid]
            target = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
            root = ET.fromstring(zf.read(target))
            out[sh.attrib["name"]] = {
                c.attrib["r"]: (c.find("x:f", NS).text or "")
                for c in root.findall(".//x:c", NS)
                if c.find("x:f", NS) is not None
            }
        return out


def _read_shared_strings(zf: zipfile.ZipFile) -> List[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    ss = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    return [
        "".join(t.text or "" for t in si.findall(".//x:t", NS))
        for si in ss.findall(".//x:si", NS)
    ]


def _parse_cell_value(cell: ET.Element, shared_strings: Sequence[str]) -> Any:
    ctype = cell.attrib.get("t", "n")
    v_el = cell.find("x:v", NS)
    is_el = cell.find("x:is", NS)
    if ctype == "inlineStr" and is_el is not None:
        return "".join(t.text or "" for t in is_el.findall(".//x:t", NS))
    if v_el is None or v_el.text is None or v_el.text == "":
        return BLANK
    raw = v_el.text
    if ctype == "s":
        return shared_strings[int(raw)]
    if ctype in ("str", "e"):
        return raw
    if ctype == "b":
        return raw == "1"
    # Numeric
    try:
        iv = int(raw)
        return iv
    except ValueError:
        return float(raw)


def _load_sheets(xlsx_path: Union[str, Path]) -> Dict[str, _SheetData]:
    sheets: Dict[str, _SheetData] = {}
    with zipfile.ZipFile(xlsx_path) as zf:
        shared_strings = _read_shared_strings(zf)
        book = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        targets = {x.attrib["Id"]: x.attrib["Target"] for x in rels}
        for sh in book.findall(".//x:sheet", NS):
            name = sh.attrib["name"]
            rid = sh.attrib[f"{{{REL_NS}}}id"]
            target = targets[rid]
            target = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
            root = ET.fromstring(zf.read(target))
            formulas: Dict[str, str] = {}
            values: Dict[str, Any] = {}
            for c in root.findall(".//x:c", NS):
                ref = c.attrib["r"].upper()
                f_el = c.find("x:f", NS)
                if f_el is not None and f_el.text is not None:
                    formulas[ref] = f_el.text
                values[ref] = _parse_cell_value(c, shared_strings)
            sheets[name] = _SheetData(name=name, formulas=formulas, values=values)
    return sheets


# ---------------------------------------------------------------------------
# Pure-Python Excel Formula Lexer / Recursive-Descent Evaluator
# ---------------------------------------------------------------------------


_TOKEN_RE = re.compile(
    r"\s*(?:"
    r"(?P<STRING>\"(?:[^\"]|\"\")*\")"
    r"|(?P<QUOTED_REF>'(?:[^']|'')+'!\$?[A-Z]+\$?[0-9]+(?::\$?[A-Z]+\$?[0-9]+)?)"
    r"|(?P<PLAIN_REF>[A-Za-z_][A-Za-z0-9_.]*!\$?[A-Z]+\$?[0-9]+(?::\$?[A-Z]+\$?[0-9]+)?)"
    r"|(?P<RANGE>\$?[A-Z]+\$?[0-9]+:\$?[A-Z]+\$?[0-9]+)"
    r"|(?P<CELL>\$?[A-Z]+\$?[0-9]+(?![A-Za-z0-9_(]))"
    r"|(?P<NUMBER>[0-9]+(?:\.[0-9]+)?)"
    r"|(?P<IDENT>[A-Za-z_][A-Za-z0-9_.]*)"
    r"|(?P<OP><>|<=|>=|[+\-*/=<>(),])"
    r")"
)


def _tokenize_formula(formula: str) -> List[Tuple[str, str]]:
    text = formula.lstrip()
    if text.startswith("="):
        text = text[1:]
    pos = 0
    tokens: List[Tuple[str, str]] = []
    while pos < len(text):
        m = _TOKEN_RE.match(text, pos)
        if m is None:
            raise ValueError(f"unexpected formula token near {text[pos:]!r}")
        pos = m.end()
        kind = m.lastgroup
        if kind is None:
            continue
        tokens.append((kind, m.group(kind)))
    return tokens


class _FormulaEvaluator:
    """Deterministic recursive-descent evaluator for Excel R05 formulas."""

    def __init__(self, sheets: Mapping[str, _SheetData]) -> None:
        self.sheets = sheets
        self.cache: Dict[Tuple[str, str], Any] = {}
        self._visiting: set[Tuple[str, str]] = set()

    def eval_cell(self, sheet_name: str, cell_ref: str) -> Any:
        key = (sheet_name, cell_ref.replace("$", "").upper())
        if key in self.cache:
            return self.cache[key]
        if key in self._visiting:
            raise ValueError(f"circular formula reference at {key}")
        sheet = self.sheets[sheet_name]
        ref = key[1]
        if ref not in sheet.formulas:
            val = sheet.values.get(ref, BLANK)
            self.cache[key] = val
            return val
        self._visiting.add(key)
        try:
            tokens = _tokenize_formula(sheet.formulas[ref])
            val = self._eval_tokens(sheet_name, tokens)
            self.cache[key] = val
            return val
        except _ExcelError as err:
            self.cache[key] = err.code
            return err.code
        finally:
            self._visiting.discard(key)

    def _resolve_range(self, current_sheet: str, ref_token: str) -> List[Any]:
        if "!" in ref_token:
            sh_part, rng_part = ref_token.split("!", 1)
            target_sheet = (
                sh_part[1:-1].replace("''", "'") if sh_part.startswith("'") else sh_part
            )
        else:
            target_sheet = current_sheet
            rng_part = ref_token
        if ":" in rng_part:
            start_ref, end_ref = rng_part.split(":", 1)
            return [self.eval_cell(target_sheet, r) for r in _expand_range(start_ref, end_ref)]
        return [self.eval_cell(target_sheet, rng_part)]

    def _to_number(self, val: Any) -> Union[int, float]:
        if isinstance(val, _Blank):
            return 0
        if isinstance(val, bool):
            return int(val)
        if type(val) in (int, float):
            return val
        if isinstance(val, str) and val.startswith("#"):
            raise _ExcelError(val)
        raise _ExcelError("#VALUE!")

    def _to_bool(self, val: Any) -> bool:
        if isinstance(val, _Blank):
            return False
        if isinstance(val, bool):
            return val
        if type(val) in (int, float):
            return val != 0
        if isinstance(val, str) and val.startswith("#"):
            raise _ExcelError(val)
        raise _ExcelError("#VALUE!")

    def _eval_tokens(self, sheet_name: str, tokens: List[Tuple[str, str]]) -> Any:
        pos = 0

        def peek() -> Optional[Tuple[str, str]]:
            return tokens[pos] if pos < len(tokens) else None

        def consume() -> Tuple[str, str]:
            nonlocal pos
            tok = tokens[pos]
            pos += 1
            return tok

        def parse_cmp() -> Any:
            left = parse_add()
            while (nxt := peek()) is not None and nxt[0] == "OP" and nxt[1] in (
                "=",
                "<>",
                "<",
                "<=",
                ">",
                ">=",
            ):
                op = consume()[1]
                right = parse_add()
                lv = 0 if isinstance(left, _Blank) else left
                rv = 0 if isinstance(right, _Blank) else right
                if isinstance(lv, str) and lv.startswith("#"):
                    raise _ExcelError(lv)
                if isinstance(rv, str) and rv.startswith("#"):
                    raise _ExcelError(rv)
                if op == "=":
                    left = (type(lv) is bool and type(rv) is bool and lv == rv) or (
                        type(lv) is not bool
                        and type(rv) is not bool
                        and lv == rv
                    )
                elif op == "<>":
                    left = not (
                        (type(lv) is bool and type(rv) is bool and lv == rv)
                        or (
                            type(lv) is not bool
                            and type(rv) is not bool
                            and lv == rv
                        )
                    )
                else:
                    ln = self._to_number(lv)
                    rn = self._to_number(rv)
                    if op == "<":
                        left = ln < rn
                    elif op == "<=":
                        left = ln <= rn
                    elif op == ">":
                        left = ln > rn
                    else:
                        left = ln >= rn
            return left

        def parse_add() -> Any:
            left = parse_mul()
            while (nxt := peek()) is not None and nxt[0] == "OP" and nxt[1] in ("+", "-"):
                op = consume()[1]
                right = parse_mul()
                ln = self._to_number(left)
                rn = self._to_number(right)
                left = ln + rn if op == "+" else ln - rn
            return left

        def parse_mul() -> Any:
            left = parse_unary()
            while (nxt := peek()) is not None and nxt[0] == "OP" and nxt[1] in ("*", "/"):
                op = consume()[1]
                right = parse_unary()
                ln = self._to_number(left)
                rn = self._to_number(right)
                if op == "*":
                    left = ln * rn
                else:
                    if rn == 0:
                        raise _ExcelError("#DIV/0!")
                    res = ln / rn
                    left = int(res) if res.is_integer() else res
            return left

        def parse_unary() -> Any:
            nxt = peek()
            if nxt is not None and nxt[0] == "OP" and nxt[1] in ("+", "-"):
                op = consume()[1]
                val = parse_unary()
                num = self._to_number(val)
                return num if op == "+" else -num
            return parse_primary()

        def skip_expr() -> None:
            depth = 0
            while (nxt := peek()) is not None:
                if nxt == ("OP", "("):
                    depth += 1
                elif nxt == ("OP", ")"):
                    if depth == 0:
                        return
                    depth -= 1
                elif nxt == ("OP", ",") and depth == 0:
                    return
                consume()

        def parse_call(func_name: str) -> Any:
            nonlocal pos
            fname = func_name.upper()
            consume()  # '('

            if fname == "IF":
                cond = self._to_bool(parse_cmp())
                if peek() != ("OP", ","):
                    raise ValueError("IF missing true branch")
                consume()
                if cond:
                    val = parse_cmp()
                    if peek() == ("OP", ","):
                        consume()
                        skip_expr()
                else:
                    skip_expr()
                    if peek() != ("OP", ","):
                        val = False
                    else:
                        consume()
                        val = parse_cmp()
                if peek() != ("OP", ")"):
                    raise ValueError("IF missing closing ')'")
                consume()
                return val

            raw_args: List[Any] = []
            if peek() != ("OP", ")"):
                while True:
                    nxt = peek()
                    if nxt is not None and nxt[0] in ("RANGE", "QUOTED_REF", "PLAIN_REF"):
                        # Look ahead to ensure this is a bare range/ref argument (not part of expression)
                        saved = pos
                        tok = consume()[1]
                        after = peek()
                        if after is None or after[0] == "OP" and after[1] in (",", ")"):
                            if ":" in tok:
                                raw_args.append(self._resolve_range(sheet_name, tok))
                            else:
                                vals = self._resolve_range(sheet_name, tok)
                                raw_args.append(vals[0])
                        else:
                            pos = saved
                            raw_args.append(parse_cmp())
                    else:
                        raw_args.append(parse_cmp())
                    if peek() == ("OP", ","):
                        consume()
                        continue
                    break
            if peek() != ("OP", ")"):
                raise ValueError(f"missing ')' in {fname}")
            consume()

            if fname == "ISNUMBER":
                v = raw_args[0]
                return type(v) in (int, float)
            if fname == "ISBLANK":
                return isinstance(raw_args[0], _Blank)
            if fname == "INT":
                return math.floor(self._to_number(raw_args[0]))
            if fname == "NOT":
                return not self._to_bool(raw_args[0])
            if fname == "AND":
                items = [
                    x
                    for arg in raw_args
                    for x in (arg if isinstance(arg, list) else [arg])
                ]
                return all(self._to_bool(x) for x in items if not isinstance(x, _Blank))
            if fname == "OR":
                items = [
                    x
                    for arg in raw_args
                    for x in (arg if isinstance(arg, list) else [arg])
                ]
                return any(self._to_bool(x) for x in items if not isinstance(x, _Blank))
            if fname in ("MIN", "MAX", "SUM", "COUNT"):
                nums: List[Union[int, float]] = []
                for arg in raw_args:
                    if isinstance(arg, list):
                        for item in arg:
                            if type(item) in (int, float):
                                nums.append(item)
                    elif isinstance(arg, _Blank):
                        if fname != "COUNT":
                            nums.append(0)
                    elif type(arg) in (int, float):
                        nums.append(arg)
                    elif fname != "COUNT":
                        nums.append(self._to_number(arg))
                if fname == "COUNT":
                    return len(nums)
                if not nums:
                    return 0
                if fname == "MIN":
                    return min(nums)
                if fname == "MAX":
                    return max(nums)
                return sum(nums)
            raise ValueError(f"unsupported Excel function: {fname}")

        def parse_primary() -> Any:
            tok = consume()
            kind, val = tok
            if kind == "NUMBER":
                return int(val) if "." not in val else float(val)
            if kind == "STRING":
                return val[1:-1].replace('""', '"')
            if kind == "IDENT":
                upper = val.upper()
                if peek() == ("OP", "("):
                    return parse_call(val)
                if upper == "TRUE":
                    return True
                if upper == "FALSE":
                    return False
                raise ValueError(f"unknown identifier {val!r}")
            if kind in ("QUOTED_REF", "PLAIN_REF", "CELL"):
                return self._resolve_range(sheet_name, val)[0]
            if kind == "OP" and val == "(":
                inner = parse_cmp()
                if peek() != ("OP", ")"):
                    raise ValueError("missing ')'")
                consume()
                return inner
            raise ValueError(f"unexpected primary token {tok!r}")

        result = parse_cmp()
        if pos != len(tokens):
            raise ValueError(f"trailing formula tokens: {tokens[pos:]!r}")
        return result


# ---------------------------------------------------------------------------
# Formula Generation Helpers (R05.1: AF-02 + AF-05)
# ---------------------------------------------------------------------------


def _scenario_formulas_for_row(r: int, budget_rows: Tuple[int, int, int] = (5, 6, 7)) -> Dict[str, str]:
    b1, b2, b3 = budget_rows
    formulas = {
        f"L{r}": f"MIN(D{r},E{r})",
        f"M{r}": f"E{r}-L{r}",
        f"N{r}": f"IF(M{r}=0,MIN(MAX(0,G{r}),MAX(0,D{r}-L{r}-F{r})),0)",
        f"O{r}": f"B{r}+N{r}",
        f"P{r}": f"D{r}-L{r}-N{r}",
        f"Q{r}": f"INT(O{r}/H{r})",
        f"R{r}": f"MIN(I{r},MAX(0,Q{r}-C{r}))",
        f"S{r}": f"C{r}+R{r}",
        f"T{r}": f"Q{r}-S{r}",
        f"U{r}": f"K{r}+INT(R{r}*J{r}/10000)",
        f"V{r}": f"IF('R05 UPS budgets'!$H${b1}<=U{r},'R05 UPS budgets'!$H${b1},0)",
        f"W{r}": f"IF('R05 UPS budgets'!$H${b2}<=U{r}-V{r},'R05 UPS budgets'!$H${b2},0)",
        f"X{r}": f"IF('R05 UPS budgets'!$H${b3}<=U{r}-V{r}-W{r},'R05 UPS budgets'!$H${b3},0)",
        f"Y{r}": f"SUM(V{r}:X{r})",
        f"Z{r}": f"U{r}-Y{r}",
        f"AA{r}": f"IF(V{r}>0,1,0)+IF(W{r}>0,1,0)+IF(X{r}>0,1,0)",
        f"AB{r}": f"B{r}+D{r}-L{r}-O{r}-P{r}",
        f"AC{r}": f"S{r}-(C{r}-K{r})-(R{r}-(U{r}-K{r}))-Y{r}-Z{r}",
    }
    # R05-AF-02: strict integer & non-blank admission over B..K and budget inputs B5:G7
    int_guards: List[str] = []
    for col in ("B", "C", "D", "E", "F", "G", "H", "I", "J", "K"):
        cell = f"{col}{r}"
        int_guards.append(f"ISNUMBER({cell})")
        int_guards.append(f"IF(ISNUMBER({cell}),INT({cell})={cell},FALSE)")
    for br in budget_rows:
        for bc in ("B", "C", "D", "E", "F", "G"):
            bcell = f"'R05 UPS budgets'!${bc}${br}"
            int_guards.append(f"ISNUMBER({bcell})")
            int_guards.append(f"IF(ISNUMBER({bcell}),INT({bcell})={bcell},FALSE)")
    domain_guards = [
        f"MIN(B{r}:K{r})>=0",
        f"H{r}>0",
        f"J{r}<=10000",
        f"K{r}<=C{r}",
        f"C{r}*H{r}<=B{r}",
        f"AB{r}=0",
        f"AC{r}=0",
        f"T{r}>=0",
        f"Z{r}>=0",
        "MIN('R05 UPS budgets'!$B$5:$D$7)>=0",
        "MIN('R05 UPS budgets'!$E$5:$E$7)>0",
        "MIN('R05 UPS budgets'!$F$5:$G$7)>=0",
        "MIN('R05 UPS budgets'!$H$5:$H$7)>0",
    ]
    admit_args = ",".join(int_guards + domain_guards)
    formulas[f"AD{r}"] = f'IF(AND({admit_args}),"PASS","HOLD")'
    return formulas


def _make_cell(
    ref: str,
    val: Any,
    *,
    style: Optional[str] = None,
    formula: Optional[str] = None,
) -> ET.Element:
    c = ET.Element(f"{{{MAIN_NS}}}c", {"r": ref})
    if style is not None:
        c.attrib["s"] = style
    if formula is not None:
        f_el = ET.SubElement(c, f"{{{MAIN_NS}}}f")
        f_el.text = formula
    if isinstance(val, _Blank) or val is None:
        return c
    if isinstance(val, bool):
        c.attrib["t"] = "b"
        v_el = ET.SubElement(c, f"{{{MAIN_NS}}}v")
        v_el.text = "1" if val else "0"
    elif type(val) in (int, float):
        c.attrib["t"] = "n"
        v_el = ET.SubElement(c, f"{{{MAIN_NS}}}v")
        v_el.text = str(val)
    else:
        c.attrib["t"] = "str"
        v_el = ET.SubElement(c, f"{{{MAIN_NS}}}v")
        v_el.text = str(val)
    return c


def _build_budgets_sheet_xml(
    budgets: Sequence[Budget],
    *,
    template_root: Optional[ET.Element] = None,
) -> bytes:
    ET.register_namespace("", MAIN_NS)
    ET.register_namespace("r", REL_NS)
    if template_root is not None:
        root = ET.fromstring(ET.tostring(template_root, encoding="utf-8"))
        # Preserve styles and sheet metadata while ensuring exact synced cells
        style_title = "61"
        style_hdr = "66"
        style_out = "70"
        style_inp = "72"
        style_note = "58"
    else:
        root = ET.Element(f"{{{MAIN_NS}}}worksheet")
        ET.SubElement(root, f"{{{MAIN_NS}}}sheetData")
        style_title = style_hdr = style_out = style_inp = style_note = None

    sheet_data = root.find(f"{{{MAIN_NS}}}sheetData")
    assert sheet_data is not None
    for row in list(sheet_data):
        sheet_data.remove(row)

    # Row 1: Title A1:H1
    r1 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "1"})
    r1.append(_make_cell("A1", "R05.1 | Stage-specific UPS budget requests", style=style_title))
    for col in ("B", "C", "D", "E", "F", "G", "H"):
        r1.append(_make_cell(f"{col}1", BLANK, style=style_title))

    # Row 2: Subtitle
    r2 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "2"})
    r2.append(
        _make_cell(
            "A2",
            "Illustrative projects in a fixed review order. No universal launch grant. All amounts whole UPS in this fixture.",
        )
    )

    # Row 4: Headers
    r4 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "4"})
    for idx, hdr in enumerate(BUDGET_HEADERS, 1):
        r4.append(_make_cell(f"{_index_to_col(idx)}4", hdr, style=style_hdr))

    # Rows 5..4+len(budgets)
    for b_idx, b in enumerate(budgets, 5):
        row_el = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": str(b_idx)})
        row_el.append(_make_cell(f"A{b_idx}", b.id, style=style_out))
        vals = (
            b.development,
            b.compute_per_period,
            b.service_per_period,
            b.periods,
            b.compliance,
            b.contingency,
        )
        for c_idx, val in enumerate(vals, 2):
            row_el.append(_make_cell(f"{_index_to_col(c_idx)}{b_idx}", val, style=style_inp))
        req_val: Any
        try:
            req_val = b.required
        except Exception:
            req_val = 0
        row_el.append(
            _make_cell(
                f"H{b_idx}",
                req_val,
                style=style_out,
                formula=f"B{b_idx}+(C{b_idx}+D{b_idx})*E{b_idx}+F{b_idx}+G{b_idx}",
            )
        )

    # Footer policy note at row 9
    r9 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "9"})
    r9.append(
        _make_cell(
            "A9",
            "Policy: allocate only approved plans from existing UPS; frozen commitments are not a second asset.",
            style=style_note,
        )
    )
    for col in ("B", "C", "D", "E", "F", "G", "H"):
        r9.append(_make_cell(f"{col}9", BLANK, style=style_note))

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _build_scenarios_sheet_xml(
    scenarios: Sequence[Tuple[Any, ...]],
    budgets: Sequence[Budget],
    *,
    template_root: Optional[ET.Element] = None,
) -> bytes:
    ET.register_namespace("", MAIN_NS)
    ET.register_namespace("r", REL_NS)
    if template_root is not None:
        root = ET.fromstring(ET.tostring(template_root, encoding="utf-8"))
        style_title = "61"
        style_hdr = "66"
        style_out = "70"
        style_inp = "72"
    else:
        root = ET.Element(f"{{{MAIN_NS}}}worksheet")
        ET.SubElement(root, f"{{{MAIN_NS}}}sheetData")
        style_title = style_hdr = style_out = style_inp = None

    # Update sheetDimension ref if present
    dim = root.find(f"{{{MAIN_NS}}}dimension")
    last_row = 5 + len(scenarios)
    if dim is not None:
        dim.attrib["ref"] = f"A1:AD{last_row}"

    # Ensure full A1:AD3 merges (AF-02)
    mc = root.find(f"{{{MAIN_NS}}}mergeCells")
    if mc is None:
        mc = ET.Element(f"{{{MAIN_NS}}}mergeCells")
        sheet_data_idx = list(root).index(root.find(f"{{{MAIN_NS}}}sheetData"))  # type: ignore[arg-type]
        root.insert(sheet_data_idx + 1, mc)
    for child in list(mc):
        mc.remove(child)
    mc.attrib["count"] = "3"
    for rnum in (1, 2, 3):
        ET.SubElement(mc, f"{{{MAIN_NS}}}mergeCell", {"ref": f"A{rnum}:AD{rnum}"})

    # Update conditionalFormatting sqref to AD6:AD{last_row}
    for cf in root.findall(f"{{{MAIN_NS}}}conditionalFormatting"):
        cf.attrib["sqref"] = f"AD6:AD{last_row}"
        for f_el in cf.findall(f"{{{MAIN_NS}}}formula"):
            f_el.text = 'AD6="HOLD"'

    # Ensure column AD width if cols element present
    cols_el = root.find(f"{{{MAIN_NS}}}cols")
    if cols_el is not None:
        # Remove previous col definitions >= 29 and ensure AD covered cleanly
        existing_max = max((int(c.attrib.get("max", "0")) for c in cols_el), default=0)
        if existing_max < 30:
            ET.SubElement(
                cols_el,
                f"{{{MAIN_NS}}}col",
                {"min": "11", "max": "30", "width": "16", "customWidth": "1"},
            )

    sheet_data = root.find(f"{{{MAIN_NS}}}sheetData")
    assert sheet_data is not None
    for row in list(sheet_data):
        sheet_data.remove(row)

    # Rows 1..3 banner
    r1 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "1"})
    r1.append(_make_cell("A1", "R05.1 | Bitcoin-constrained UPS economy — offline policy experiments", style=style_title))
    for idx in range(2, 31):
        r1.append(_make_cell(f"{_index_to_col(idx)}1", BLANK, style=style_title))

    r2 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "2"})
    r2.append(
        _make_cell(
            "A2",
            "All internal budgets are UPS; BTC is counted in satoshis. No USD conversion in internal allocation. The rate is a scenario, not a peg.",
        )
    )
    r3 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "3"})
    r3.append(
        _make_cell(
            "A3",
            "Only earned, settled BTC is modeled here; restricted, refundable and financing receipts are excluded. Separate event ledger tests cover those accounts.",
        )
    )

    # Row 5: headers A5:AD5
    r5 = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": "5"})
    for idx, hdr in enumerate(SCENARIO_HEADERS, 1):
        r5.append(_make_cell(f"{_index_to_col(idx)}5", hdr, style=style_hdr))

    # Build temporary SheetData map to evaluate exact cached values synchronously
    budgets_sheet_xml = _build_budgets_sheet_xml(budgets)
    b_root = ET.fromstring(budgets_sheet_xml)
    b_formulas: Dict[str, str] = {}
    b_values: Dict[str, Any] = {}
    for c in b_root.findall(f".//{{{MAIN_NS}}}c"):
        ref = c.attrib["r"].upper()
        f_el = c.find(f"{{{MAIN_NS}}}f")
        if f_el is not None and f_el.text is not None:
            b_formulas[ref] = f_el.text
        b_values[ref] = _parse_cell_value(c, [])

    s_formulas: Dict[str, str] = {}
    s_values: Dict[str, Any] = {}
    row_inputs: Dict[int, Tuple[Any, ...]] = {}
    for row_num, sc in enumerate(scenarios, 6):
        row_inputs[row_num] = sc
        for c_idx, val in enumerate(sc, 1):
            s_values[f"{_index_to_col(c_idx)}{row_num}"] = BLANK if val is None else val
        rf = _scenario_formulas_for_row(row_num)
        s_formulas.update(rf)

    evaluator = _FormulaEvaluator(
        {
            "R05 UPS budgets": _SheetData("R05 UPS budgets", b_formulas, b_values),
            "R05 UPS scenarios": _SheetData("R05 UPS scenarios", s_formulas, s_values),
        }
    )

    for row_num, sc in enumerate(scenarios, 6):
        row_el = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": str(row_num)})
        row_el.append(_make_cell(f"A{row_num}", sc[0], style=style_out))
        for c_idx, val in enumerate(sc[1:], 2):
            row_el.append(
                _make_cell(
                    f"{_index_to_col(c_idx)}{row_num}",
                    BLANK if val is None else val,
                    style=style_inp,
                )
            )
        rf = _scenario_formulas_for_row(row_num)
        for c_idx in range(12, 31):
            ref = f"{_index_to_col(c_idx)}{row_num}"
            cached = evaluator.eval_cell("R05 UPS scenarios", ref)
            row_el.append(_make_cell(ref, cached, style=style_out, formula=rf[ref]))

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def upgrade_r05_workbook(
    orig_xlsx_path: Union[str, Path],
    candidate_xlsx_path: Union[str, Path],
    out_xlsx_path: Union[str, Path],
    *,
    scenarios: Sequence[Tuple[Any, ...]] = DEFAULT_R05_SCENARIOS,
    budgets: Sequence[Budget] = DEFAULT_R05_BUDGETS,
) -> WorkbookParityReport:
    """Emit an upgraded R05.1 workbook preserving all 5 original sheets/64 formulas.

    Reads ``orig_xlsx_path`` to verify its canonical SHA-256 and extract all
    64 original formulas verbatim, takes styling/structure from
    ``candidate_xlsx_path``, upgrades ``R05 UPS scenarios`` and
    ``R05 UPS budgets`` with ``R05-AF-02`` & ``R05-AF-05`` fixes, writes
    ``out_xlsx_path``, and verifies full formula-to-Python parity on the emitted
    archive.
    """
    orig_path = Path(orig_xlsx_path)
    cand_path = Path(candidate_xlsx_path)
    out_path = Path(out_xlsx_path)
    orig_sha = hashlib.sha256(orig_path.read_bytes()).hexdigest()
    if orig_sha != CANONICAL_ORIG_WORKBOOK_SHA256:
        raise ValueError(
            f"canonical original workbook SHA mismatch: {orig_sha} != {CANONICAL_ORIG_WORKBOOK_SHA256}"
        )
    orig_formulas = extract_workbook_formulas(orig_path)

    with zipfile.ZipFile(cand_path, "r") as z_in:
        entries = {name: z_in.read(name) for name in z_in.namelist()}
        book = ET.fromstring(entries["xl/workbook.xml"])
        rels = ET.fromstring(entries["xl/_rels/workbook.xml.rels"])
        targets = {x.attrib["Id"]: x.attrib["Target"] for x in rels}

        scen_target: Optional[str] = None
        budg_target: Optional[str] = None
        for sh in book.findall(".//x:sheet", NS):
            name = sh.attrib["name"]
            rid = sh.attrib[f"{{{REL_NS}}}id"]
            t = targets[rid]
            t = t.lstrip("/") if t.startswith("/") else f"xl/{t}"
            if name == "R05 UPS scenarios":
                scen_target = t
            elif name == "R05 UPS budgets":
                budg_target = t
        if scen_target is None or budg_target is None:
            raise ValueError("candidate workbook missing R05 sheets")

        scen_template = ET.fromstring(entries[scen_target])
        budg_template = ET.fromstring(entries[budg_target])
        entries[budg_target] = _build_budgets_sheet_xml(budgets, template_root=budg_template)
        entries[scen_target] = _build_scenarios_sheet_xml(
            scenarios, budgets, template_root=scen_template
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as z_out:
        for name, data in entries.items():
            z_out.writestr(name, data)

    return verify_r05_workbook_parity(
        out_path,
        expected_orig_formulas=orig_formulas,
    )


def build_synthetic_r05_workbook(
    out_xlsx_path: Union[str, Path],
    *,
    scenarios: Sequence[Tuple[Any, ...]] = DEFAULT_R05_SCENARIOS,
    budgets: Sequence[Budget] = DEFAULT_R05_BUDGETS,
) -> Path:
    """Build a minimal self-contained R05.1 OOXML workbook for CI tests."""
    out_path = Path(out_xlsx_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<Types xmlns="{CT_NS}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '<Override PartName="/xl/worksheets/sheet2.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    ).encode("utf-8")

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    ).encode("utf-8")

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<workbook xmlns="{MAIN_NS}" xmlns:r="{REL_NS}">'
        "<sheets>"
        '<sheet name="R05 UPS scenarios" sheetId="1" r:id="rId1"/>'
        '<sheet name="R05 UPS budgets" sheetId="2" r:id="rId2"/>'
        "</sheets>"
        "</workbook>"
    ).encode("utf-8")

    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet2.xml"/>'
        "</Relationships>"
    ).encode("utf-8")

    sheet1_xml = _build_scenarios_sheet_xml(scenarios, budgets)
    sheet2_xml = _build_budgets_sheet_xml(budgets)

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", sheet1_xml)
        zf.writestr("xl/worksheets/sheet2.xml", sheet2_xml)
    return out_path


def mutate_workbook_cell(
    src_xlsx: Union[str, Path],
    out_xlsx: Union[str, Path],
    sheet_name: str,
    cell_ref: str,
    value: Any,
) -> Path:
    """Copy ``src_xlsx`` to ``out_xlsx`` and mutate a single input cell."""
    target_ref = cell_ref.replace("$", "").upper()
    with zipfile.ZipFile(src_xlsx, "r") as z_in:
        entries = {name: z_in.read(name) for name in z_in.namelist()}
        book = ET.fromstring(entries["xl/workbook.xml"])
        rels = ET.fromstring(entries["xl/_rels/workbook.xml.rels"])
        targets = {x.attrib["Id"]: x.attrib["Target"] for x in rels}
        sheet_path: Optional[str] = None
        for sh in book.findall(".//x:sheet", NS):
            if sh.attrib["name"] == sheet_name:
                t = targets[sh.attrib[f"{{{REL_NS}}}id"]]
                sheet_path = t.lstrip("/") if t.startswith("/") else f"xl/{t}"
                break
        if sheet_path is None:
            raise KeyError(f"sheet not found: {sheet_name!r}")

        ET.register_namespace("", MAIN_NS)
        ET.register_namespace("r", REL_NS)
        root = ET.fromstring(entries[sheet_path])
        replaced = False
        for c in root.findall(".//x:c", NS):
            if c.attrib.get("r", "").upper() == target_ref:
                style = c.attrib.get("s")
                c.attrib.clear()
                c.attrib["r"] = target_ref
                if style is not None:
                    c.attrib["s"] = style
                for child in list(c):
                    c.remove(child)
                if value is None or isinstance(value, _Blank):
                    pass
                elif isinstance(value, bool):
                    c.attrib["t"] = "b"
                    v_el = ET.SubElement(c, f"{{{MAIN_NS}}}v")
                    v_el.text = "1" if value else "0"
                elif type(value) in (int, float):
                    c.attrib["t"] = "n"
                    v_el = ET.SubElement(c, f"{{{MAIN_NS}}}v")
                    v_el.text = str(value)
                else:
                    c.attrib["t"] = "str"
                    v_el = ET.SubElement(c, f"{{{MAIN_NS}}}v")
                    v_el.text = str(value)
                replaced = True
                break
        if not replaced:
            raise KeyError(f"cell {target_ref!r} not found in {sheet_name!r}")
        entries[sheet_path] = ET.tostring(root, encoding="utf-8", xml_declaration=True)

    out_path = Path(out_xlsx)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as z_out:
        for name, data in entries.items():
            z_out.writestr(name, data)
    return out_path


def _raw_to_python_input(val: Any) -> Any:
    if isinstance(val, _Blank):
        return None
    return val


def verify_r05_workbook_parity(
    xlsx_path: Union[str, Path],
    *,
    expected_orig_formulas: Optional[Mapping[str, Mapping[str, str]]] = None,
) -> WorkbookParityReport:
    """Evaluate OOXML formulas independently and assert parity with Python R05.1."""
    path = Path(xlsx_path)
    wb_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    sheets = _load_sheets(path)
    evaluator = _FormulaEvaluator(sheets)
    errors: List[str] = []

    orig_formula_count = 0
    orig_preserved = True
    if expected_orig_formulas is not None:
        orig_formula_count = sum(len(v) for v in expected_orig_formulas.values())
        actual_formulas = extract_workbook_formulas(path)
        for sh_name, fdict in expected_orig_formulas.items():
            if actual_formulas.get(sh_name) != dict(fdict):
                orig_preserved = False
                errors.append(f"original formulas altered on sheet {sh_name!r}")

    if "R05 UPS budgets" not in sheets or "R05 UPS scenarios" not in sheets:
        errors.append("missing R05 UPS budgets or R05 UPS scenarios sheet")
        return WorkbookParityReport(
            workbook_sha256=wb_sha,
            original_formula_count=orig_formula_count,
            original_formulas_preserved=orig_preserved,
            scenarios_checked=0,
            pass_scenarios=0,
            hold_scenarios=0,
            numeric_cells_verified=0,
            admission_cells_verified=0,
            budget_cells_verified=0,
            errors=tuple(errors),
        )

    b_sheet = sheets["R05 UPS budgets"]
    budgets: List[Budget] = []
    budget_cells_verified = 0
    budgets_valid_for_python = True
    for br in (5, 6, 7):
        bid = _raw_to_python_input(b_sheet.values.get(f"A{br}", BLANK))
        dev = _raw_to_python_input(b_sheet.values.get(f"B{br}", BLANK))
        comp = _raw_to_python_input(b_sheet.values.get(f"C{br}", BLANK))
        serv = _raw_to_python_input(b_sheet.values.get(f"D{br}", BLANK))
        per = _raw_to_python_input(b_sheet.values.get(f"E{br}", BLANK))
        cmpl = _raw_to_python_input(b_sheet.values.get(f"F{br}", BLANK))
        cont = _raw_to_python_input(b_sheet.values.get(f"G{br}", BLANK))
        excel_req = evaluator.eval_cell("R05 UPS budgets", f"H{br}")
        try:
            b_obj = Budget(bid, dev, comp, serv, per, cmpl, cont)
            py_req = b_obj.required
            budgets.append(b_obj)
            if excel_req != py_req:
                errors.append(f"budget row {br}: excel={excel_req!r} != python={py_req!r}")
            else:
                budget_cells_verified += 1
        except Exception:
            budgets_valid_for_python = False
            # Pass raw surrogate via Budget only to let admit_scenario_inputs return HOLD
            budgets.append(Budget(str(bid or "INVALID"), dev, comp, serv, per, cmpl, cont))  # type: ignore[arg-type]
            budget_cells_verified += 1

    s_sheet = sheets["R05 UPS scenarios"]
    scenario_rows = sorted(
        {
            int(ref[2:])
            for ref in s_sheet.formulas
            if ref.startswith("AD") and ref[2:].isdigit()
        }
    )

    scenarios_checked = 0
    pass_scenarios = 0
    hold_scenarios = 0
    numeric_cells_verified = 0
    admission_cells_verified = 0

    for rnum in scenario_rows:
        scenarios_checked += 1
        args = [
            _raw_to_python_input(s_sheet.values.get(f"{col}{rnum}", BLANK))
            for col in ("B", "C", "D", "E", "F", "G", "H", "I", "J")
        ]
        opening_pool = _raw_to_python_input(s_sheet.values.get(f"K{rnum}", BLANK))
        excel_admit = evaluator.eval_cell("R05 UPS scenarios", f"AD{rnum}")
        py_admit = admit_scenario_inputs(
            *args,
            budgets=budgets,
            opening_launch_pool_ups=opening_pool,
        )
        if not budgets_valid_for_python and py_admit.admitted:
            errors.append(f"row {rnum}: invalid budget unexpectedly admitted in Python")

        if excel_admit != py_admit.status:
            errors.append(
                f"row {rnum}: excel admission={excel_admit!r} != python={py_admit.status!r} ({py_admit.reason})"
            )
        else:
            admission_cells_verified += 1

        if py_admit.admitted and excel_admit == "PASS":
            pass_scenarios += 1
            py_out = model_case(
                *args,
                budgets=budgets,
                opening_launch_pool_ups=opening_pool,
            )
            funded_map = dict(py_out["funding"])
            expected_row = [
                py_out["paid"],
                py_out["unpaid"],
                py_out["sweep"],
                py_out["reserve"],
                py_out["operating_retained"],
                py_out["cap"],
                py_out["mint"],
                py_out["supply"],
                py_out["headroom"],
                py_out["pool"],
                funded_map.get(budgets[0].id, 0),
                funded_map.get(budgets[1].id, 0),
                funded_map.get(budgets[2].id, 0),
                py_out["committed"],
                py_out["carry"],
                py_out["funded"],
                py_out["sat_delta"],
                py_out["ups_delta"],
            ]
            for offset, py_val in enumerate(expected_row):
                col = _index_to_col(12 + offset)
                ref = f"{col}{rnum}"
                ex_val = evaluator.eval_cell("R05 UPS scenarios", ref)
                if ex_val != py_val:
                    errors.append(
                        f"cell {ref}: excel={ex_val!r} != python={py_val!r}"
                    )
                else:
                    numeric_cells_verified += 1
        else:
            hold_scenarios += 1

    return WorkbookParityReport(
        workbook_sha256=wb_sha,
        original_formula_count=orig_formula_count,
        original_formulas_preserved=orig_preserved,
        scenarios_checked=scenarios_checked,
        pass_scenarios=pass_scenarios,
        hold_scenarios=hold_scenarios,
        numeric_cells_verified=numeric_cells_verified,
        admission_cells_verified=admission_cells_verified,
        budget_cells_verified=budget_cells_verified,
        errors=tuple(errors),
    )


__all__ = [
    "BUDGET_HEADERS",
    "DEFAULT_R05_BUDGETS",
    "DEFAULT_R05_SCENARIOS",
    "OUTPUT_KEYS",
    "SCENARIO_HEADERS",
    "WorkbookParityReport",
    "build_synthetic_r05_workbook",
    "extract_workbook_formulas",
    "mutate_workbook_cell",
    "upgrade_r05_workbook",
    "verify_r05_workbook_parity",
]
