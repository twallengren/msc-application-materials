# Java IRR case study

Two period-IRR solvers in Java 21, a historical one and an optimised one, the eleven cumulative changes that connect them, JMH benchmarks in three layers plus thread scaling, and a [report](report/report.pdf) ([LaTeX source](report/report.tex)): nine pages that open with a summary of the improvements and results and then take the changes one at a time, each with its equation and measured effect, followed by an appendix of full tables. The [specification](approved-plan.md) fixes both designs and the measurement rules.

Both solvers are reconstructions of production solvers at the company where I work: the historical one was in production when the work began, and the optimised one reconstructs the redesign that replaced it. The repository contains no production code, and no production system was timed.

## Build and run

Install JDK 21. The Maven wrapper downloads Maven on first use; dependencies and plugins are pinned.

```sh
./mvnw -B clean verify
java -cp benchmarks/target/benchmarks.jar org.example.irr.Demo
```

```java
import java.time.LocalDate;
import java.util.List;
import org.example.irr.*;

var flows = List.of(
    new Cashflow(LocalDate.of(2024, 1, 1), -1_000.0),
    new Cashflow(LocalDate.of(2024, 7, 1),    200.0),
    new Cashflow(LocalDate.of(2025, 1, 1),    900.0)
);
IrrResult result = Irr.solve(flows, SolverStrategy.OPTIMIZED);

// Reuse a prepared input, or run any stage of the ladder:
var prepared = Irr.prepare(flows, Irr.Stage.LOG_NEWTON);
IrrResult again = Irr.solve(prepared);
```

Flows must be in non-decreasing date order. Zero amounts are skipped. Rates cover the period from the first to the last non-zero flow in actual calendar days. **They are not annualised.** Four cases are decided before any search: no non-zero flows (rate 0), no contributions (+infinity), no distributions (−100%), all flows on one day (simple return).

## The two solvers

**Historical** (`org.example.irr.historical`). Three passes over `LocalDate` flows build a boxed list of `(amount, time)` pairs. NPV is `sum(C * Math.pow(1 + r, -t))`. The cascade is Commons Math Brent (tolerance `1e-6`, 200 evaluations, Dietz guess, result rounded down to six decimals) on `[0, 1000]` or `[-0.999, 0]`; then Commons Newton from 10% with automatic differentiation (200 evaluations); then a −100% fallback; then Brent in `x = 1/(1+r)`.

**Optimised** (`org.example.irr`). One pass builds primitive arrays on integer days. NPV is evaluated in `phi = log(1 + r)` by a multiplicative recurrence over day gaps: at most two `exp` calls per evaluation, FMA accumulation, a reverse walk for negative phi, and integer powers from a table built once per evaluation (written-out powers on daily schedules). An existence analysis derives analytic bounds and decides between zero, no solution, or a search direction. With a guaranteed root, Newton runs from a Padé-first guess waterfall for at most 30 iterations, then Brent on the analytic bracket; otherwise Newton runs alone for at most 200. A Newton step that lands beyond the analytic bounds is replaced by Newton steps on `log(P/N)`, where `P` and `N` are the discounted sums of the positive and negative amounts.

## The ladder

`Irr.solve(flows, Irr.Stage.X)` runs any of twelve cumulative stages. `SolverStrategy.HISTORICAL` selects the historical solver (L0) and `SolverStrategy.OPTIMIZED` the optimised one (L11).

| Stage | Change from the previous stage |
|---|---|
| L0 `HISTORICAL` | the historical solver |
| L1 `PRIMITIVE_ARRAYS` | same cascade on the single-pass array digest |
| L2 `ANALYTIC_DERIVATIVE` | Newton uses the analytic derivative, not automatic differentiation |
| L3 `PHI_DIRECT` | search in phi, one `exp` per flow |
| L4 `INCREMENTAL` | gap recurrence and reverse path, plain square-and-multiply powers |
| L5 `SMALL_POWERS` | written-out powers 0 to 7 |
| L6 `ANALYTIC_BOUNDS` | existence analysis, Brent on the analytic bracket |
| L7 `NEWTON_FIRST` | Newton first (30), Brent as fallback |
| L8 `PADE_GUESS` | Padé(1,1) guess |
| L9 `POWER_TABLE` | integer powers from a table built by squaring (skipped on daily schedules) |
| L10 `TRUSTED_GUESS` | Padé guess and Newton root used whatever the direction |
| L11 `LOG_NEWTON` | a Newton step beyond the analytic bounds switches to steps on `log(P/N)` |

Side effects bundled into L3, L4, L6 and L7 are listed in the specification and the report.

## Results in brief

Measured on one machine (Intel Xeon W-2140B, 8 cores, JDK 21.0.9), 256 daily flows unless stated. Full tables, confidence intervals and limitations are in the report.

