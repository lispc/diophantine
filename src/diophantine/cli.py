"""Command line: regenerate every file under ``equations/``.

    python -m diophantine [--out equations]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Callable, Dict, List

from . import __version__
from .arithmetize import ExpSystem, arithmetize, degree_and_terms, eliminate_exponentials, merge_dominance
from .compiler import Program, compile_program
from .programs import goldbach, riemann

CONJECTURES: Dict[str, Callable[[], Program]] = {
    "goldbach": lambda: goldbach.build(),
    "riemann": lambda: riemann.build(),
}

HEADER = {
    "goldbach": "Goldbach's conjecture: every even integer N >= 4 is the sum of two primes.",
    "riemann": "The Riemann hypothesis (via the Davis-Matiyasevich-Robinson criterion).",
}


def ir_listing(prog: Program) -> str:
    out = []
    for op in prog.ops:
        if op[0] == "label":
            out.append(f"{op[1]}:")
        else:
            out.append("    " + " ".join(str(x) for x in op))
    return "\n".join(out)


def _atom(p) -> str:
    s = str(p)
    return s if s.isalnum() else f"({s})"


def layer1_text(sysm: ExpSystem, title: str) -> str:
    out = [
        f"# {title}",
        "# Layer 1: exponential Diophantine system (unknowns range over N = {0,1,2,...}).",
        "# 'x <= y' below means bitwise domination: every 1-bit of x is a 1-bit of y.",
        "# The conjecture is TRUE  <=>  this system has NO solution.",
        f"# unknowns: {len(sysm.variables())}",
        "",
        "## exponential relations",
    ]
    for r, b, k, _ in sysm.exps:
        out.append(f"{r} = {_atom(b)}^{_atom(k)}")
    out += ["", "## polynomial equations (each '= 0')"]
    for c, e in sysm.equations:
        out.append(f"{e} = 0    # {c}")
    out += ["", "## bitwise dominations"]
    for a, b, c in sysm.dominance:
        out.append(f"{a}  <=  {b}    # {c}")
    return "\n".join(out) + "\n"


def polynomial_text(sysm: ExpSystem, title: str, note: str) -> str:
    vs = sysm.variables()
    st = degree_and_terms(sysm)
    out = [
        f"# {title}",
        f"# {note}",
        "# The conjecture is TRUE  <=>  the polynomial equation below has NO solution",
        "# in natural numbers (equivalently, in integers after the usual four-squares",
        "# substitution).  It is written as a sum of squares  E_1^2 + ... + E_m^2 = 0,",
        "# i.e. as the system E_1 = 0, ..., E_m = 0.",
        f"# unknowns: {st['unknowns']}   equations: {st['equations']}   "
        f"degree of the single polynomial: {st['single_polynomial_degree']}",
        "#",
        "# unknowns: " + " ".join(vs),
        "",
    ]
    for i, (c, e) in enumerate(sysm.equations, 1):
        out.append(f"# E_{i}: {c}")
        out.append(f"({e})^2" + (" +" if i < len(sysm.equations) else " = 0"))
    return "\n".join(out) + "\n"


def build_all(out_dir: Path) -> Dict[str, dict]:
    summary: Dict[str, dict] = {}
    for name, make in CONJECTURES.items():
        prog = make()
        machine = compile_program(prog)
        d = out_dir / name
        d.mkdir(parents=True, exist_ok=True)
        l1 = arithmetize(machine, name)
        compact = eliminate_exponentials(merge_dominance(l1))
        lowdeg = eliminate_exponentials(merge_dominance(l1, horner=True))
        (d / "program.ir.txt").write_text(f"# {HEADER[name]}\n# halts iff the conjecture is false\n\n" + ir_listing(prog) + "\n")
        (d / "machine.txt").write_text(
            f"# {HEADER[name]}\n# Register machine; starts at line 0 with all registers 0;"
            f" halts iff the conjecture is false.\n# registers: {' '.join(machine.registers)}\n\n"
            + machine.listing()
            + "\n"
        )
        (d / "exponential_system.txt").write_text(layer1_text(l1, HEADER[name]))
        (d / "polynomial.txt").write_text(
            polynomial_text(compact, HEADER[name], "Compact form: fewest unknowns, high degree.")
        )
        (d / "polynomial_degree8.txt").write_text(
            polynomial_text(lowdeg, HEADER[name], "Low-degree form: every E_i has degree <= 4, so the sum of squares has degree <= 8.")
        )
        info = {
            "statement": HEADER[name],
            "machine": machine.stats(),
            "layer1_exponential": {
                "unknowns": len(l1.variables()),
                "equations": len(l1.equations),
                "exponential_relations": len(l1.exps),
                "dominations": len(l1.dominance),
            },
            "polynomial_compact": degree_and_terms(compact),
            "polynomial_degree8": degree_and_terms(lowdeg),
        }
        (d / "stats.json").write_text(json.dumps(info, indent=2) + "\n")
        summary[name] = info
    (out_dir / "summary.json").write_text(json.dumps({"version": __version__, **summary}, indent=2) + "\n")
    return summary


def main(argv: List[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="diophantine", description=__doc__)
    ap.add_argument("--out", default="equations", type=Path)
    args = ap.parse_args(argv)
    summary = build_all(args.out)
    for name, info in summary.items():
        c, l = info["polynomial_compact"], info["polynomial_degree8"]
        print(
            f"{name:9s} machine {info['machine']['lines']} lines / {info['machine']['registers']} registers | "
            f"compact: {c['unknowns']} unknowns, degree {c['single_polynomial_degree']} | "
            f"low-degree: {l['unknowns']} unknowns, degree {l['single_polynomial_degree']}"
        )


if __name__ == "__main__":
    main()
