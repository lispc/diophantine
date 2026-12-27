"""Layer 1/2: register machine -> exponential Diophantine system."""

import pytest

from diophantine import gadgets
from diophantine.arithmetize import (
    arithmetize,
    eliminate_exponentials,
    horner_values,
    merge_dominance,
    merged_values,
    witness_from_run,
)
from diophantine.compiler import Program, compile_program
from diophantine.machine import Dec, Halt, Inc, Machine
from diophantine.programs import goldbach, riemann

HALTING = {
    "goldbach_pmin3": lambda: goldbach.build(3),
    "goldbach_pmin5": lambda: goldbach.build(5),
    "riemann_C1": lambda: riemann.build(C=1),
    "tiny": lambda: Program("tiny", [("set", "a", 2), ("mul", "b", "a", "a"), ("jlt", "a", "b", "E"), ("label", "E"), ("halt",)]),
}


@pytest.fixture(scope="module", params=sorted(HALTING))
def halting_case(request):
    prog = HALTING[request.param]()
    m = compile_program(prog)
    run = m.run(10**6, record=True)
    assert run.halted
    l1 = arithmetize(m, prog.name)
    w = witness_from_run(m, run.trace)
    return m, run, l1, w


def test_halting_run_satisfies_layer1(halting_case):
    _, _, l1, w = halting_case
    assert l1.check(w) == []


def test_every_variable_has_a_value(halting_case):
    _, _, l1, w = halting_case
    assert set(l1.variables()) <= set(w)
    assert all(v >= 0 for v in w.values())


def test_corrupted_witness_is_rejected(halting_case):
    m, run, l1, w = halting_case
    width = w["M"].bit_length()  # b = 2^width
    t = run.steps // 2
    line = run.trace[t][0]
    other = (line + 1) % len(m.instrs)
    bad = dict(w)
    bad[f"l{line}"] -= 1 << (width * t)
    bad[f"l{other}"] += 1 << (width * t)
    assert l1.check(bad), "moving the machine to a wrong line must violate something"
    bad = dict(w)
    reg = next(r for r in m.registers if any(regs[m.registers.index(r)] for _, regs in run.trace))
    j = m.registers.index(reg)
    t = next(t for t, (_, regs) in enumerate(run.trace) if regs[j])
    bad[f"r_{reg}"] += 1 << (width * t)
    assert l1.check(bad), "changing a register digit must violate something"


def test_merged_dominance_holds_and_is_blockwise(halting_case):
    _, _, l1, w = halting_case
    alpha, beta = merged_values(l1, w)
    assert gadgets.dominates(alpha, beta)
    assert alpha >= 1 and beta >= 1  # exponents of the power gadgets are >= 1


def test_horner_and_sum_forms_agree(halting_case):
    _, _, l1, w = halting_case
    if len(l1.dominance) > 1000:
        pytest.skip("large")
    alpha, beta = merged_values(l1, w)
    l2 = merge_dominance(l1)
    l2h = merge_dominance(l1, horner=True)
    K = w["K"]
    w2 = dict(w, alpha=alpha, beta=beta)
    w2.update(horner_values([a.eval(w) for a, _, _ in l1.dominance], K, "alpha"))
    w2.update(horner_values([b.eval(w) for _, b, _ in l1.dominance], K, "beta"))
    for sysm in (l2, l2h):
        for c, e in sysm.equations:
            if c.startswith("alpha") or c.startswith("beta"):
                assert e.eval(w2) == 0, c


def test_witness_requires_a_halting_trace():
    m = compile_program(goldbach.build())
    run = m.run(1000, record=True)
    assert not run.halted
    with pytest.raises(ValueError):
        witness_from_run(m, run.trace)


def test_handwritten_machine():
    # 0: INC a -> 1;  1: DEC a -> 1 | 2;  2: HALT
    m = Machine([Inc("a", 1), Dec("a", 1, 2), Halt()], ["a"], {})
    run = m.run(100, record=True)
    l1 = arithmetize(m)
    w = witness_from_run(m, run.trace)
    assert l1.check(w) == []
    assert w["s"] == 3 and w["l0"] == 1


def test_layer3_has_no_exponentials_or_dominations():
    m = compile_program(goldbach.build())
    l3 = eliminate_exponentials(merge_dominance(arithmetize(m)))
    assert not l3.exps and not l3.dominance
    # 5 exponential relations, each replaced by a power gadget
    assert sum(1 for c, _ in l3.equations if c.startswith("[")) == 5 * 25
