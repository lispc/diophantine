# Register machines and the compiler

## The machine model

A Minsky register machine has finitely many registers holding natural numbers, and a numbered list of instructions:

| instruction | effect |
|---|---|
| `INC r → m` | r := r + 1, go to line m |
| `DEC r → m \| n` | if r > 0: r := r − 1 and go to m; else go to n |
| `HALT` | stop |

Execution starts at line 0 with every register equal to 0. The arithmetization (Layer 1) needs three properties, and `Machine.validate()` together with the compiler guarantee them:

1. there is **exactly one** `HALT` line;
2. line 0 is not `HALT`;
3. **every register is 0** when `HALT` is reached. The register-update equation E8 forces the last digit to 0, so a machine that halts with a non-zero register would have no solution.

`Machine.run()` is a plain simulator, used by the tests and for building witnesses. It can record the full trace `(line_t, registers_t)`, and it can stop at the k-th *entry* into a line. Re-executing a line from itself, as a clearing loop does, does not count as a new entry.

## The IR

Programs are written in a small IR (`src/diophantine/compiler.py`) on named, unbounded registers:

| op | meaning | primitive lines | temporaries |
|---|---|---|---|
| `set r k` | r := k | 1 + k | 0 |
| `copy d a` | d := a | 6 | 1 |
| `add d a b` | d := a + b | 13 | 2 |
| `sub d a b` | d := max(a − b, 0) | 15 | 3 |
| `mul d a b` | d := a · b | 14 | 3 |
| `divmod q r a b` | q, r := a div b, a mod b (b > 0) | 24 | 5 |
| `inc r`, `dec r` | ±1 (dec saturates at 0) | 1 | 0 |
| `jlt a b L` | if a < b goto L | 14 | 3 |
| `jz r L` | if r = 0 goto L | 2 | 0 |
| `goto L`, `label L` | control flow | 0 (folded away) | 0 |
| `halt` | stop | shared cleanup block | 0 |

Registers may alias freely; for example, `mul x x x` squares x. The same IR can be:

- **interpreted** with Python integers by `interpret()`. This is fast enough to run the RH program up to δ(n) = 8640 (n = 6).
- **compiled** to a primitive machine by `compile_program()`.

## Macro expansion

Every IR operation expands to a fixed pattern. Its temporaries (`tmp0`, `tmp1`, …) are zero on entry and on exit, so they are shared between operations. Temporaries are allocated stack-wise, so nested helpers never collide. The building blocks:

```
clear r:              L: DEC r -> L | next

transfer src -> d1,d2 (d += src, src := 0):
                      L: DEC src -> L1 | E
                     L1: INC d1
                         INC d2 -> L
                      E: ...

addto t, a  (t += a, a preserved; uses tmp):
                      transfer a -> t, tmp
                      transfer tmp -> a
```

The arithmetic operations build on these:

- **`mul d a b`**: copy b into a counter, then run `addto acc, a` once per unit of the counter, then move `acc` into d.
- **`divmod q r a b`**: repeated subtraction with an undo counter. Each round copies b into `tb`, then decrements `tb` and `rem` together, counting in `cnt`.
  - If `tb` runs out first, one full b was subtracted: `quo += 1`, `cnt := 0`, start the next round.
  - If `rem` runs out first, the remainder was smaller than b: put `cnt` back into `rem` and stop.
- **`jlt a b L`**: copy both, decrement them in lockstep, and branch on which one runs out first.

## Linking

The assembler emits symbolic lines with labels. `None` means "fall through to the next line". There is also a pseudo-instruction `jmp L`. Linking:

1. resolves labels and fall-throughs to indices;
2. collapses `jmp` chains: every reference to a `jmp` line is redirected to its final target, and `jmp` cycles are rejected;
3. drops the `jmp` lines and renumbers.

So `goto` costs no lines at all. The IR `halt` becomes a jump to a single cleanup block that runs `clear r` for every program register, followed by the unique `HALT`.

## Resulting machines

| | lines | INC | DEC | registers |
|---|---|---|---|---|
| Goldbach | 213 | 101 | 111 | 14 (9 program + 5 temporaries) |
| Riemann | 460 | 222 | 237 | 26 (21 program + 5 temporaries) |

The full listings are in `equations/*/machine.txt`. Each line that starts an IR label is annotated with it, e.g. `; next_N`.

## Testing the compiler

`tests/test_compiler.py`:

- runs every operation on all small inputs (including every aliasing pattern), comparing the compiled machine with the interpreter;
- checks that all temporaries return to 0;
- runs 60 random straight-line programs;
- checks branch semantics, and that cleanup leaves every register at zero with a single HALT.

`tests/test_programs.py` compares the whole compiled programs with the interpreter at loop boundaries: Goldbach for N up to 32, Riemann for n up to 4.