| Layer | Historical (L0) | Optimised (L11) | Ratio |
|---|---|---|---|
| One NPV value, 365 daily flows | 6.46 µs | 0.379 µs | 17.1× |
| One NPV value and derivative, 365 daily flows | 55.7 µs (automatic differentiation) | 0.461 µs | 121× |
| Preparation | 9.97 µs | 3.71 µs | 2.7× |
| Solve, prepared, `standard` | 26.4 µs | 1.11 µs | 23.8× |
| Solve, prepared, `wide` | 70.2 µs | 1.44 µs | 48.6× |
| Solve, prepared, `signflips` | 49.1 µs | 1.26 µs | 39.0× |
| Solve, prepared, `standard`, irregular gaps | 26.1 µs | 1.23 µs | 21.2× |
| Solve, dated (preparation included), `standard` | 34.4 µs | 5.04 µs | 6.8× |

Where outcomes change, no ratio is quoted:

- `extreme-positive` (root above the historical bracket): historical returns 48 of 64 roots at 2.5 ms each; optimised returns 64 at 3.2 µs.
- `extreme-negative` (root below the bracket): historical returns its −100% fallback for all 64 after 2.6 ms; optimised returns 64 roots at 2.7 µs in about five evaluations.
- `dominance` (no root): historical fails after 2.7 ms; optimised proves there is no solution in 17 ns.

Further results:

- **Irregular gaps.** The same gaps cost 1.4 µs per evaluation in ascending order and 4.3 µs in random order, so about two thirds of the cost of written-out integer powers is unpredictable branching. The power table takes 0.31 µs in either order. Hardware counters were not read.
- **Far-negative roots.** Newton's first step on the NPV overshoots by orders of magnitude and uses all 30 iterations before Brent runs (43 evaluations). The log-form step detects the overshoot from the analytic bound and converges in about five.
- **Threads.** Independent solves on 16 hardware threads reach 11.7 million per second for the optimised solver (13.1× one thread) and 0.36 million for the historical one (8.8×).

Against two open-source libraries (normalised amounts, default settings):

- `org.decampo:xirr` takes 41–69 µs; the optimised solver is 7.9× to 11.9× faster on dated input. On raw amounts spanning 1e-6 to 1e6 its absolute tolerance makes 2 of 64 irregular inputs per class fail after 10,000 iterations.
- Apache POI `Irr` (daily schedule only, prebuilt array) takes 39–96 µs with its default guess and 2.9 µs from a zero guess. That is faster than the optimised solver on dated input (5.1 µs, of which 3.9 µs is the digest) and 2.7× slower than the optimised solver on prepared input (1.1 µs).

## Input classes

Generator v3, `Synthetic.corpusCase`; schedules are daily, weekly, calendar-monthly and irregular (gaps of 1–40 days), plus a fixed 37-day gap and the irregular gaps sorted ascending for the gap-order experiment.

| Class | Construction |
|---|---|
| `standard` | one contribution then distributions, phi in [-0.3, 0.5) |
| `wide` | as standard, phi in [-2, 2) |
| `jcurve` | contributions over the first eighth of the flows, then distributions |
| `signflips` | later amounts flip sign with probability 25–50%; uniqueness not assumed |
| `extreme-positive` | phi in [7.5, 30): rate above 1000 |
| `extreme-negative` | phi in [-30, -7.5): rate below −0.999 |
| `dominance`, `excluded` | no root; `excluded` is a terminal case and is not timed |

## Tests

168 tests from 91 test methods (one disabled, recording a known limitation): the historical cascade step by step, every stage on every class, schedule and size (`StressTest`), old-versus-new parity (`ParityTest`), and an independent 60-digit residual check of returned roots. An early stage failing on a hard class is a recorded outcome.

## Reproduce the study

```sh
./mvnw -B clean verify
scripts/study.sh smoke    # every benchmark, stage and class; no speed claims
scripts/study.sh full     # about two and a half hours; run with nothing else using the CPU
```

The full study has 298 configurations: `KernelBench` (one NPV evaluation, including the gap-order experiment), `PrepBench` (preparation), `LadderBench` (twelve stages on seven classes, prepared; L0, L8 and L11 dated; schedules, seeds and sizes) `ScalingBench` (throughput on 1 to 16 threads) and `LibraryBench` (L0 and L11 against `org.decampo:xirr` 1.2 and Apache POI 6.0.0 `Irr`; `scripts/study.sh library` runs this group alone). Settings: 3 forks, 5 × 1 s warmup, 5 × 1 s measurement, `-prof gc`, 64 inputs per invocation. The script waits for a load average below 3 before each group and runs from a private copy of the jar. `LadderDiagnostics` then writes untimed per-input outcomes to `results/diagnostics.csv`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r scripts/requirements.txt
.venv/bin/python scripts/verify_evidence.py
.venv/bin/python scripts/analyze.py
.venv/bin/python scripts/illustrations.py
cd report && latexmk -pdf -interaction=nonstopmode -halt-on-error report.tex
```

`verify_evidence.py` checks run settings, record counts, load averages and every diagnostic outcome. `analyze.py` regenerates all tables, macros and data figures in `report/generated/` from the raw JSON; `illustrations.py` draws the flowchart and the existence sketch. See [results/README.md](results/README.md) for the evidence map and [report/BUILD.md](report/BUILD.md) for the report build.

Java formatting is checked during Maven validation; `./mvnw spotless:apply` repairs it.
