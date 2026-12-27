r"""From a register machine to Diophantine equations.

Layer 1 (``arithmetize``) - an *exponential* Diophantine system in the style of
Jones & Matiyasevich, "Register machine proof of the theorem on exponential
Diophantine representation of enumerable sets", J. Symbolic Logic 49 (1984).

A halting computation of s steps is written in base b = 2^(c+1) = 2M: the digit t
of l_i is 1 iff the machine is at line i at time t, the digit t of r_j is the
content of register j at time t, and so on.  Writing  x <= y  for bitwise
domination (every 1-bit of x is a 1-bit of y), the machine halts iff the system

    M = 2^(c0 + c),  b = 2M,  P = b^(s+1),  K = bP          (c0 fixed so b > #lines)
    (b - 1) U = P - 1                                        U = 1 + b + ... + b^s
    sum_i l_i = U,   l_0 = 1 + b e0,   b l_H = P              one line per step; start; halt
    l_i <= U                                                  for every line i != H
    b l_i <= l_m                                              for  i: INC r -> m
    w_i + d_i = l_i,  w_i <= n_r,  d_i <= z_r,
    b w_i <= l_m,  b d_i <= l_n                               for  i: DEC r -> m | n
    z_r + n_r = U,   M U = r + M z_r + v_r,
    z_r <= U,  r <= (M-1) U,  v_r <= (M-1) U                  zero test of register r
    r + b sum_{i: DEC r} w_i = b r + b sum_{i: INC r} l_i     register update (from 0 to 0)

has a solution in natural numbers.  (Soundness and completeness are proved in
docs/construction.md.)

Layer 2 (``merge_dominance``) - all the bitwise conditions  alpha_k <= beta_k  are
merged into one,  alpha <= beta  with  alpha = sum_k alpha_k K^k,  beta = sum_k beta_k K^k,
which is valid because every alpha_k, beta_k is provably in [0, K).  The single
domination is then expressed through C(beta, alpha) being odd (Lucas' theorem).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

from . import gadgets
from .machine import Dec, Inc, Machine
from .poly import P, Poly, natural_key, psum

Eq = Tuple[str, Poly]
ExpRel = Tuple[str, Poly, Poly, str]  # (result variable, base, exponent, comment)
Dom = Tuple[Poly, Poly, str]  # alpha <= beta


@dataclass
class ExpSystem:
    name: str
    equations: List[Eq] = field(default_factory=list)
    exps: List[ExpRel] = field(default_factory=list)
    dominance: List[Dom] = field(default_factory=list)
    meta: Dict[str, object] = field(default_factory=dict)

    def variables(self) -> List[str]:
        vs = set()
        for _, e in self.equations:
            vs |= e.variables()
        for r, b, k, _ in self.exps:
            vs.add(r)
            vs |= b.variables() | k.variables()
        for a, b, _ in self.dominance:
            vs |= a.variables() | b.variables()
        return sorted(vs, key=_var_key)

    def check(self, w: Dict[str, int], skip_exps: bool = False) -> List[str]:
        """Return a list of violated conditions (empty list = all satisfied)."""
        bad = []
        for c, e in self.equations:
            if e.eval(w) != 0:
                bad.append(f"equation: {c}")
        if not skip_exps:
            for r, b, k, c in self.exps:
                if w[r] != b.eval(w) ** k.eval(w):
                    bad.append(f"exponential: {c}")
        for a, b, c in self.dominance:
            if not gadgets.dominates(a.eval(w), b.eval(w)):
                bad.append(f"domination: {c}")
        return bad


def _var_key(v: str):
    return natural_key(v)


# ======================================================================= layer 1
def line_var(i: int) -> str:
    return f"l{i}"


def reg_vars(r: str) -> Tuple[str, str, str, str]:
    return (f"r_{r}", f"z_{r}", f"n_{r}", f"v_{r}")


def c0_for(machine: Machine) -> int:
    """Smallest c0 >= 1 with 2^(c0+1) > number of lines."""
    return max(1, len(machine.instrs).bit_length() - 1)


def arithmetize(machine: Machine, name: str = "machine") -> ExpSystem:
    machine.validate()
    instrs = machine.instrs
    H = machine.halt_line
    c0 = c0_for(machine)
    M, U, Pv, K, s, c, e0 = (P(x) for x in ("M", "U", "P", "K", "s", "c", "e0"))
    b = 2 * M
    l = [P(line_var(i)) for i in range(len(instrs))]
    sysm = ExpSystem(name, meta={"c0": c0, "halt_line": H})
    eq, dom = sysm.equations.append, sysm.dominance.append

    sysm.exps.append(("M", P(2), c0 + c, f"M = 2^({c0} + c)"))
    sysm.exps.append(("P", b, s + 1, "P = (2M)^(s+1)"))
    eq(("K = bP", K - b * Pv))
    eq(("U = 1 + b + ... + b^s", (b - 1) * U - Pv + 1))
    eq(("exactly one line per step", psum(l) - U))
    eq(("start at line 0", l[0] - 1 - b * e0))
    eq((f"halt line {H} reached exactly at step s", b * l[H] - Pv))

    inc_of: Dict[str, List[int]] = {r: [] for r in machine.registers}
    dec_of: Dict[str, List[int]] = {r: [] for r in machine.registers}
    for i, ins in enumerate(instrs):
        if i != H:
            dom((l[i], U, f"l{i} <= U"))
        if isinstance(ins, Inc):
            inc_of[ins.reg].append(i)
            dom((b * l[i], l[ins.next], f"line {i} -> {ins.next}"))
        elif isinstance(ins, Dec):
            dec_of[ins.reg].append(i)
            rv, zv, nv, vv = (P(x) for x in reg_vars(ins.reg))
            w, d = P(f"w{i}"), P(f"d{i}")
            eq((f"line {i}: w + d = l", w + d - l[i]))
            dom((w, nv, f"line {i}: decrement only if {ins.reg} > 0"))
            dom((d, zv, f"line {i}: zero branch only if {ins.reg} = 0"))
            dom((b * w, l[ins.next_nonzero], f"line {i} -> {ins.next_nonzero} ({ins.reg} > 0)"))
            dom((b * d, l[ins.next_zero], f"line {i} -> {ins.next_zero} ({ins.reg} = 0)"))
    for r in machine.registers:
        rv, zv, nv, vv = (P(x) for x in reg_vars(r))
        eq((f"{r}: z + n = U", zv + nv - U))
        eq((f"{r}: M U = r + M z + v", M * U - rv - M * zv - vv))
        eq(
            (
                f"{r}: register update",
                rv
                + b * psum(P(f"w{i}") for i in dec_of[r])
                - b * rv
                - b * psum(l[i] for i in inc_of[r]),
            )
        )
        dom((zv, U, f"{r}: z <= U"))
        dom((rv, (M - 1) * U, f"{r}: digits < M"))
        dom((vv, (M - 1) * U, f"{r}: v digits < M"))
    return sysm


def witness_from_run(machine: Machine, trace: Sequence[Tuple[int, Tuple[int, ...]]]) -> Dict[str, int]:
    """Layer-1 witness for a halting run recorded with ``Machine.run(record=True)``."""
    H = machine.halt_line
    if not trace or trace[-1][0] != H:
        raise ValueError("trace does not end at the HALT line")
    if any(trace[-1][1]):
        raise ValueError("registers must be zero at HALT")
    s = len(trace) - 1
    c0 = c0_for(machine)
    maxreg = max((max(regs) if regs else 0) for _, regs in trace)
    cc = max(0, maxreg.bit_length() - c0)
    width = c0 + cc + 1  # b = 2^width
    M = 1 << (width - 1)
    b = 1 << width

    def num(digits: Dict[int, int]) -> int:
        v = 0
        for t, dgt in digits.items():
            v |= dgt << (width * t)
        return v

    U = num({t: 1 for t in range(s + 1)})
    w: Dict[str, int] = {"c": cc, "M": M, "s": s, "P": b ** (s + 1), "U": U}
    w["K"] = b * w["P"]
    L = len(machine.instrs)
    at: List[Dict[int, int]] = [dict() for _ in range(L)]
    for t, (ln, _) in enumerate(trace):
        at[ln][t] = 1
    for i in range(L):
        w[line_var(i)] = num(at[i])
    w["e0"] = (w["l0"] - 1) // b
    for j, r in enumerate(machine.registers):
        rv, zv, nv, vv = reg_vars(r)
        w[rv] = num({t: regs[j] for t, (_, regs) in enumerate(trace) if regs[j]})
        w[zv] = num({t: 1 for t, (_, regs) in enumerate(trace) if regs[j] == 0})
        w[nv] = U - w[zv]
        w[vv] = num({t: M - regs[j] for t, (_, regs) in enumerate(trace) if regs[j]})
    idx = {r: j for j, r in enumerate(machine.registers)}
    for i, ins in enumerate(machine.instrs):
        if isinstance(ins, Dec):
            j = idx[ins.reg]
            w[f"w{i}"] = num({t: 1 for t, (ln, regs) in enumerate(trace) if ln == i and regs[j]})
            w[f"d{i}"] = num({t: 1 for t, (ln, regs) in enumerate(trace) if ln == i and not regs[j]})
    return w


# ======================================================================= layer 2
def merge_dominance(sysm: ExpSystem, block: str = "K", horner: bool = False) -> ExpSystem:
    """Replace all  alpha_k <= beta_k  by a single binomial-coefficient condition.

    ``block`` names a variable K that bounds every alpha_k and beta_k.  With
    ``horner=True`` the sums are built with auxiliary Horner variables so that
    every equation has degree <= 3 (more unknowns, much lower degree).
    """
    out = ExpSystem(sysm.name, list(sysm.equations), list(sysm.exps), [], dict(sysm.meta))
    Kp = P(block)
    alphas = [a for a, _, _ in sysm.dominance]
    betas = [b for _, b, _ in sysm.dominance]
    out.meta["dominance_blocks"] = len(alphas)
    out.meta["dominance_order"] = [c for _, _, c in sysm.dominance]
    for nm, items in (("alpha", alphas), ("beta", betas)):
        if horner:
            # h_{N-1} = x_{N-1},  h_k = x_k + K h_{k+1},  name = h_0
            Nn = len(items)
            hv = [P(f"{nm}{k}") if k else P(nm) for k in range(Nn)]
            out.equations.append((f"{nm}: Horner top", hv[Nn - 1] - items[Nn - 1]))
            for k in range(Nn - 2, -1, -1):
                out.equations.append((f"{nm}: Horner step {k}", hv[k] - items[k] - Kp * hv[k + 1]))
        else:
            out.equations.append(
                (f"{nm} = sum_k {nm}_k K^k", P(nm) - psum(x * (Kp**k) for k, x in enumerate(items)))
            )
    eqs, exps = gadgets.dominance_equations("D_", "alpha", "beta")
    out.equations += eqs
    out.exps += exps
    return out


def merged_values(sysm: ExpSystem, w: Dict[str, int], block: str = "K") -> Tuple[int, int]:
    """alpha, beta of ``merge_dominance`` evaluated at a layer-1 witness."""
    K = w[block]
    shift = K.bit_length() - 1
    if K != 1 << shift:
        raise ValueError("expected K to be a power of two")
    alpha = beta = 0
    for k, (a, b, _) in enumerate(sysm.dominance):
        av, bv = a.eval(w), b.eval(w)
        assert 0 <= av < K and 0 <= bv < K, "block out of range"
        alpha |= av << (shift * k)
        beta |= bv << (shift * k)
    return alpha, beta


def horner_values(items: List[int], K: int, nm: str) -> Dict[str, int]:
    out: Dict[str, int] = {}
    h = 0
    for k in range(len(items) - 1, -1, -1):
        h = items[k] + K * h
        out[f"{nm}{k}" if k else nm] = h
    return out


# ======================================================================= layer 3
def eliminate_exponentials(sysm: ExpSystem) -> ExpSystem:
    """Replace every  r = base^exp  by the polynomial power gadget."""
    out = ExpSystem(sysm.name, list(sysm.equations), [], list(sysm.dominance), dict(sysm.meta))
    for idx, (r, base, ex, comment) in enumerate(sysm.exps, 1):
        pre = f"X{idx}_"
        out.equations += [(f"[{comment}] {c}", e) for c, e in gadgets.power_equations(pre, r, base, ex)]
    return out


def single_polynomial(sysm: ExpSystem) -> List[Poly]:
    """The equation sum_i E_i^2 = 0, returned as the list of the E_i."""
    if sysm.exps or sysm.dominance:
        raise ValueError("eliminate exponentials and dominance first")
    return [e for _, e in sysm.equations]


def full_pipeline(machine: Machine, name: str, horner: bool = False) -> Dict[str, ExpSystem]:
    l1 = arithmetize(machine, name)
    l2 = merge_dominance(l1, horner=horner)
    l3 = eliminate_exponentials(l2)
    return {"layer1": l1, "layer2": l2, "layer3": l3}


def degree_and_terms(sysm: ExpSystem) -> Dict[str, int]:
    eqs = [e for _, e in sysm.equations]
    return {
        "equations": len(eqs),
        "unknowns": len(sysm.variables()),
        "max_equation_degree": max(e.degree() for e in eqs),
        "single_polynomial_degree": 2 * max(e.degree() for e in eqs),
        "total_terms": sum(e.num_terms() for e in eqs),
    }


__all__ = [
    "ExpSystem",
    "arithmetize",
    "witness_from_run",
    "merge_dominance",
    "merged_values",
    "horner_values",
    "eliminate_exponentials",
    "single_polynomial",
    "full_pipeline",
    "degree_and_terms",
]

