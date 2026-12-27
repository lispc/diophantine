"""A tiny structured IR and its compiler to primitive register machines.

The IR is a flat list of operations on named, unbounded natural-number
registers.  It can be *interpreted* directly with Python integers (fast, used to
test the algorithms on large values) or *compiled* to a primitive
:class:`~diophantine.machine.Machine` (used for the Diophantine encoding).

IR operations (``L`` is a label name)::

    ("label", L)                 define a jump target
    ("goto", L)
    ("set", r, k)                r := k            (k a Python int constant)
    ("copy", d, a)               d := a
    ("add", d, a, b)             d := a + b
    ("sub", d, a, b)             d := max(a - b, 0)
    ("mul", d, a, b)             d := a * b
    ("divmod", q, r, a, b)       q, r := a // b, a % b      (b must be > 0)
    ("inc", r)                   r := r + 1
    ("dec", r)                   r := max(r - 1, 0)
    ("jlt", a, b, L)             if a < b: goto L
    ("jz", r, L)                 if r == 0: goto L
    ("halt",)

Registers may alias freely (e.g. ``("mul", "x", "x", "x")``).  Every compiled
operation uses private temporaries that are zero before and after it.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from typing import Dict, Iterator, List, Optional, Sequence, Tuple

from .machine import Dec, Halt, Inc, Machine

IROp = Tuple


# =============================================================== program builder
@dataclass
class Program:
    """Convenience builder for IR programs."""

    name: str
    ops: List[IROp] = field(default_factory=list)
    _ctr: Iterator[int] = field(default_factory=itertools.count)

    def fresh(self, hint: str = "L") -> str:
        return f"{hint}_{next(self._ctr)}"

    def emit(self, *op) -> None:
        self.ops.append(tuple(op))

    def label(self, name: str) -> None:
        self.emit("label", name)

    def registers(self) -> List[str]:
        regs: List[str] = []
        for op in self.ops:
            for x in _reg_operands(op):
                if x not in regs:
                    regs.append(x)
        return regs


def _reg_operands(op: IROp) -> List[str]:
    k = op[0]
    if k in ("label", "goto", "halt"):
        return []
    if k == "set":
        return [op[1]]
    if k in ("inc", "dec"):
        return [op[1]]
    if k == "jz":
        return [op[1]]
    if k == "jlt":
        return [op[1], op[2]]
    if k == "divmod":
        return list(op[1:5])
    return list(op[1:])


# =================================================================== interpreter
class IRError(RuntimeError):
    pass


@dataclass
class IRResult:
    halted: bool
    ops_executed: int
    registers: Dict[str, int]
    label_hits: Dict[str, int]


def interpret(
    prog: Program | Sequence[IROp],
    max_ops: int = 10**7,
    stop_label: Optional[str] = None,
    stop_count: int = 1,
    regs: Optional[Dict[str, int]] = None,
) -> IRResult:
    ops = prog.ops if isinstance(prog, Program) else list(prog)
    pos = {op[1]: i for i, op in enumerate(ops) if op[0] == "label"}
    R: Dict[str, int] = dict(regs or {})
    g = lambda r: R.get(r, 0)  # noqa: E731
    hits: Dict[str, int] = {}
    pc = 0
    n = 0
    while n < max_ops:
        if pc >= len(ops):
            raise IRError("fell off the end of the program")
        op = ops[pc]
        k = op[0]
        pc += 1
        n += 1
        if k == "label":
            hits[op[1]] = hits.get(op[1], 0) + 1
            if op[1] == stop_label and hits[op[1]] >= stop_count:
                return IRResult(False, n, R, hits)
        elif k == "goto":
            pc = pos[op[1]]
        elif k == "set":
            R[op[1]] = op[2]
        elif k == "copy":
            R[op[1]] = g(op[2])
        elif k == "add":
            R[op[1]] = g(op[2]) + g(op[3])
        elif k == "sub":
            R[op[1]] = max(g(op[2]) - g(op[3]), 0)
        elif k == "mul":
            R[op[1]] = g(op[2]) * g(op[3])
        elif k == "divmod":
            b = g(op[4])
            if b == 0:
                raise IRError("division by zero")
            q, r = divmod(g(op[3]), b)
            R[op[1]], R[op[2]] = q, r
        elif k == "inc":
            R[op[1]] = g(op[1]) + 1
        elif k == "dec":
            R[op[1]] = max(g(op[1]) - 1, 0)
        elif k == "jlt":
            if g(op[1]) < g(op[2]):
                pc = pos[op[3]]
        elif k == "jz":
            if g(op[1]) == 0:
                pc = pos[op[2]]
        elif k == "halt":
            return IRResult(True, n, R, hits)
        else:
            raise IRError(f"unknown op {op!r}")
    return IRResult(False, n, R, hits)


# ====================================================================== compiler
class _Asm:
    """Symbolic assembler: targets are label names, ``None`` = next line."""

    def __init__(self) -> None:
        self.lines: List[Tuple] = []
        self.label_pos: Dict[str, int] = {}
        self._ctr = itertools.count()
        self.temps_in_use: List[str] = []
        self.temps_all: List[str] = []

    # -- labels / temps
    def fresh(self) -> str:
        return f"@{next(self._ctr)}"

    def place(self, label: str) -> None:
        if label in self.label_pos:
            raise ValueError(f"duplicate label {label}")
        self.label_pos[label] = len(self.lines)

    def alloc(self) -> str:
        k = len(self.temps_in_use)
        name = f"tmp{k}"
        self.temps_in_use.append(name)
        if name not in self.temps_all:
            self.temps_all.append(name)
        return name

    def free(self, *names: str) -> None:
        for n in names:
            assert self.temps_in_use and self.temps_in_use[-1] == n, "temps freed out of order"
            self.temps_in_use.pop()

    # -- primitives
    def inc(self, r: str, tgt: Optional[str] = None) -> None:
        self.lines.append(("inc", r, tgt))

    def dec(self, r: str, nz: Optional[str] = None, z: Optional[str] = None) -> None:
        self.lines.append(("dec", r, nz, z))

    def jmp(self, tgt: str) -> None:
        self.lines.append(("jmp", tgt))

    def halt(self) -> None:
        self.lines.append(("halt",))

    # -- macros (all temporaries zero on entry and exit)
    def clear(self, r: str) -> None:
        L = self.fresh()
        self.place(L)
        self.dec(r, L, None)

    def transfer(self, src: str, dsts: Sequence[str]) -> None:
        """dsts += src; src := 0."""
        assert src not in dsts
        L, E = self.fresh(), self.fresh()
        self.place(L)
        self.dec(src, None, E)
        for d in dsts:
            self.inc(d)
        self.jmp(L)
        self.place(E)

    def addto(self, t: str, a: str) -> None:
        """t += a, preserving a (t != a)."""
        assert t != a
        tmp = self.alloc()
        self.transfer(a, [t, tmp])
        self.transfer(tmp, [a])
        self.free(tmp)

    # -- IR operations
    def op_set(self, r: str, k: int) -> None:
        self.clear(r)
        for _ in range(k):
            self.inc(r)

    def op_copy(self, d: str, a: str) -> None:
        if d == a:
            return
        self.clear(d)
        self.addto(d, a)

    def _store(self, d: str, t: str) -> None:
        self.clear(d)
        self.transfer(t, [d])

    def op_add(self, d: str, a: str, b: str) -> None:
        t = self.alloc()
        self.addto(t, a)
        self.addto(t, b)
        self._store(d, t)
        self.free(t)

    def op_sub(self, d: str, a: str, b: str) -> None:
        t = self.alloc()
        t2 = self.alloc()
        self.addto(t, a)
        self.addto(t2, b)
        L, E = self.fresh(), self.fresh()
        self.place(L)
        self.dec(t2, None, E)
        self.dec(t, L, L)
        self.place(E)
        self._store(d, t)
        self.free(t2)
        self.free(t)

    def op_mul(self, d: str, a: str, b: str) -> None:
        acc = self.alloc()
        ctr = self.alloc()
        self.addto(ctr, b)
        L, E = self.fresh(), self.fresh()
        self.place(L)
        self.dec(ctr, None, E)
        self.addto(acc, a)
        self.jmp(L)
        self.place(E)
        self.free(ctr)
        self._store(d, acc)
        self.free(acc)

    def op_divmod(self, q: str, r: str, a: str, b: str) -> None:
        assert q != r, "divmod needs two distinct destination registers"
        rem = self.alloc()
        quo = self.alloc()
        cnt = self.alloc()
        tb = self.alloc()
        self.addto(rem, a)
        OUTER, INNER, NEXTQ, UNDER = (self.fresh() for _ in range(4))
        self.place(OUTER)
        self.addto(tb, b)
        self.place(INNER)
        self.dec(tb, None, NEXTQ)
        self.dec(rem, None, UNDER)
        self.inc(cnt, INNER)
        self.place(NEXTQ)
        self.inc(quo)
        self.clear(cnt)
        self.jmp(OUTER)
        self.place(UNDER)
        self.transfer(cnt, [rem])
        self.clear(tb)
        self.free(tb)
        self.free(cnt)
        self._store(q, quo)
        self._store(r, rem)
        self.free(quo)
        self.free(rem)

    def op_jlt(self, a: str, b: str, L: str) -> None:
        ta = self.alloc()
        tb = self.alloc()
        self.addto(ta, a)
        self.addto(tb, b)
        LOOP, LT, GE = self.fresh(), self.fresh(), self.fresh()
        self.place(LOOP)
        self.dec(tb, None, GE)
        self.dec(ta, LOOP, LT)
        self.place(LT)
        self.clear(tb)
        self.jmp(L)
        self.place(GE)
        self.clear(ta)
        self.free(tb)
        self.free(ta)

    def op_jz(self, r: str, L: str) -> None:
        self.dec(r, None, L)
        self.inc(r)


def compile_program(prog: Program, cleanup: bool = True) -> Machine:
    """Compile IR to a primitive register machine.

    With ``cleanup=True`` (the default, required by the arithmetization) the
    unique HALT line is preceded by code that zeroes every register.
    """
    asm = _Asm()
    user_regs = prog.registers()
    HALT = "@HALT"
    for op in prog.ops:
        k = op[0]
        if k == "label":
            asm.place(op[1])
        elif k == "goto":
            asm.jmp(op[1])
        elif k == "set":
            asm.op_set(op[1], op[2])
        elif k == "copy":
            asm.op_copy(op[1], op[2])
        elif k == "add":
            asm.op_add(*op[1:])
        elif k == "sub":
            asm.op_sub(*op[1:])
        elif k == "mul":
            asm.op_mul(*op[1:])
        elif k == "divmod":
            asm.op_divmod(*op[1:])
        elif k == "inc":
            asm.inc(op[1])
        elif k == "dec":
            asm.dec(op[1], None, None)
        elif k == "jlt":
            asm.op_jlt(*op[1:])
        elif k == "jz":
            asm.op_jz(*op[1:])
        elif k == "halt":
            asm.jmp(HALT)
        else:
            raise ValueError(f"unknown IR op {op!r}")
        assert not asm.temps_in_use
    # falling off the end of the IR is a bug; make it an explicit self-loop guard
    asm.place(HALT)
    if cleanup:
        for r in user_regs:
            asm.clear(r)
    asm.halt()
    return _link(asm, user_regs + asm.temps_all, prog)


def _link(asm: _Asm, registers: List[str], prog: Program) -> Machine:
    lines = asm.lines
    n = len(lines)

    def resolve(t: Optional[str], i: int) -> int:
        return i + 1 if t is None else asm.label_pos[t]

    # 1. symbolic -> raw indices
    raw: List[Tuple] = []
    for i, ln in enumerate(lines):
        if ln[0] == "inc":
            raw.append(("inc", ln[1], resolve(ln[2], i)))
        elif ln[0] == "dec":
            raw.append(("dec", ln[1], resolve(ln[2], i), resolve(ln[3], i)))
        elif ln[0] == "jmp":
            raw.append(("jmp", resolve(ln[1], i)))
        else:
            raw.append(("halt",))
    for ln in raw:
        for t in ln[2:] if ln[0] != "jmp" else ln[1:]:
            if isinstance(t, int) and not (0 <= t < n):
                raise ValueError("jump past the end of the program")

    # 2. collapse jmp chains
    def follow(i: int) -> int:
        seen = set()
        while raw[i][0] == "jmp":
            if i in seen:
                raise ValueError("jmp cycle")
            seen.add(i)
            i = raw[i][1]
        return i

    keep = [i for i in range(n) if raw[i][0] != "jmp"]
    if follow(0) != 0:
        raise ValueError("program must not start with a jump")
    new_index = {old: k for k, old in enumerate(keep)}
    instrs = []
    for old in keep:
        ln = raw[old]
        if ln[0] == "inc":
            instrs.append(Inc(ln[1], new_index[follow(ln[2])]))
        elif ln[0] == "dec":
            instrs.append(Dec(ln[1], new_index[follow(ln[2])], new_index[follow(ln[3])]))
        else:
            instrs.append(Halt())
    labels = {}
    for name, pos in asm.label_pos.items():
        if not name.startswith("@") and pos < n:
            labels[name] = new_index[follow(pos)]
    m = Machine(instrs, registers, labels)
    m.validate()
    return m
