"""The committed files under equations/ are exactly what the code generates."""

import random
import re
from pathlib import Path

import pytest

from diophantine.arithmetize import arithmetize, eliminate_exponentials, merge_dominance
from diophantine.cli import CONJECTURES, build_all
from diophantine.compiler import compile_program

ROOT = Path(__file__).resolve().parents[1]


def test_equations_are_up_to_date(tmp_path):
    build_all(tmp_path)
    committed = ROOT / "equations"
    for f in sorted(tmp_path.rglob("*")):
        if f.is_file():
            rel = f.relative_to(tmp_path)
            assert (committed / rel).read_text() == f.read_text(), (
                f"equations/{rel} is stale - run `python -m diophantine`"
            )


@pytest.mark.parametrize("name", sorted(CONJECTURES))
@pytest.mark.parametrize("fname,horner", [("polynomial.txt", False), ("polynomial_degree8.txt", True)])
def test_polynomial_file_text_is_the_polynomial(name, fname, horner):
    """Parse the published text and compare it with sum E_i^2 at random points."""
    text = (ROOT / "equations" / name / fname).read_text()
    body = "\n".join(ln for ln in text.splitlines() if ln and not ln.startswith("#"))
    assert body.endswith("= 0")
    expr = body[: -len("= 0")].replace("^", "**")
    assert re.fullmatch(r"[\w\s+\-*()]+", expr)
    code = compile("(" + expr + ")", fname, "eval")
    sysm = eliminate_exponentials(merge_dominance(arithmetize(compile_program(CONJECTURES[name]()), name), horner=horner))
    rng = random.Random(0)
    for _ in range(3):
        point = {v: rng.randrange(-3, 4) for v in sysm.variables()}
        expected = sum(e.eval(point) ** 2 for _, e in sysm.equations)
        assert eval(code, {"__builtins__": {}}, dict(point)) == expected
