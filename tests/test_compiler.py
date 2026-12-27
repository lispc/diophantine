import random

import pytest

from diophantine.compiler import Program, compile_program, interpret
from diophantine.poly import P, psum


# ----------------------------------------------------------------- polynomials
def test_poly_arithmetic_and_eval():
    x, y = P("x"), P("y")
    e = (x + 2 * y - 3) ** 2 - (x * x + 4 * x * y + 4 * y * y - 6 * x - 12 * y + 9)
    assert e.is_zero()
    f = 3 * x**2 * y - y + 7
    assert f.eval({"x": 5, "y": -2}) == 3 * 25 * -2 + 2 + 7
    assert f.degree() == 3 and f.variables() == {"x", "y"}
    assert psum([x, y, -x]) == y
    assert (x + 1).substitute({"x": y * y}) == y * y + 1


# ------------------------------------------------------------- compiled ops
OPS = [
    ("add", lambda a, b: {"d": a + b}),
    ("sub", lambda a, b: {"d": max(a - b, 0)}),
    ("mul", lambda a, b: {"d": a * b}),
]


def _run_both(ops, regs, max_steps=10**6):
    prog = Program("t", [tuple(o) for o in ops] + [("halt",)])
    ir = interpret(prog, regs=regs)
    m = compile_program(prog, cleanup=False)
    res = m.run(max_steps, regs={r: v for r, v in regs.items() if r in m.registers})
    assert res.halted and ir.halted
    for r in m.registers:
        if r.startswith("tmp"):
            assert res.registers[r] == 0, "temporaries must be zero after every op"
        else:
            assert res.registers[r] == ir.registers.get(r, 0), (ops, regs, r)
    return res


@pytest.mark.parametrize("op,_", OPS)
def test_binary_ops_match_interpreter(op, _):
    for a in range(6):
        for b in range(6):
            _run_both([(op, "d", "a", "b")], {"a": a, "b": b, "d": 7})
            _run_both([(op, "a", "a", "b")], {"a": a, "b": b})  # aliasing
            _run_both([(op, "a", "a", "a")], {"a": a})


def test_divmod_copy_set_inc_dec():
    for a in range(12):
        for b in range(1, 6):
            _run_both([("divmod", "q", "r", "a", "b")], {"a": a, "b": b, "q": 3, "r": 9})
            _run_both([("divmod", "a", "b", "a", "b")], {"a": a, "b": b})
        _run_both([("copy", "d", "a"), ("set", "e", 3), ("inc", "a"), ("dec", "e"), ("dec", "z")], {"a": a})


def test_branches_match_interpreter():
    for a in range(6):
        for b in range(6):
            ops = [
                ("jlt", "a", "b", "LT"),
                ("set", "o", 1),
                ("goto", "J"),
                ("label", "LT"),
                ("set", "o", 2),
                ("label", "J"),
                ("jz", "a", "Z"),
                ("set", "p", 5),
                ("label", "Z"),
            ]
            _run_both(ops, {"a": a, "b": b})


def test_random_straight_line_programs():
    rng = random.Random(1)
    regs = ["a", "b", "c"]
    for _ in range(60):
        ops = []
        for _ in range(4):
            k = rng.choice(["add", "sub", "mul", "copy", "inc", "dec", "set"])
            if k in ("add", "sub", "mul"):
                ops.append((k, rng.choice(regs), rng.choice(regs), rng.choice(regs)))
            elif k == "copy":
                ops.append((k, rng.choice(regs), rng.choice(regs)))
            elif k == "set":
                ops.append((k, rng.choice(regs), rng.randrange(4)))
            else:
                ops.append((k, rng.choice(regs)))
        _run_both(ops, {r: rng.randrange(4) for r in regs}, max_steps=10**7)


def test_cleanup_zeroes_everything_and_single_halt():
    prog = Program("t", [("set", "a", 3), ("mul", "b", "a", "a"), ("halt",)])
    m = compile_program(prog)
    res = m.run(10**5)
    assert res.halted and not any(res.registers.values())
    assert sum(type(i).__name__ == "Halt" for i in m.instrs) == 1
