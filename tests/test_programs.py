"""The programs search for counterexamples correctly."""

import pytest

from diophantine.compiler import compile_program, interpret
from diophantine.programs import goldbach, riemann
from diophantine.programs.common import ref_is_prime


# --------------------------------------------------------------------- Goldbach
def test_goldbach_reference():
    assert goldbach.reference_first_counterexample(5000) is None
    assert goldbach.reference_first_counterexample(100, pmin=3) == 4


def test_goldbach_ir_never_halts_on_small_numbers():
    r = interpret(goldbach.build(), stop_label="next_N", stop_count=400, max_ops=10**8)
    assert not r.halted and r.registers["N"] == 4 + 2 * 399


@pytest.mark.parametrize("pmin", [3, 4, 5, 6])
def test_goldbach_variants_halt_exactly_at_reference(pmin):
    ref = goldbach.reference_first_counterexample(1000, pmin=pmin)
    r = interpret(goldbach.build(pmin))
    assert r.halted and r.registers["N"] == ref


def test_goldbach_machine_agrees_with_ir():
    prog = goldbach.build()
    m = compile_program(prog)
    line = m.labels["next_N"]
    for k in range(1, 16):
        res = m.run(10**7, stop_at_line=line, stop_count=k)
        assert not res.halted and res.line == line
        ir = interpret(prog, stop_label="next_N", stop_count=k)
        assert res.registers["N"] == ir.registers["N"] == 2 + 2 * k


def test_goldbach_false_variant_machine_halts():
    m = compile_program(goldbach.build(3))
    res = m.run(10**6)
    assert res.halted and not any(res.registers.values())


# --------------------------------------------------------------------- Riemann
def test_eta_and_delta():
    assert [riemann.ref_eta(j) for j in range(1, 17)] == [1, 2, 3, 2, 5, 1, 7, 2, 3, 1, 11, 1, 13, 1, 1, 2]
    assert [riemann.ref_delta(n) for n in range(1, 7)] == [1, 1, 2, 12, 144, 8640]


@pytest.mark.parametrize("n", range(1, 6))
def test_integer_form_equals_rational_form(n):
    v = riemann.ref_values(n)
    assert (v["lhs"] < v["rhs"]) == riemann.ref_criterion_rational(n)
    assert v["lhs"] < v["rhs"]


def test_riemann_ir_matches_reference():
    prog = riemann.build()
    for n in range(1, 7):
        r = interpret(prog, stop_label="ok", stop_count=n, max_ops=10**8)
        v = riemann.ref_values(n)
        assert not r.halted
        assert r.registers["n"] == n and r.registers["dl"] == v["delta"]
        assert r.registers["lhs"] == v["lhs"] and r.registers["rhs"] == v["rhs"]


def test_riemann_ir_eta():
    prog = riemann.build()
    # after the advance step for n, Lc = lcm(1..n)
    from math import lcm

    for n in range(1, 7):
        r = interpret(prog, stop_label="next_n", stop_count=n + 1, max_ops=10**8)
        assert r.registers["Lc"] == lcm(*range(1, n + 1))


def test_riemann_false_variant_halts_at_n1():
    r = interpret(riemann.build(C=1))
    assert r.halted and r.registers["n"] == 1
    m = compile_program(riemann.build(C=1))
    res = m.run(10**6)
    assert res.halted and not any(res.registers.values())


def test_riemann_machine_agrees_with_ir_for_n_up_to_4():
    prog = riemann.build()
    m = compile_program(prog)
    line = m.labels["next_n"]
    for k in range(1, 5):  # entering n = k
        res = m.run(5 * 10**6, stop_at_line=line, stop_count=k)
        assert not res.halted and res.line == line
        ir = interpret(prog, stop_label="next_n", stop_count=k)
        for reg in ("n", "dl", "Lc"):
            assert res.registers[reg] == ir.registers.get(reg, 0)
    assert res.registers["n"] == 4 and res.registers["dl"] == 12


def test_ref_is_prime():
    assert [x for x in range(30) if ref_is_prime(x)] == [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
