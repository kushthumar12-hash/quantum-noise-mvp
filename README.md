# Quantum Noise MVP (Qiskit Aer Baseline)

A local Python experiment modeling gate and readout noise on a 2-qubit Bell state $|\Phi^+\rangle = \frac{|00\rangle + |11\rangle}{\sqrt{2}}$ and measuring how error accumulates with circuit depth.

## Noise Model Parameters
- **1-qubit depolarizing error (`h`):** `p = 0.01`
- **2-qubit depolarizing error (`cx`):** `p = 0.05`
- **Readout error:** `0.03` bit-flip probability per qubit
- **Shots:** `2048` per circuit

## Results

### 1. Bell State — Ideal vs. Noisy (`bell_state_noise_mvp.png`)
Compares ideal statevector probabilities (`|00⟩`, `|11⟩`) against noisy Aer output showing spillover into `|01⟩` and `|10⟩`.

### 2. CNOT Depth Sweep (`cnot_depth_decay.png`)
Appends back-to-back CNOT identity pairs (`CX · CX = I`) with `qc.barrier()` and `optimization_level=0` to prevent Qiskit's transpiler from cancelling the gates before simulation.

| Extra CNOT Pairs | Correct-Parity Rate (`\|00⟩ + \|11⟩`) |
| :---: | :---: |
| 0 | 92.38% |
| 2 | 85.11% |
| 4 | 76.61% |
| 6 | 72.27% |
| 8 | 68.31% |
| 12 | 62.45% |

## How to Run
```bash
pip install qiskit qiskit-aer matplotlib numpy
python noise_mvp.py
