# Engineering Technical Notes

## TN-2026-01: Verifying Small Aerospace Analysis Codes

**[Read the note (PDF)](verification-note.pdf)** · [Markdown source](verification-note.md)

This note looks at how to tell whether engineering analysis code is correct. It verifies three codes I wrote against exact solutions, classical theory and published data. It then tests the test suites by planting 15 known bugs and recording which tests catch them.

| Code | Verified against | Observed order |
|---|---|---|
| [airfoil-panel-method](https://github.com/fachesamson-bit/airfoil-panel-method) | Cylinder exact solution, thin-airfoil theory | 1.08 (lift) |
| [wing-beam-fem](https://github.com/fachesamson-bit/wing-beam-fem) | Exact cantilever deflection and frequencies | 3.98 to 4.10 (frequencies) |
| [aircraft-performance](https://github.com/fachesamson-bit/aircraft-performance) | ISA tables, closed-form optima, ODE simulation | not applicable |

![Fault injection results](figures/fault_injection.png)

### Key findings

- The first test suites (48 tests) caught 13 of 15 planted bugs.
- Both misses were bugs that kept the code consistent with itself: a Kutta-condition error whose effect fades with mesh refinement, and a dropped Oswald factor that every formula shared.
- Two targeted tests fixed both gaps: one checks the imposed boundary condition directly in the solution, the other compares against a hand calculation. The final 51 tests caught all 15.
- Practical rule for reviewing engineering code, including AI-generated code: every important result needs at least one test that compares the code with something outside it.

### Reproduce

Clone all four repositories into the same folder, then:

```bash
pip install numpy scipy matplotlib pytest
cd engineering-technical-notes
python scripts/fault_injection.py ..
```

The script copies each project to a temporary folder, plants one bug at a time, runs its tests, and writes `figures/fault_injection.json`. Results of both rounds are saved in `figures/`.

To rebuild the PDF: `pandoc verification-note.md -o verification-note.pdf --pdf-engine=xelatex`.

Author: Samson Kehinde Fache · December 2026
