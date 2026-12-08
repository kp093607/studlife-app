"""
Safe spreadsheet formula parser & evaluator.
Never uses eval() or exec(). Supports SUM, AVERAGE, COUNT, MIN, MAX,
basic arithmetic (+, -, *, /), parentheses, cell refs (A1), and ranges (A1:B4).
"""
import re

CELL_REF_RE = re.compile(r"^([A-Z]{1,3})(\d{1,5})$")


class FormulaError(Exception):
    pass


def col_letters_to_index(letters: str) -> int:
    idx = 0
    for ch in letters.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def index_to_col_letters(idx: int) -> str:
    res = []
    idx += 1
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res.append(chr(ord("A") + rem))
    return "".join(reversed(res))


def parse_cell_ref(ref: str) -> tuple[int, int]:
    m = CELL_REF_RE.match(ref.strip().upper())
    if not m:
        raise FormulaError(f"#REF! Invalid cell '{ref}'")
    col = col_letters_to_index(m.group(1))
    row = int(m.group(2)) - 1
    if row < 0:
        raise FormulaError(f"#REF! Invalid row '{ref}'")
    return row, col


def expand_range(start_ref: str, end_ref: str) -> list[str]:
    r1, c1 = parse_cell_ref(start_ref)
    r2, c2 = parse_cell_ref(end_ref)
    r_min, r_max = min(r1, r2), max(r1, r2)
    c_min, c_max = min(c1, c2), max(c1, c2)
    if (r_max - r_min + 1) * (c_max - c_min + 1) > 10000:
        raise FormulaError("#ERR! Range exceeds 10,000 cells")
    refs = []
    for r in range(r_min, r_max + 1):
        for c in range(c_min, c_max + 1):
            refs.append(f"{index_to_col_letters(c)}{r + 1}")
    return refs


def _tokenize(expr: str) -> list[tuple[str, str]]:
    tokens = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "+-*/(),:":
            tokens.append((ch, ch))
            i += 1
            continue
        if ch.isdigit() or ch == ".":
            j = i
            while j < n and (expr[j].isdigit() or expr[j] == "."):
                j += 1
            tokens.append(("NUM", expr[i:j]))
            i = j
            continue
        if ch.isalpha():
            j = i
            while j < n and (expr[j].isalnum()):
                j += 1
            tokens.append(("IDENT", expr[i:j].upper()))
            i = j
            continue
        raise FormulaError(f"#SYNTAX! Unexpected character '{ch}'")
    return tokens


