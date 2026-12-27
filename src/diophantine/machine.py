"""Minsky-style register machines (the bottom layer of the construction).

A machine is a list of primitive instructions numbered 0..L-1:

    INC r -> m              add 1 to register r, go to line m
    DEC r -> m | n          if r > 0: subtract 1 and go to m, else go to n
    HALT

Execution starts at line 0 with every register equal to 0.  Machines produced
by :mod:`diophantine.compiler` have exactly one HALT line and clear every
register before reaching it (the arithmetization relies on both facts).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class Inc:
    reg: str
    next: int


@dataclass(frozen=True)
class Dec:
    reg: str
    next_nonzero: int
    next_zero: int


@dataclass(frozen=True)
class Halt:
    pass


Instr = Inc | Dec | Halt


@dataclass
class Machine:
    instrs: List[Instr]
    registers: List[str]
    labels: Dict[str, int]  # informative: IR label -> line number

    @property
    def halt_line(self) -> int:
        hs = [i for i, ins in enumerate(self.instrs) if isinstance(ins, Halt)]
        if len(hs) != 1:
            raise ValueError(f"machine must have exactly one HALT, found {len(hs)}")
        return hs[0]

    def validate(self) -> None:
        L = len(self.instrs)
        regs = set(self.registers)
        self.halt_line  # noqa: B018 - raises if malformed
        for i, ins in enumerate(self.instrs):
            if isinstance(ins, Inc):
                assert ins.reg in regs and 0 <= ins.next < L, (i, ins)
            elif isinstance(ins, Dec):
                assert ins.reg in regs, (i, ins)
                assert 0 <= ins.next_nonzero < L and 0 <= ins.next_zero < L, (i, ins)
        assert not isinstance(self.instrs[0], Halt), "line 0 must not be HALT"

    # ----------------------------------------------------------- simulation
    def run(
        self,
        max_steps: int,
        record: bool = False,
        regs: Optional[Dict[str, int]] = None,
        stop_at_line: Optional[int] = None,
        stop_count: int = 1,
    ) -> "RunResult":
        """Run for at most ``max_steps`` steps.

        ``stop_at_line``/``stop_count`` stop just before the ``stop_count``-th
        *entry* into a line (re-executing a line from itself, as in a clearing
        loop, does not count as a new entry).

        With ``record=True`` the full trace ``[(line, (r_1, ..., r_R)), ...]``
        is returned (one entry per time step, the last one being the final
        configuration).
        """
        names = self.registers
        idx = {r: k for k, r in enumerate(names)}
        vals = [0] * len(names)
        if regs:
            for r, v in regs.items():
                vals[idx[r]] = v
        code: List[Tuple[int, int, int, int]] = []  # (kind, reg, a, b)
        for ins in self.instrs:
            if isinstance(ins, Inc):
                code.append((0, idx[ins.reg], ins.next, 0))
            elif isinstance(ins, Dec):
                code.append((1, idx[ins.reg], ins.next_nonzero, ins.next_zero))
            else:
                code.append((2, 0, 0, 0))
        trace: List[Tuple[int, Tuple[int, ...]]] = []
        line = 0
        prev = -1
        steps = 0
        seen = 0
        while True:
            if record:
                trace.append((line, tuple(vals)))
            kind, r, a, b = code[line]
            if kind == 2:
                return RunResult(True, steps, line, dict(zip(names, vals)), trace)
            if stop_at_line is not None and line == stop_at_line and prev != line:
                seen += 1
                if seen >= stop_count:
                    return RunResult(False, steps, line, dict(zip(names, vals)), trace)
            if steps >= max_steps:
                return RunResult(False, steps, line, dict(zip(names, vals)), trace)
            prev = line
            if kind == 0:
                vals[r] += 1
                line = a
            elif vals[r]:
                vals[r] -= 1
                line = a
            else:
                line = b
            steps += 1

    def listing(self) -> str:
        width = len(str(len(self.instrs) - 1))
        inv: Dict[int, List[str]] = {}
        for name, ln in self.labels.items():
            inv.setdefault(ln, []).append(name)
        out = []
        for i, ins in enumerate(self.instrs):
            if isinstance(ins, Inc):
                body = f"INC {ins.reg} -> {ins.next}"
            elif isinstance(ins, Dec):
                body = f"DEC {ins.reg} -> {ins.next_nonzero} | {ins.next_zero}"
            else:
                body = "HALT"
            tag = f"   ; {', '.join(sorted(inv[i]))}" if i in inv else ""
            out.append(f"{i:>{width}}: {body}{tag}")
        return "\n".join(out)

    def stats(self) -> Dict[str, int]:
        return {
            "lines": len(self.instrs),
            "registers": len(self.registers),
            "inc_lines": sum(isinstance(i, Inc) for i in self.instrs),
            "dec_lines": sum(isinstance(i, Dec) for i in self.instrs),
        }


@dataclass
class RunResult:
    halted: bool
    steps: int
    line: int
    registers: Dict[str, int]
    trace: Sequence[Tuple[int, Tuple[int, ...]]]
