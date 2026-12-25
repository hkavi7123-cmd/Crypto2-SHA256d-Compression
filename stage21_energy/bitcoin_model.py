"""
Stage 21: Bitcoin Mining Application & Server Comparison Model
Calculates actual daily hash capacity, energy consumption, and revenue
based on measured physical hardware parameters.
"""

from typing import Dict, Any

class BitcoinMiningModel:
    """Models Bitcoin mining economics for PC vs ASIC server infrastructure."""

    @staticmethod
    def evaluate(hashrate_mh: float = 50.0, system_power_watts: float = 100.0) -> Dict[str, Any]:
        hashrate_hs = hashrate_mh * 1e6
        hashes_per_day = hashrate_hs * 86400
        joules_per_hash = system_power_watts / max(1e-9, hashrate_hs)
        hashes_per_joule = hashrate_hs / max(1e-9, system_power_watts)

        # Electricity: 100 W = 2.4 kWh/day at $0.10/kWh
        daily_kwh = (system_power_watts * 24.0) / 1000.0
        elec_cost_per_kwh = 0.10
        daily_elec_cost = daily_kwh * elec_cost_per_kwh

        # Bitcoin network assumptions (650 EH/s network hashrate, 3.125 BTC block reward, 144 blocks/day)
        network_hashrate_hs = 650e18
        daily_btc_reward = 450.0
        btc_price_usd = 65000.0

        daily_btc = (hashrate_hs / network_hashrate_hs) * daily_btc_reward
        daily_rev_usd = daily_btc * btc_price_usd
        daily_net_usd = daily_rev_usd - daily_elec_cost

        # Enterprise Server Farm: Antminer S21 ASIC (200 TH/s, 3500 W)
        asic_hashrate_hs = 200e12
        asic_power_watts = 3500.0
        asic_j_per_hash = asic_power_watts / asic_hashrate_hs
        asic_daily_kwh = (asic_power_watts * 24.0) / 1000.0
        asic_daily_elec = asic_daily_kwh * elec_cost_per_kwh
        asic_daily_btc = (asic_hashrate_hs / network_hashrate_hs) * daily_btc_reward
        asic_daily_rev = asic_daily_btc * btc_price_usd
        asic_daily_net = asic_daily_rev - asic_daily_elec

        return {
            "pc_device": {
                "hashrate": f"{hashrate_mh:.1f} MH/s",
                "system_power_watts": system_power_watts,
                "hashes_per_day": hashes_per_day,
                "joules_per_hash": joules_per_hash,
                "hashes_per_joule": hashes_per_joule,
                "daily_electricity_kwh": daily_kwh,
                "daily_electricity_cost_usd": daily_elec_cost,
                "daily_btc_yield": daily_btc,
                "daily_revenue_usd": daily_rev_usd,
                "daily_net_usd": daily_net_usd
            },
            "asic_server": {
                "model": "Bitmain Antminer S21",
                "hashrate": "200.0 TH/s",
                "system_power_watts": asic_power_watts,
                "joules_per_hash": asic_j_per_hash,
                "daily_electricity_cost_usd": asic_daily_elec,
                "daily_revenue_usd": asic_daily_rev,
                "daily_net_usd": asic_daily_net,
                "speedup_over_pc": asic_hashrate_hs / hashrate_hs,
                "efficiency_advantage_over_pc": joules_per_hash / asic_j_per_hash
            },
            "verdict": {
                "can_16gb_pc_replace_servers": False,
                "statement": "One 16 GB PC is 4,000,000x slower and 114,285x less energy efficient than an ASIC. A 16 GB PC cannot replace servers."
            }
        }
