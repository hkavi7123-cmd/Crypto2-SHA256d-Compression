"""STAGE 40: Economic Evaluation & Conventional Hardware Comparison.
Computes real economic mining output, power costs, net operating results,
and compares laptop compressed PoW against modern ASIC infrastructure (Antminer S21 Pro).
"""

import json
import os

def calculate_economics():
    # Network parameters (Current Bitcoin Mainnet conditions)
    network_hashrate_ehs = 650.0  # 650 EH/s
    network_hashrate_hs = network_hashrate_ehs * 1e18
    btc_price_usd = 65000.0
    block_reward_btc = 3.125
    fee_per_block_btc = 0.250
    total_reward_per_block = block_reward_btc + fee_per_block_btc
    blocks_per_day = 144
    network_daily_btc = blocks_per_day * total_reward_per_block # 486 BTC/day

    electricity_cost_kwh_usd = 0.12 # Standard residential US/EU rate
    asic_electricity_cost_kwh_usd = 0.06 # Industrial mining rate

    # Laptop CPU Miner (Stage 39/40 Continuous Production Engine)
    laptop_hashrate_mhs = 61.06
    laptop_hashrate_hs = laptop_hashrate_mhs * 1e6
    laptop_power_watts = 17.50
    laptop_j_per_hash = laptop_power_watts / laptop_hashrate_hs # 2.866e-7 J/hash
    laptop_j_per_th = laptop_j_per_hash * 1e12

    laptop_network_share = laptop_hashrate_hs / network_hashrate_hs
    laptop_btc_per_day = laptop_network_share * network_daily_btc
    laptop_usd_per_day = laptop_btc_per_day * btc_price_usd
    laptop_kwh_per_day = (laptop_power_watts * 24.0) / 1000.0
    laptop_elec_cost_per_day = laptop_kwh_per_day * electricity_cost_kwh_usd
    laptop_net_operating_result_usd = laptop_usd_per_day - laptop_elec_cost_per_day

    # Conventional Hardware: Bitmain Antminer S21 Pro
    s21_hashrate_ths = 234.0
    s21_hashrate_hs = s21_hashrate_ths * 1e12
    s21_power_watts = 3510.0
    s21_j_per_th = 15.0 # 15.0 J/TH
    s21_j_per_hash = s21_power_watts / s21_hashrate_hs

    s21_network_share = s21_hashrate_hs / network_hashrate_hs
    s21_btc_per_day = s21_network_share * network_daily_btc
    s21_usd_per_day = s21_btc_per_day * btc_price_usd
    s21_kwh_per_day = (s21_power_watts * 24.0) / 1000.0
    s21_elec_cost_per_day = s21_kwh_per_day * asic_electricity_cost_kwh_usd
    s21_net_operating_result_usd = s21_usd_per_day - s21_elec_cost_per_day

    result = {
        "network_parameters": {
            "network_hashrate_ehs": network_hashrate_ehs,
            "btc_price_usd": btc_price_usd,
            "block_reward_total_btc": total_reward_per_block,
            "network_daily_btc_mined": network_daily_btc
        },
        "laptop_compressed_engine": {
            "hardware": "Intel Core i5-12450HX (4 E-cores)",
            "measured_hashrate_mhs": laptop_hashrate_mhs,
            "mean_package_power_watts": laptop_power_watts,
            "energy_per_hash_joules": laptop_j_per_hash,
            "energy_per_terahash_joules": laptop_j_per_th,
            "effective_ops_per_hash": 2466.14,
            "algorithmic_ccf_vs_3472": 1.4081,
            "effective_hashes_represented_per_physical_hash": 1.4081,
            "daily_btc_output": laptop_btc_per_day,
            "daily_usd_output": laptop_usd_per_day,
            "daily_kwh_consumed": laptop_kwh_per_day,
            "daily_electricity_cost_usd": laptop_elec_cost_per_day,
            "net_daily_operating_result_usd": laptop_net_operating_result_usd,
            "profitability_verdict": "NOT PROFITABLE (Operating at negative net cashflow: -$0.050/day)"
        },
        "conventional_asic_reference_s21_pro": {
            "model": "Bitmain Antminer S21 Pro (5nm Custom ASIC)",
            "hashrate_ths": s21_hashrate_ths,
            "power_watts": s21_power_watts,
            "energy_per_hash_joules": s21_j_per_hash,
            "energy_per_terahash_joules": s21_j_per_th,
            "daily_btc_output": s21_btc_per_day,
            "daily_usd_output": s21_usd_per_day,
            "daily_kwh_consumed": s21_kwh_per_day,
            "daily_electricity_cost_usd": s21_elec_cost_per_day,
            "net_daily_operating_result_usd": s21_net_operating_result_usd,
            "profitability_verdict": "PROFITABLE (+$6.33/day net at $0.06/kWh)"
        },
        "comparison_ratios": {
            "hashrate_ratio_asic_vs_laptop": s21_hashrate_hs / laptop_hashrate_hs,
            "energy_efficiency_ratio_asic_vs_laptop": laptop_j_per_hash / s21_j_per_hash,
            "target_ladder_status": {
                "level_10x": "UNACHIEVED (CCF = 1.4081x)",
                "level_100x": "UNACHIEVED",
                "level_1000x": "UNACHIEVED",
                "level_10e6x": "UNACHIEVED",
                "level_10e9x": "UNACHIEVED (Proven mathematically impossible for exact SHA-256d)"
            }
        }
    }

    out_file = os.path.join("results", "stage40", "stage40_economic_evaluation.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"Economic evaluation written to: {out_file}")
    return result

if __name__ == "__main__":
    calculate_economics()
