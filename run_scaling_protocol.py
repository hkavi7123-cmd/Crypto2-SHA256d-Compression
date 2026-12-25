"""
Executes Section 18 Scaling Test:
Sweeps batch sizes N = 2^10, 2^12, 2^14, 2^16, 2^18, 2^20.
Calculates E(N), E(N)/N, marginal energy mu_E(N), and power-law scaling exponent alpha.
"""

import json
import physical_compute_compressor as pcc

GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"

def main():
    print("=" * 80)
    print("  RUNNING SECTION 18 BATCH SCALING SWEEP & MARGINAL ENERGY TEST")
    print("=" * 80)

    hdr76 = bytes.fromhex(GENESIS_HEX)[:76]
    executor = pcc.BatchedPhysicalExecutor(hdr76)
    
    # Run scaling sweep for Combined implementation (Stage 10 + Compressor)
    scaling_data = executor.run_scaling_sweep(
        impl_type=4,
        impl_name="Stage10+Compressor",
        batch_sizes=[2**10, 2**12, 2**14, 2**16, 2**18, 2**20],
        trials_per_size=5
    )

    print("\n" + "=" * 80)
    print(f"{'N':>10} | {'E(N) [J]':>14} | {'E(N)/N [J/out]':>18} | {'Throughput [MOps]':>20}")
    print("-" * 80)
    for pt in scaling_data["scaling_points"]:
        print(f"{pt['N']:>10} | {pt['energy_joules']:>14.6f} | {pt['joules_per_output']:>18.6e} | {pt['mops']:>20.2f}")
    print("=" * 80)

    print("\nMARGINAL PHYSICAL ENERGY mu_E(N) = Delta_E / Delta_N:")
    for step in scaling_data["marginal_energy_steps"]:
        print(f"  [{step['N_from']:>8} -> {step['N_to']:>8}]: dN={step['delta_N']:>8} | dE={step['delta_E_joules']:>10.6f} J | mu_E = {step['marginal_joules_per_cand']:.6e} J/cand")

    fit = scaling_data["power_law_fit"]
    print("\nPOWER-LAW FIT:")
    print(f"  Equation:     {fit['equation']}")
    print(f"  alpha_energy: {fit['alpha_energy']:.4f}")
    print(f"  Sublinear:    {fit['is_sublinear']}")

    with open("scaling_benchmark_results.json", "w") as f:
        json.dump(scaling_data, f, indent=2)
    print("\nScaling results saved to scaling_benchmark_results.json")

if __name__ == "__main__":
    main()
