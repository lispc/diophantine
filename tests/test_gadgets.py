"""Layer 2/3 gadgets: Pell equations, exponentiation, binomial dominance."""

from math import comb

import pytest

from diophantine import gadgets
from diophantine.arithmetize import ExpSystem, eliminate_exponentials, merge_dominance
from diophantine.poly import P


# -------------------------------------------------------------- Pell facts
@pytest.mark.parametrize("a", [2, 3, 4, 7])
def test_pell_facts(a):
    d = a * a - 1
    seq = [gadgets.pell(a, n) for n in range(40)]
    for n, (x, y) in enumerate(seq):
        assert x * x - d * y * y == 1  # P1
        assert (y - n) % (a - 1) == 0  # P2
        assert y >= n  # P7
        if n >= 1:
            assert seq[n][1] >= (2 * a - 1) ** (n - 1)  # P7
        for m in (0, 1, 2, 3, 5):
            mod = 2 * a * m - m * m - 1
            if mod > 0:
                assert (x - y * (a - m) - m**n) % mod == 0  # P6
    for i in range(1, 12):
        for n in range(1, 30):
            assert (seq[n][1] % seq[i][1] == 0) == (n % i == 0)  # P3
            if seq[n][1] % (seq[i][1] ** 2) == 0:
                assert n % seq[i][1] == 0  # P3
    # P4
    for m in (5, 6, 7):
        for n in range(20):
            x1, y1 = gadgets.pell(a, n)
            x2, y2 = gadgets.pell(a + m, n)
            assert (x1 - x2) % m == 0 and (y1 - y2) % m == 0


@pytest.mark.parametrize("a", [2, 3, 5])
def test_pell_fact_p5(a):
    xs = [gadgets.pell(a, j)[0] for j in range(60)]
    for n in range(1, 8):
        for i in range(1, n + 1):
            for j in range(60):
                if (xs[j] - xs[i]) % xs[n] == 0:
                    assert (j - i) % (4 * n) == 0 or (j + i) % (4 * n) == 0


# ----------------------------------------------------------- Pell gadget
@pytest.mark.parametrize("a,k", [(2, 1), (2, 2), (2, 3), (3, 1), (3, 2), (5, 2), (10, 1), (4, 3)])
def test_pell_gadget_witness(a, k):
    eqs = gadgets.pell_equations("G_", P("a"), P("k"), "x", "y")
    w = gadgets.pell_witness("G_", a, k, "x", "y")
    w.update(a=a, k=k)
    assert all(e.eval(w) == 0 for _, e in eqs)
    assert (w["x"], w["y"]) == gadgets.pell(a, k)
    assert all(v >= 0 for v in w.values())
    # a different y with the same auxiliaries fails
    w2 = dict(w, y=w["y"] + 1)
    assert any(e.eval(w2) for _, e in eqs)


# ---------------------------------------------------------- power gadget
@pytest.mark.parametrize("n,k", [(2, 1), (2, 2), (3, 1), (3, 2), (2, 3), (5, 1), (4, 2)])
def test_power_gadget_witness(n, k):
    eqs = gadgets.power_equations("E_", P("m"), P("n"), P("k"))
    w = gadgets.power_witness("E_", n, k)
    w.update(m=n**k, n=n, k=k)
    bad = [c for c, e in eqs if e.eval(w) != 0]
    assert bad == []
    assert all(v >= 0 for v in w.values())
    w2 = dict(w, m=n**k + 1)
    assert any(e.eval(w2) for _, e in eqs)


def test_power_gadget_with_polynomial_base():
    # base and exponent can be polynomials in other unknowns, e.g. P = (2M)^(s+1)
    eqs = gadgets.power_equations("E_", P("Pv"), 2 * P("M"), P("s") + 1)
    M, s = 1, 1
    w = gadgets.power_witness("E_", 2 * M, s + 1)
    w.update(Pv=(2 * M) ** (s + 1), M=M, s=s)
    assert all(e.eval(w) == 0 for _, e in eqs)


def test_eliminate_exponentials_on_toy_system():
    sysm = ExpSystem("toy", exps=[("m", P("n"), P("k"), "m = n^k"), ("r", P(2), P("k") + 1, "r = 2^(k+1)")])
    l3 = eliminate_exponentials(sysm)
    n, k = 3, 2
    w = {"m": n**k, "n": n, "k": k, "r": 2 ** (k + 1)}
    w.update(gadgets.power_witness("X1_", n, k))
    w.update(gadgets.power_witness("X2_", 2, k + 1))
    assert l3.check(w) == []


# ---------------------------------------------------- binomial dominance
def test_lucas():
    for b in range(64):
        for a in range(64):
            assert (comb(b, a) % 2 == 1) == gadgets.dominates(a, b)


@pytest.mark.parametrize("alpha,beta", [(1, 1), (1, 3), (2, 3), (5, 7), (4, 12), (9, 27), (16, 48)])
def test_dominance_gadget_accepts(alpha, beta):
    eqs, exps = gadgets.dominance_equations("D_", P("al"), P("be"))
    w = gadgets.dominance_witness("D_", alpha, beta)
    w.update(al=alpha, be=beta)
    assert all(e.eval(w) == 0 for _, e in eqs)
    for r, b, k, _ in exps:
        assert w[r] == b.eval(w) ** k.eval(w)


@pytest.mark.parametrize("alpha,beta", [(2, 1), (3, 5), (4, 3), (10, 12)])
def test_dominance_gadget_rejects(alpha, beta):
    with pytest.raises(ValueError):
        gadgets.dominance_witness("D_", alpha, beta)


def test_merge_dominance_end_to_end_on_toy_system():
    # x <= y and 3 <= z, with blocks of 3 bits (K = 8)
    sysm = ExpSystem("toy", equations=[("K = 8", P("K") - 8)], dominance=[(P("x"), P("y"), ""), (P(3), P("z"), "")])
    for horner in (False, True):
        l2 = merge_dominance(sysm, horner=horner)
        x, y, z = 1, 3, 7
        alpha, beta = x + 3 * 8, y + z * 8
        w = {"K": 8, "x": x, "y": y, "z": z, "alpha": alpha, "beta": beta, "alpha1": 3, "beta1": z}
        w.update(gadgets.dominance_witness("D_", alpha, beta))
        assert l2.check(w) == []
    # a violated block makes C(beta, alpha) even
    assert comb(3 + 3 * 8, 1 + 6 * 8) % 2 == 0
