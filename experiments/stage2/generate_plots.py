"""Generates ASCII and tabular plots for Stage 2 marginal cost mu(N) and CCR(N)."""

import json
import math
import os


def generate_plots():
    with open('artifacts/stage2/stage2_results.json', encoding='utf-8') as f:
        data = json.load(f)

    plot_dir = os.path.join('artifacts', 'stage2', 'plots')
    os.makedirs(plot_dir, exist_ok=True)

    lines = []
    lines.append("=" * 70)
    lines.append("STAGE 2: MARGINAL COST mu(N) vs log2(N)")
    lines.append("=" * 70)
    lines.append(f"{'log2(N)':<8} | {'N':<8} | {'Tier 1 (N-body)':<16} | {'Tier 2 (FDTD)':<16} | {'Tier 3 (SHA-256d)':<16}")
    lines.append("-" * 70)

    scales = [2, 4, 16, 256, 4096, 65536]
    t1_mu = {r['N']: r['mu_N'] for r in data['tier1']['scaling_results']}
    t2_mu = {r['N']: r['mu_N'] for r in data['tier2']['scaling_results']}
    t3_mu = {r['N']: r['mu_N'] for r in data['tier3']['scaling_results']}

    for n in scales:
        log2_n = int(math.log2(n))
        m1 = t1_mu.get(n, 0.0)
        m2 = t2_mu.get(n, 0.0)
        m3 = t3_mu.get(n, 0.0)
        lines.append(f"{log2_n:<8} | {n:<8} | {m1:<16.4f} | {m2:<16.4f} | {m3:<16.4f}")

    lines.append("\n" + "=" * 70)
    lines.append("ASCII SCALING PROFILE: mu(N)")
    lines.append("=" * 70)
    lines.append("  mu = 1.0 |" + " " * 8 + "Tier 3 (Cryptographic Control: mu ~ 1.0006) -----------------")
    lines.append("           |")
    lines.append("  mu = 0.5 |")
    lines.append("           |")
    lines.append("  mu = 0.1 |" + " " * 8 + "Tier 2 (FDTD Wave Sweep: mu ~ 0.1102) ........................")
    lines.append("  mu = 0.05|" + " " * 8 + "Tier 1 (N-body Multipole: mu ~ 0.0526) ========================")
    lines.append("  mu = 0.0 |+--------+--------+--------+--------+--------+-------->")
    lines.append("            log2(N): 1        2        4        8        12       16")

    content = "\n".join(lines)
    with open(os.path.join(plot_dir, 'marginal_cost_profile.txt'), 'w', encoding='utf-8') as f:
        f.write(content)

    # CCR Profile
    ccr_lines = []
    ccr_lines.append("=" * 70)
    ccr_lines.append("STAGE 2: COMPUTATIONAL COMPRESSION RATIO CCR(N) vs log2(N)")
    ccr_lines.append("=" * 70)
    ccr_lines.append(f"{'log2(N)':<8} | {'N':<8} | {'Tier 1 (N-body)':<16} | {'Tier 2 (FDTD)':<16} | {'Tier 3 (SHA-256d)':<16}")
    ccr_lines.append("-" * 70)

    t1_ccr = {r['N']: r['ccr'] for r in data['tier1']['scaling_results']}
    t2_ccr = {r['N']: r['ccr'] for r in data['tier2']['scaling_results']}
    t3_ccr = {r['N']: r['ccr'] for r in data['tier3']['scaling_results']}

    for n in scales:
        log2_n = int(math.log2(n))
        c1 = t1_ccr.get(n, 0.0)
        c2 = t2_ccr.get(n, 0.0)
        c3 = t3_ccr.get(n, 0.0)
        ccr_lines.append(f"{log2_n:<8} | {n:<8} | {c1:<16.2f}x | {c2:<16.2f}x | {c3:<16.4f}x")

    with open(os.path.join(plot_dir, 'ccr_profile.txt'), 'w', encoding='utf-8') as f:
        f.write("\n".join(ccr_lines))

    print("Plots generated successfully in artifacts/stage2/plots/")


if __name__ == '__main__':
    generate_plots()
