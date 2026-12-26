# quantum-noise-mvp

I built this repo to actually see how quantum noise breaks an entangled state instead of just reading about it in textbooks. The circuit is simple: a 2-qubit Bell state $|\Phi^+\rangle = \frac{|00\rangle + |11\rangle}{\sqrt{2}}$, run locally in Qiskit Aer with depolarizing gate noise and readout error.

## Why I kept both versions
- **`noise_mvp.py`** was my first rough test. It ran fast and made decent plots, but looking back it was way too basic—no error bars, no fit, and one big bug (explained below).
- **`noise_ablation_study.py`** is the upgraded version where I tried to actually isolate what causes the error and measure it properly.

## What I tested
Instead of lumping all noise together, I ran four setups with `2048` shots each and binomial error bars ($\sigma = \sqrt{p(1-p)/N}$):
1. **Readout error only** (`p_ro = 0.03`)
2. **Gate error only** (`p_1q = 0.01`, `p_2q = 0.05`)
3. **Combined noise** (both at once)
4. **Transpiler check** (default `optimization_level=1` vs. `optimization_level=0` with `qc.barrier()`)

I added back-to-back CNOT identity pairs (`CX · CX = I`) at depths `d = [0, 2, 4, 6, 8, 12, 16]`. On an ideal quantum computer, those extra gates shouldn't change anything at all. On a noisy one, every pair should push the correct-parity rate `P(|00⟩) + P(|11⟩)` down toward `0.50` (a random coin flip).

## The bug that taught me something
On my very first run, my accuracy stayed completely flat around **92%** from 0 pairs all the way to 12 pairs. I thought my noise model was broken.

Turns out Qiskit's default transpiler is smart enough to see `CX · CX = I` and delete the extra gates before the simulator ever runs them. Adding `qc.barrier()` and setting `optimization_level=0` stopped it from simplifying the circuit and exposed the real decay curve—I plotted both side by side in `transpiler_comparison.png`.

## Results
In my original `noise_mvp.py` run (after turning off optimization), correct-parity accuracy dropped from **92.38%** at 0 extra pairs down to **62.45%** at 12 pairs.

From `noise_ablation_study.py` (`results_summary.csv`):
- **Readout error only** shifts the curve down by a roughly constant offset, while **2-qubit CNOT error** drives the downward slope as depth increases.
- Fitting $F(d) = A \cdot \lambda^d + 0.5$ to the combined noise curve gave:
  - **Decay factor ($\lambda$):** `[PASTE FROM TERMINAL]`
  - **Effective error per CNOT pair ($1 - \lambda$):** `[PASTE FROM TERMINAL]`
  - **$R^2$:** `[PASTE FROM TERMINAL]`

## Files
- `noise_mvp.py` — first baseline script + original PNGs (`bell_state_noise_mvp.png`, `cnot_depth_decay.png`)
- `noise_ablation_study.py` — ablation study, error bars, exponential fit, and transpiler comparison
- `noise_ablation_fit.png` — separated noise curves with the fitted decay
- `transpiler_comparison.png` — flat optimized run vs. true decay curve
- `results_summary.csv` — raw numbers and `1σ` uncertainties for every point

## How to run it
```bash
pip install qiskit qiskit-aer matplotlib numpy scipy
python noise_ablation_study.py
