import csv
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error

# --- Configuration ---
SHOTS = 2048
P_1Q = 0.01       # 1-qubit depolarizing error (H gate)
P_2Q = 0.05       # 2-qubit depolarizing error (CNOT gate)
P_RO = 0.03       # Symmetric readout bit-flip probability
PAIR_COUNTS = np.array([0, 2, 4, 6, 8, 12, 16])

def build_noise_model(p1=0.0, p2=0.0, p_ro=0.0):
    nm = NoiseModel()
    if p1 > 0:
        nm.add_all_qubit_quantum_error(depolarizing_error(p1, 1), ["h"])
    if p2 > 0:
        nm.add_all_qubit_quantum_error(depolarizing_error(p2, 2), ["cx"])
    if p_ro > 0:
        nm.add_all_qubit_readout_error(ReadoutError([[1 - p_ro, p_ro], [p_ro, 1 - p_ro]]))
    return nm

def run_depth_sweep(noise_model, use_barriers=True, opt_level=0):
    sim = AerSimulator(noise_model=noise_model)
    rates, errors = [], []
    for n_pairs in PAIR_COUNTS:
        qc = QuantumCircuit(2)
        qc.h(0)
        qc.cx(0, 1)
        for _ in range(n_pairs):
            qc.cx(0, 1)
            if use_barriers:
                qc.barrier()
            qc.cx(0, 1)
            if use_barriers:
                qc.barrier()
        qc.measure_all()

        counts = sim.run(
            transpile(qc, sim, optimization_level=opt_level), shots=SHOTS
        ).result().get_counts()
        p = (counts.get("00", 0) + counts.get("11", 0)) / SHOTS
        # Binomial standard error: sqrt(p(1-p)/N)
        sigma = np.sqrt(p * (1 - p) / SHOTS)
        rates.append(p)
        errors.append(sigma)
    return np.array(rates), np.array(errors)

def exp_decay(d, A, lam):
    """Bell-state correct-parity decay model toward the 0.5 random floor."""
    return A * (lam ** d) + 0.5

# --- Run 4 Controlled Experiments ---
print("Running ablation sweeps...")
ro_only_y, ro_only_err = run_depth_sweep(build_noise_model(0, 0, P_RO))
gate_only_y, gate_only_err = run_depth_sweep(build_noise_model(P_1Q, P_2Q, 0))
comb_y, comb_err = run_depth_sweep(build_noise_model(P_1Q, P_2Q, P_RO))
opt_y, opt_err = run_depth_sweep(
    build_noise_model(P_1Q, P_2Q, P_RO), use_barriers=False, opt_level=1
)

# --- Fit Exponential Decay to Combined Noise ---
popt, pcov = curve_fit(exp_decay, PAIR_COUNTS, comb_y, p0=[0.45, 0.90], sigma=comb_err)
A_fit, lam_fit = popt
A_err, lam_err = np.sqrt(np.diag(pcov))

# R-squared goodness of fit
y_pred = exp_decay(PAIR_COUNTS, *popt)
ss_res = np.sum((comb_y - y_pred) ** 2)
ss_tot = np.sum((comb_y - np.mean(comb_y)) ** 2)
r2 = 1 - (ss_res / ss_tot)

print(f"\nExponential Fit: F(d) = {A_fit:.3f}*( {lam_fit:.4f}^d ) + 0.5")
print(f"  Amplitude A        = {A_fit:.3f} +/- {A_err:.3f}")
print(f"  Decay factor lam   = {lam_fit:.4f} +/- {lam_err:.4f} per CNOT pair")
print(f"  Effective err/pair = {1 - lam_fit:.4f} (input p_2q = {P_2Q} per gate)")
print(f"  R^2                = {r2:.4f}")

# --- Save Raw Data CSV ---
with open("results_summary.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "cnot_pairs", "readout_only", "readout_err",
        "gate_only", "gate_err", "combined", "combined_err",
        "transpiler_opt1", "opt1_err"
    ])
    for i in range(len(PAIR_COUNTS)):
        writer.writerow([
            int(PAIR_COUNTS[i]),
            f"{ro_only_y[i]:.4f}", f"{ro_only_err[i]:.4f}",
            f"{gate_only_y[i]:.4f}", f"{gate_only_err[i]:.4f}",
            f"{comb_y[i]:.4f}", f"{comb_err[i]:.4f}",
            f"{opt_y[i]:.4f}", f"{opt_err[i]:.4f}",
        ])

# --- Plot 1: Noise Ablation Study + Exponential Fit ---
plt.figure(figsize=(8.2, 5.0), dpi=180)
plt.errorbar(PAIR_COUNTS, ro_only_y, yerr=ro_only_err, fmt="s--", capsize=3,
             color="#1a73e8", label=f"Readout error only (p_ro={P_RO})")
plt.errorbar(PAIR_COUNTS, gate_only_y, yerr=gate_only_err, fmt="^--", capsize=3,
             color="#f9ab00", label=f"Gate error only (p_1q={P_1Q}, p_2q={P_2Q})")
plt.errorbar(PAIR_COUNTS, comb_y, yerr=comb_err, fmt="o", capsize=3,
             color="#d93025", label="Combined noise (data ± 1σ)")

d_smooth = np.linspace(0, PAIR_COUNTS[-1], 200)
plt.plot(d_smooth, exp_decay(d_smooth, *popt), "-", linewidth=2, color="#7a0c06",
         label=f"Fit: {A_fit:.2f}·({lam_fit:.3f})^d + 0.5  (R²={r2:.3f})")

plt.axhline(0.5, color="gray", linestyle=":", linewidth=1.2, label="Random noise floor (0.50)")
plt.xlabel("Extra Back-to-Back CNOT Identity Pairs (d)", fontsize=11)
plt.ylabel("Bell-State Correct-Parity Rate  P(|00⟩)+P(|11⟩)", fontsize=11)
plt.title("Bell-State Noise Ablation & Exponential Decay Fit (N=2048 shots)", fontsize=12, fontweight="bold")
plt.xticks(PAIR_COUNTS)
plt.ylim(0.45, 1.03)
plt.legend(fontsize=8.5, loc="lower left")
plt.grid(True, linestyle="--", alpha=0.35)
plt.tight_layout()
plt.savefig("noise_ablation_fit.png", dpi=180)
plt.close()

# --- Plot 2: Transpiler Optimization Pitfall ---
plt.figure(figsize=(8.0, 4.6), dpi=180)
plt.errorbar(PAIR_COUNTS, opt_y, yerr=opt_err, fmt="s-", capsize=3,
             color="#34a853", label="optimization_level=1 (no barriers — CX·CX cancelled)")
plt.errorbar(PAIR_COUNTS, comb_y, yerr=comb_err, fmt="o-", capsize=3,
             color="#d93025", label="optimization_level=0 + barrier() (true noise decay)")
plt.axhline(0.5, color="gray", linestyle=":", linewidth=1.2)
plt.xlabel("Appended Back-to-Back CNOT Identity Pairs (d)", fontsize=11)
plt.ylabel("Bell-State Correct-Parity Rate  P(|00⟩)+P(|11⟩)", fontsize=11)
plt.title("How Compiler Optimization Masks Gate Noise in Benchmarking", fontsize=12, fontweight="bold")
plt.xticks(PAIR_COUNTS)
plt.ylim(0.45, 1.03)
plt.legend(fontsize=9, loc="lower left")
plt.grid(True, linestyle="--", alpha=0.35)
plt.tight_layout()
plt.savefig("transpiler_comparison.png", dpi=180)
plt.close()

print("\nSaved: noise_ablation_fit.png, transpiler_comparison.png, results_summary.csv")