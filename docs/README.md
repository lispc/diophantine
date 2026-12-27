# Documentation

| Document | What it covers |
|---|---|
| [criteria.md](criteria.md) | The exact arithmetic statements that are encoded: Goldbach, and the Davis–Matiyasevich–Robinson form of the Riemann hypothesis. Includes the integer version and a table of small values. |
| [register-machines.md](register-machines.md) | The IR, the Minsky machine model, how each IR operation compiles to INC/DEC (instruction counts and temporaries), linking and cleanup. |
| [arithmetization.md](arithmetization.md) | Layer 1, step by step, with a fully worked 3-line example showing every unknown's digits. |
| [gadgets.md](gadgets.md) | Layers 2 and 3: merging dominations, Lucas' theorem, the binomial gadget, Pell equations and the power gadget, with concrete witnesses. |
| [construction.md](construction.md) | Compact soundness/completeness proofs for all layers. |
| [reading-the-output.md](reading-the-output.md) | File formats under `equations/`, variable naming conventions, and how to load the polynomials into Python / SymPy / other tools. |
| [verification.md](verification.md) | What the test suite checks, mapped to the claims it supports, and what cannot be tested. |
| [compression.md](compression.md) | Roadmap: ideas for making the polynomials smaller (fewer unknowns, lower degree), with expected gains. |

Suggested reading order: criteria → register-machines → arithmetization → gadgets → construction.
