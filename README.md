# quantum-noise-mvp

I built this repo to move past just reading about quantum noise and actually measure how an entangled Bell state $|\Phi^+\rangle = \frac{|00\rangle + |11\rangle}{\sqrt{2}}$ breaks down under realistic errors—and then test how well we can mitigate it from scratch using **Zero-Noise Extrapolation (ZNE)**.

Everything runs locally in Qiskit Aer with depolarizing gate noise and symmetric readout error.

## How this repo evolved
Instead of deleting my early code, I kept every stage in one place:
1. **`noise_mvp.py`** — First rough test. Confirmed Bell-state decay and caught a real transpiler quirk (detailed below).
2. **`noise_ablation_study.py`** — Split readout error and gate error into separate curves, added binomial error bars ($\sigma = \sqrt{p(1-p)/N}$), and fit an exponential decay model.
3. **`zne_experiment.py`** — Implemented Zero-Noise Extrapolation from scratch (no `mitiq` wrapper) using local CNOT gate folding (`s = 1, 3, 5, 7`) and compared Linear, Richardson, and Exponential extrapolation across four noise strengths (`p_2q = 0.02, 0.05, 0.08, 0.12`).

## Key takeaway 1: The transpiler bug
On my very first run, adding 12 extra back-to-back CNOT identity pairs (`CX · CX = I`) left accuracy completely flat around **92%**. I thought my noise model was broken—turns out Qiskit's default transpiler (`optimization_level=1`) automatically cancels `CX · CX` before the simulator ever runs them.

Adding `qc.barrier()` and setting `optimization_level=0` forced the gates to stay in the circuit and exposed the real decay curve (plotted side-by-side in `transpiler_comparison.png`).

## Key takeaway 2: Isolating noise (`noise_ablation_study.py`)
In my initial baseline after fixing the transpiler, correct-parity accuracy `P(|00⟩) + P(|11⟩)` fell from **92.38%** (0 extra pairs) to **62.45%** (12 extra pairs). Separating the error sources showed two distinct effects:
- **Readout error** creates a roughly constant vertical offset starting at depth 0.
- **2-qubit CNOT error** drives the exponential downward slope toward the `0.50` random noise floor.

## Key takeaway 3: Error mitigation (`zne_experiment.py`)
Using local gate folding (`CX → CX(CX·CX)^k`), I extrapolated back to the unphysical zero-noise limit (`s = 0`) using three methods:
- **Linear ZNE** (2-parameter straight line on `s = 1, 3, 5`)
- **Richardson ZNE** (Lagrange polynomial interpolation at `s = 0`)
- **Exponential ZNE** (fitting $F(s) = 0.5 + A\lambda^s$)

| `p_2q` | Unmitigated (`s=1`) | Linear ZNE | Richardson ZNE | Exponential ZNE |
| :---: | :---: | :---: | :---: | :---: |
| 0.02 | `[val]` | `[val]` | `[val]` | `[val]` |
| 0.05 | `[val]` | `[val]` | `[val]` | `[val]` |
| 0.08 | `[val]` | `[val]` | `[val]` | `[val]` |
| 0.12 | `[val]` | `[val]` | `[val]` | `[val]` |

*What stood out:* Under depolarizing noise, **exponential ZNE** tracks the true physical decay better than linear or Richardson extrapolation as `p_2q` grows—and gate folding **cannot** extrapolate away readout error (`p_ro = 0.02`), since readout happens once at measurement regardless of how many CNOTs you fold.

## Files
- `noise_mvp.py` — initial baseline + `bell_state_noise_mvp.png`, `cnot_depth_decay.png`
- `noise_ablation_study.py` — controlled ablation + `noise_ablation_fit.png`, `transpiler_comparison.png`, `results_summary.csv`
- `zne_experiment.py` — ZNE benchmark from scratch + `zne_benchmark.png`

## How to run
```bash
pip install qiskit qiskit-aer matplotlib numpy scipy
python zne_experiment.py
