# quantum-noise-mvp

> I simulated depolarizing and readout noise on a Bell state in Qiskit Aer, caught a default transpiler bug (`optimization_level=1`) that was silently deleting `CX · CX` identity pairs, and built Zero-Noise Extrapolation (ZNE) from scratch. At `p_2q = 0.12`, exponential ZNE lifted correct-parity accuracy from `0.8997` to `0.9515`, though gate folding cannot remove the readout-error floor.
>
> **[Read the full write-up on Quantum Data Diaries](https://quantumdatadiaries.substack.com/p/quantum-data-diaries-1?r=90n156&utm_campaign=post&utm_medium=web&showWelcomeOnShare=true)**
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
| 0.02 | 0.9580 | 0.9665 | 0.9773 | 0.9660 |
| 0.05 | 0.9380 | 0.9575 | 0.9604 | 0.9599 |
| 0.08 | 0.9258 | 0.9504 | 0.9728 | 0.9631 |
| 0.12 | 0.8997 | 0.9375 | 0.9458 | 0.9515 |

*What stood out:* All three ZNE methods recovered significant signal (at `p_2q = 0.12`, **Exponential ZNE** recovered **0.9515** vs. **0.8997** unmitigated), while **Richardson extrapolation** was more sensitive to shot-noise variance (jumping to **0.9728** at `p_2q = 0.08`). Notably, every curve plateaus below `1.00` (~`0.96`) because gate folding **cannot** extrapolate away **readout error** (`p_ro = 0.02`), which happens once at measurement regardless of how many CNOTs you fold.

## Files
- `noise_mvp.py` — initial baseline + `bell_state_noise_mvp.png`, `cnot_depth_decay.png`
- `noise_ablation_study.py` — controlled ablation + `noise_ablation_fit.png`, `transpiler_comparison.png`, `results_summary.csv`
- `zne_experiment.py` — ZNE benchmark from scratch + `zne_benchmark.png`

## How to run
```bash
pip install qiskit qiskit-aer matplotlib numpy scipy
python zne_experiment.py
