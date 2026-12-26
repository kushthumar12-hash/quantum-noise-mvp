import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error

# --- Configuration ---
SHOTS = 4096
P_1Q = 0.005
P_RO = 0.02
NOISE_LEVELS = [0.02, 0.05, 0.08, 0.12]
SCALE_FACTORS = np.array([1, 3, 5, 7])  # Odd integers: s = 1 + 2k folded CNOTs


def build_noise_model(p1, p2, p_ro):
    nm = NoiseModel()
    if p1 > 0:
        nm.add_all_qubit_quantum_error(depolarizing_error(p1, 1), ["h"])
    if p2 > 0:
        nm.add_all_qubit_quantum_error(depolarizing_error(p2, 2), ["cx"])
    if p_ro > 0:
        nm.add_all_qubit_readout_error(
            ReadoutError([[1 - p_ro, p_ro], [p_ro, 1 - p_ro]])
        )
    return nm


def run_folded_bell(sim, scale_factor, shots=SHOTS):
    """Bell state with CNOT gate folding: CX -> CX (CX CX)^k where scale_factor = 1 + 2k."""
    k = (scale_factor - 1) // 2
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    for _ in range(k):
        qc.barrier()
        qc.cx(0, 1)
        qc.barrier()
        qc.cx(0, 1)
    qc.measure_all()

    counts = (
        sim.run(transpile(qc, sim, optimization_level=0), shots=shots)
        .result()
        .get_counts()
    )
    p = (counts.get("00", 0) + counts.get("11", 0)) / shots
    sigma = np.sqrt(p * (1 - p) / shots)
    return p, sigma


def richardson_extrapolate(scales, values):
    """Lagrange interpolation at x = 0 (exact Richardson extrapolation)."""
    total = 0.0
    for i in range(len(scales)):
        coeff = 1.0
        for j in range(len(scales)):
            if i != j:
                coeff *= (0.0 - scales[j]) / (scales[i] - scales[j])
        total += coeff * values[i]
    return total


def exp_model(s, A, lam):
    return 0.5 + A * (lam ** s)


# --- Run ZNE Across Noise Regimes ---
summary_rows = []
print("=== Zero-Noise Extrapolation (ZNE) Benchmark ===")
print(f"{'p_2q':>6} | {'Unmitig.':>9} | {'Linear':>8} | {'Richardson':>10} | {'Exp ZNE':>8}")
print("-" * 55)

fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), dpi=180)
colors = ["#1a73e8", "#34a853", "#f9ab00", "#d93025"]

for idx, p2 in enumerate(NOISE_LEVELS):
    sim = AerSimulator(noise_model=build_noise_model(P_1Q, p2, P_RO))
    vals, errs = [], []
    for s in SCALE_FACTORS:
        p, sig = run_folded_bell(sim, int(s))
        vals.append(p)
        errs.append(sig)
    vals = np.array(vals)
    errs = np.array(errs)

    # 1. Unmitigated (scale s = 1)
    unmit = vals[0]

    # 2. Linear ZNE (fit first 3 scales for stability)
    lin_coeffs = np.polyfit(SCALE_FACTORS[:3], vals[:3], 1)
    lin_zne = lin_coeffs[1]  # intercept at s = 0

    # 3. Richardson Extrapolation (exact polynomial at s = 0)
    rich_zne = richardson_extrapolate(SCALE_FACTORS[:3], vals[:3])

    # 4. Exponential ZNE (physically motivated for depolarizing noise)
    popt, _ = curve_fit(
        exp_model, SCALE_FACTORS, vals, p0=[0.45, 0.9], sigma=errs, maxfev=5000
    )
    exp_zne = exp_model(0.0, *popt)

    summary_rows.append((p2, unmit, lin_zne, rich_zne, exp_zne))
    print(f"{p2:6.2f} | {unmit:9.4f} | {lin_zne:8.4f} | {rich_zne:10.4f} | {exp_zne:8.4f}")

    # Plot Left: Folded Curves + Extrapolation to s = 0
    s_smooth = np.linspace(0, 7.2, 200)
    axes[0].errorbar(
        SCALE_FACTORS, vals, yerr=errs, fmt="o", capsize=3, color=colors[idx],
        label=f"p_2q = {p2:.2f}"
    )
    axes[0].plot(s_smooth, exp_model(s_smooth, *popt), "--", color=colors[idx], alpha=0.8)

# Format Left Plot
axes[0].axvline(0, color="black", linestyle="-", linewidth=0.9, alpha=0.5)
axes[0].axhline(1.0, color="gray", linestyle=":", linewidth=1.1, label="Ideal target (1.00)")
axes[0].axhline(0.5, color="lightgray", linestyle=":", linewidth=1.0)
axes[0].set_xlabel("Noise Scale Factor (s = 1 + 2k folded CNOTs)", fontsize=10.5)
axes[0].set_ylabel("Correct-Parity Rate  P(|00⟩)+P(|11⟩)", fontsize=10.5)
axes[0].set_title("Circuit Folding & Exponential ZNE to s = 0", fontsize=11.5, fontweight="bold")
axes[0].set_xlim(-0.3, 7.4)
axes[0].set_ylim(0.45, 1.05)
axes[0].legend(fontsize=8.5, loc="lower left")
axes[0].grid(True, linestyle="--", alpha=0.35)

# Plot Right: Error Mitigation Comparison vs Noise Strength
p2_arr = np.array([r[0] for r in summary_rows])
unmit_arr = np.array([r[1] for r in summary_rows])
lin_arr = np.array([r[2] for r in summary_rows])
rich_arr = np.array([r[3] for r in summary_rows])
exp_arr = np.array([r[4] for r in summary_rows])

axes[1].plot(p2_arr, unmit_arr, "o-", color="#5f6368", label="Unmitigated (s=1)")
axes[1].plot(p2_arr, lin_arr, "s--", color="#1a73e8", label="Linear ZNE")
axes[1].plot(p2_arr, rich_arr, "^--", color="#f9ab00", label="Richardson ZNE")
axes[1].plot(p2_arr, exp_arr, "D-", color="#d93025", linewidth=2, label="Exponential ZNE")
axes[1].axhline(1.0, color="gray", linestyle=":", linewidth=1.2, label="Ideal (1.00)")
axes[1].set_xlabel("2-Qubit CNOT Depolarizing Error (p_2q)", fontsize=10.5)
axes[1].set_ylabel("Recovered Parity Rate at s = 0", fontsize=10.5)
axes[1].set_title("Where ZNE Recovers Signal vs. Breaks Down", fontsize=11.5, fontweight="bold")
axes[1].set_ylim(0.75, 1.06)
axes[1].legend(fontsize=8.5, loc="lower left")
axes[1].grid(True, linestyle="--", alpha=0.35)

plt.tight_layout()
plt.savefig("zne_benchmark.png", dpi=180)
plt.close()
print("\nSaved: zne_benchmark.png")