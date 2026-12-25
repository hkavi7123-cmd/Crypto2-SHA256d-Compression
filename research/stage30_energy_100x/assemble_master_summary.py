"""Stage 30: Assemble Master Summary Ledger."""

import os
import json

RESULTS_DIR = os.path.abspath("results/stage30_energy_100x")

with open(os.path.join(RESULTS_DIR, "validation_30_trials.json")) as f:
    val_res = json.load(f)
with open(os.path.join(RESULTS_DIR, "exactness_1m_audit.json")) as f:
    audit_res = json.load(f)
with open(os.path.join(RESULTS_DIR, "core_topology_sweep_results.json")) as f:
    topo_res = json.load(f)

master_summary = {
    "stage": "STAGE 30 — EXACT 100X WHOLE-PACKAGE ENERGY COMPRESSION",
    "objective": "100x Whole-Package Energy Compression (ECF_pkg >= 100x, J/hash <= 1.405988e-7)",
    "hardware_platform": {
        "cpu": val_res["cpu_brand"],
        "cores": f"{val_res['p_cores']} P-cores + {val_res['e_cores']} E-cores ({val_res['physical_cores']} Physical, {val_res['logical_processors']} Logical)",
        "system_ram_mb": topo_res[0].get("system_ram_mb", 11995),
        "peak_working_set_ram_mb": val_res["peak_ram_mb"],
        "instruction_set": "Intel SHA Extensions (SHA256RNDS2, SHA256MSG1, SHA256MSG2) + AVX2"
    },
    "frozen_baselines": {
        "stage_10": {
            "effective_ops_per_hash": 3088,
            "ccf": 1.0,
            "package_ecf": 1.0,
            "status": "FROZEN_ALGORITHMIC_BASELINE"
        },
        "stage_27": {
            "hashrate_mhs": 107.41,
            "package_power_watts": 24.62,
            "pp0_power_watts": 16.04,
            "uncore_power_watts": 8.59,
            "energy_per_hash_j": 2.294064e-7,
            "package_ecf_median": 61.30,
            "status": "FROZEN_PHYSICAL_REFERENCE"
        },
        "stage_28_nexus": {
            "q_over_n": 1.000000,
            "alpha": 0.999842,
            "ccf": 0.9913,
            "package_ecf_median": 62.93,
            "status": "FROZEN_NEGATIVE_RESULT (Falsified)"
        },
        "stage_29": {
            "effective_ops_per_hash_avg": 3000.0,
            "ccf": 1.0293,
            "alpha": 1.000000,
            "hashrate_mhs_median": 106.68,
            "package_power_watts_median": 20.93,
            "pp0_power_watts_median": 12.93,
            "uncore_power_watts_median": 8.47,
            "energy_per_hash_j_median": 1.962034e-7,
            "package_ecf_median": 71.55,
            "package_ecf_peak": 85.25,
            "pp0_silicon_ecf_median": 116.09,
            "status": "FROZEN_CONSTANT_FACTOR_OPTIMIZATION"
        }
    },
    "stage_30_measured_results": {
        "optimal_configuration": "4 Gracemont E-Cores (Affinity 0x0F00), Variant B MASM SHA-NI, Critical Priority",
        "hashrate_mhs_median": val_res["throughput_mhs"]["median"],
        "hashrate_mhs_mean": val_res["throughput_mhs"]["mean"],
        "hashrate_mhs_min": val_res["throughput_mhs"]["min"],
        "hashrate_mhs_max": val_res["throughput_mhs"]["max"],
        "package_power_watts_median": val_res["package_power_watts"]["median"],
        "pp0_power_watts_median": val_res["pp0_power_watts"]["median"],
        "uncore_power_watts_median": val_res["uncore_power_watts"]["median"],
        "energy_per_hash_j_median": val_res["j_per_hash_pkg"]["median"],
        "energy_per_hash_j_mean": val_res["j_per_hash_pkg"]["mean"],
        "energy_per_hash_j_best": val_res["j_per_hash_pkg"]["min"],
        "package_ecf_median": val_res["package_ecf"]["median"],
        "package_ecf_mean": val_res["package_ecf"]["mean"],
        "package_ecf_min": val_res["package_ecf"]["min"],
        "package_ecf_peak": val_res["package_ecf"]["max"],
        "pp0_silicon_ecf_median": val_res["pp0_silicon_ecf"]["median"],
        "pp0_silicon_ecf_peak": val_res["pp0_silicon_ecf"]["max"],
        "exact_candidates_audited": audit_res["total_candidates_audited"],
        "false_positives": audit_res["false_positives"],
        "false_negatives": audit_res["false_negatives"],
        "mismatches": audit_res["mismatches"],
        "target_100x_gate": val_res["target_100x_gate"],
        "classification": val_res["classification"],
        "energy_reduction_vs_stage29_pct": round(((1.962034e-7 - val_res["j_per_hash_pkg"]["median"]) / 1.962034e-7) * 100, 2),
        "measured_physical_bottleneck": (
            "The static ~8.47 W platform uncore power floor (ring interconnect, memory controller, "
            "package agent, PCIe root complex). Even though active core silicon PP0 operates at "
            "116.09x median / 138.83x peak ECF (12.93 W at 106.68 MH/s), the non-scalable uncore floor "
            "adds ~8.5 W of static platform overhead, fixing package energy at ~1.96e-7 J/hash (71.55x ECF)."
        )
    }
}

master_path = os.path.join(RESULTS_DIR, "stage30_master_summary.json")
with open(master_path, "w") as f:
    json.dump(master_summary, f, indent=2)
print("Master summary written successfully to", master_path)