class _Parser:
    def __init__(self, tokens, resolver):
        self.tokens = tokens
        self.pos = 0
        self.resolver = resolver

    def peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consume(self, expected=None):
        tok = self.peek()
        if not tok:
            raise FormulaError("#SYNTAX! Unexpected end of formula")
        if expected and tok[0] != expected:
            raise FormulaError(f"#SYNTAX! Expected '{expected}', got '{tok[1]}'")
        self.pos += 1
        return tok

    def parse(self):
        val = self.expr()
        if self.peek() is not None:
            raise FormulaError(f"#SYNTAX! Unexpected token '{self.peek()[1]}'")
        return val

    def expr(self):
        left = self.term()
        while self.peek() and self.peek()[0] in ("+", "-"):
            op = self.consume()[0]
            right = self.term()
            left = left + right if op == "+" else left - right
        return left

    def term(self):
        left = self.factor()
        while self.peek() and self.peek()[0] in ("*", "/"):
            op = self.consume()[0]
            right = self.factor()
            if op == "*":
                left = left * right
            else:
                if right == 0:
                    raise FormulaError("#DIV/0!")
                left = left / right
        return left

    def factor(self):
        tok = self.peek()
        if not tok:
            raise FormulaError("#SYNTAX! Missing operand")
        if tok[0] == "+":
            self.consume("+")
            return self.factor()
        if tok[0] == "-":
            self.consume("-")
            return -self.factor()
        if tok[0] == "(":
            self.consume("(")
            val = self.expr()
            self.consume(")")
            return val
        if tok[0] == "NUM":
            self.consume("NUM")
            return float(tok[1])
        if tok[0] == "IDENT":
            ident = self.consume("IDENT")[1]
            if self.peek() and self.peek()[0] == "(":
                return self.call_func(ident)
            return self.resolver(ident)
        raise FormulaError(f"#SYNTAX! Unexpected '{tok[1]}'")

    def call_func(self, name: str):
        self.consume("(")
        values = []
        if self.peek() and self.peek()[0] != ")":
            while True:
                # Check if argument is a range like A1:B5
                if (
                    self.peek()
                    and self.peek()[0] == "IDENT"
                    and self.pos + 1 < len(self.tokens)
                    and self.tokens[self.pos + 1][0] == ":"
                ):
                    start_ref = self.consume("IDENT")[1]
                    self.consume(":")
                    end_ref = self.consume("IDENT")[1]
                    for ref in expand_range(start_ref, end_ref):
                        v = self.resolver(ref, allow_blank=True)
                        if v is not None:
                            values.append(v)
                else:
                    values.append(self.expr())
                if self.peek() and self.peek()[0] == ",":
                    self.consume(",")
                else:
                    break
        self.consume(")")

        if name == "SUM":
            return float(sum(values))
        if name == "AVERAGE":
            if not values:
                raise FormulaError("#DIV/0!")
            return float(sum(values) / len(values))
        if name == "COUNT":
            return float(len(values))
        if name == "MIN":
            if not values:
                return 0.0
            return float(min(values))
        if name == "MAX":
            if not values:
                return 0.0
            return float(max(values))
        raise FormulaError(f"#NAME? Unsupported function '{name}'")


def evaluate_sheet(cells: dict) -> dict:
    """
    Evaluate all cells in a sheet dictionary {"A1": {"raw": "=SUM(B1:B3)"}, ...}.
    Returns a dict mapping cell key -> computed display value.
    """
    cache = {}
    visiting = set()

    def _to_number(raw_val, allow_blank=False):
        if raw_val is None or str(raw_val).strip() == "":
            return None if allow_blank else 0.0
        try:
            return float(raw_val)
        except (TypeError, ValueError):
            raise FormulaError("#VALUE!")

    def eval_cell(key: str, allow_blank=False):
        norm = key.strip().upper()
        if norm in cache:
            val = cache[norm]
            if isinstance(val, str) and val.startswith("#"):
                raise FormulaError(val)
            if val is None or val == "":
                return None if allow_blank else 0.0
            return _to_number(val, allow_blank=allow_blank)

        if norm in visiting:
            raise FormulaError("#CYCLE! Circular reference")

        cell_obj = cells.get(norm)
        raw = ""
        if isinstance(cell_obj, dict):
            raw = str(cell_obj.get("raw", ""))
        elif cell_obj is not None:
            raw = str(cell_obj)

        if not raw.startswith("="):
            cache[norm] = raw
            if raw.strip() == "":
                return None if allow_blank else 0.0
            return _to_number(raw, allow_blank=allow_blank)

        visiting.add(norm)
        try:
            tokens = _tokenize(raw[1:])
            result = _Parser(tokens, lambda ref, allow_blank=False: eval_cell(ref, allow_blank=allow_blank)).parse()
            # Format clean int if whole number
            if isinstance(result, float) and result.is_integer():
                result_clean = int(result)
            else:
                result_clean = round(result, 6)
            cache[norm] = result_clean
            return float(result)
        except FormulaError as err:
            cache[norm] = str(err)
            raise
        finally:
            visiting.discard(norm)

    output = {}
    for key in list(cells.keys()):
        norm = key.strip().upper()
        try:
            eval_cell(norm)
            output[norm] = cache[norm]
        except FormulaError as err:
            output[norm] = str(err)
    return output
