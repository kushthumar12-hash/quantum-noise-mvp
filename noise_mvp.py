import matplotlib.pyplot as plt
import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error

# --- 1. Build Noise Model (realistic superconducting QPU approximation) ---
noise_model = NoiseModel()
noise_model.add_all_qubit_quantum_error(depolarizing_error(0.01, 1), ["h"])
noise_model.add_all_qubit_quantum_error(depolarizing_error(0.05, 2), ["cx"])
noise_model.add_all_qubit_readout_error(ReadoutError([[0.97, 0.03], [0.03, 0.97]]))

ideal_sim = AerSimulator()
noisy_sim = AerSimulator(noise_model=noise_model)
shots = 2048

# --- 2. Experiment A: Bell State |Φ+⟩ Ideal vs. Noisy ---
bell = QuantumCircuit(2)
bell.h(0)
bell.cx(0, 1)
bell.measure_all()

ideal_counts = ideal_sim.run(transpile(bell, ideal_sim), shots=shots).result().get_counts()
noisy_counts = noisy_sim.run(transpile(bell, noisy_sim), shots=shots).result().get_counts()

states = ["00", "01", "10", "11"]
ideal_probs = [ideal_counts.get(s, 0) / shots for s in states]
noisy_probs = [noisy_counts.get(s, 0) / shots for s in states]

parity_acc = (noisy_counts.get("00", 0) + noisy_counts.get("11", 0)) / shots
print(f"Bell state correct-parity rate (|00> + |11>): {parity_acc:.2%}")

# Plot A
x = np.arange(len(states))
width = 0.35
plt.figure(figsize=(7.5, 4.5), dpi=160)
plt.bar(x - width/2, ideal_probs, width, label="Ideal Simulator", color="#1a73e8")
plt.bar(x + width/2, noisy_probs, width, label="Noisy Simulator (Aer)", color="#e37400")
plt.xticks(x, [f"|{s}⟩" for s in states], fontsize=11)
plt.ylabel("Probability", fontsize=11)
plt.ylim(0, 0.65)
plt.title(f"Bell State |Φ⁺⟩: Ideal vs. Noisy ({shots} shots)", fontsize=12, fontweight="bold")
plt.legend()
plt.grid(axis="y", linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig("bell_state_noise_mvp.png", dpi=160)
plt.close()

# --- 3. Experiment B: CNOT Depth Sweep (Identity Pairs Decay) ---
pair_counts = [0, 2, 4, 6, 8, 12]
success_rates = []

for n_pairs in pair_counts:
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    # Adding pairs of CNOTs = Identity in theory, pure noise accumulation in practice
    for _ in range(n_pairs):
        qc.cx(0, 1)
        qc.cx(0, 1)
    qc.measure_all()

    counts = noisy_sim.run(transpile(qc, noisy_sim), shots=shots).result().get_counts()
    rate = (counts.get("00", 0) + counts.get("11", 0)) / shots
    success_rates.append(rate)
    print(f"CNOT pairs={n_pairs:2d} -> Correct parity: {rate:.2%}")

# Plot B
plt.figure(figsize=(7.5, 4.5), dpi=160)
plt.plot(pair_counts, success_rates, marker="o", linewidth=2, color="#d93025", label="Noisy Aer Simulator")
plt.axhline(0.5, color="gray", linestyle="--", label="Random noise floor (50%)")
plt.xticks(pair_counts)
plt.ylim(0.45, 1.02)
plt.xlabel("Extra Back-to-Back CNOT Identity Pairs", fontsize=11)
plt.ylabel("Correct-Parity Rate (|00⟩ + |11⟩)", fontsize=11)
plt.title("Gate Error Accumulation vs. Circuit Depth", fontsize=12, fontweight="bold")
plt.legend()
plt.grid(True, linestyle="--", alpha=0.4)
plt.tight_layout()
plt.savefig("cnot_depth_decay.png", dpi=160)
plt.close()

print("Saved: bell_state_noise_mvp.png and cnot_depth_decay.png")