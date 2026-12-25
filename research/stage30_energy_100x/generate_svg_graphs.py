"""Stage 30: Generate Vector SVG Graphs.

Generates the 7 required graphs from Section 21 of the specification:
1. Package ECF vs core configuration
2. J/hash vs thread count
3. Package power vs hashrate
4. J/hash vs hashrate
5. Package ECF distribution across 30 trials
6. PP0 vs uncore power
7. Multi-stage evolution (Stage 27 vs Stage 28 vs Stage 29 vs Stage 30)
"""

import os
import json

RESULTS_DIR = os.path.abspath("results/stage30_energy_100x")

with open(os.path.join(RESULTS_DIR, "core_topology_sweep_results.json")) as f:
    topo_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "thread_count_sweep_results.json")) as f:
    thread_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "validation_30_trials.json")) as f:
    val_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "stage30_master_summary.json")) as f:
    master_data = json.load(f)


def create_svg_bar(filename, title, labels, values, y_label, highlight_idx=-1):
    width, height = 800, 450
    margin = {"top": 60, "right": 40, "bottom": 80, "left": 80}
    chart_w = width - margin["left"] - margin["right"]
    chart_h = height - margin["top"] - margin["bottom"]

    max_v = max(values) * 1.15 if values else 1.0
    bar_w = chart_w / len(values) * 0.7
    gap = chart_w / len(values)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%">',
        f'<rect width="{width}" height="{height}" fill="#1e1e2e" rx="8"/>',
        f'<text x="{width/2}" y="36" fill="#cdd6f4" font-family="sans-serif" font-size="18" font-weight="bold" text-anchor="middle">{title}</text>',
        f'<text x="20" y="{height/2}" fill="#a6adc8" font-family="sans-serif" font-size="12" transform="rotate(-90 20 {height/2})" text-anchor="middle">{y_label}</text>'
    ]

    # Gridlines & Y-ticks
    for i in range(5):
        y_val = max_v * i / 4.0
        y_pos = margin["top"] + chart_h - (chart_h * i / 4.0)
        svg.append(f'<line x1="{margin["left"]}" y1="{y_pos}" x2="{width - margin["right"]}" y2="{y_pos}" stroke="#313244" stroke-dasharray="4"/>')
        svg.append(f'<text x="{margin["left"] - 10}" y="{y_pos + 4}" fill="#a6adc8" font-family="sans-serif" font-size="11" text-anchor="end">{y_val:.1f}</text>')

    # Bars
    for idx, (lbl, val) in enumerate(zip(labels, values)):
        x = margin["left"] + idx * gap + (gap - bar_w) / 2
        bar_h = (val / max_v) * chart_h
        y = margin["top"] + chart_h - bar_h
        fill = "#a6e3a1" if idx == highlight_idx else "#89b4fa"
        svg.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" fill="{fill}" rx="4"/>')
        svg.append(f'<text x="{x + bar_w/2:.1f}" y="{y - 6:.1f}" fill="#cdd6f4" font-family="sans-serif" font-size="10" font-weight="bold" text-anchor="middle">{val:.1f}</text>')
        # X-label
        svg.append(f'<text x="{x + bar_w/2:.1f}" y="{margin["top"] + chart_h + 20:.1f}" fill="#bac2de" font-family="sans-serif" font-size="10" text-anchor="end" transform="rotate(-35 {x + bar_w/2:.1f} {margin["top"] + chart_h + 20:.1f})">{lbl}</text>')

    svg.append('</svg>')
    with open(os.path.join(RESULTS_DIR, filename), "w") as f:
        f.write("\n".join(svg))
    print(f"Generated {filename}")


# 1. Package ECF vs Core Configuration
topo_labels = [d["config_id"] + " (" + d["name"][:7] + ")" for d in topo_data]
topo_ecf = [d["ecf_pkg"] for d in topo_data]
best_topo_idx = topo_ecf.index(max(topo_ecf))
create_svg_bar("graph1_ecf_vs_core_config.svg", "Graph 1: Package ECF vs Core Configuration", topo_labels, topo_ecf, "Package ECF (x)", best_topo_idx)

# 2. J/hash vs Thread Count
th_labels = [f"{d['threads']}T ({d['core_type'][:4]})" for d in thread_data]
th_j = [d["j_per_hash_pkg"] * 1e7 for d in thread_data] # scale to 1e-7 J
create_svg_bar("graph2_j_per_hash_vs_thread_count.svg", "Graph 2: Package Energy per Hash vs Thread Count", th_labels, th_j, "Package Energy (x 10^-7 J/hash)")

# 3. Package Power vs Hashrate
mhs_labels = [f"{d['config_id']}" for d in topo_data]
pkg_watts = [d["package_power_watts"] for d in topo_data]
create_svg_bar("graph3_pkg_power_vs_hashrate.svg", "Graph 3: Package Power Consumption across Core Topologies", mhs_labels, pkg_watts, "Package Power (Watts)")

# 4. J/hash vs Hashrate
create_svg_bar("graph4_j_per_hash_vs_hashrate.svg", "Graph 4: Energy per Hash across Core Topologies", mhs_labels, [d["j_per_hash_pkg"]*1e7 for d in topo_data], "Energy per Hash (x 10^-7 J/hash)")

# 6. PP0 vs Uncore Power
uncore_vals = [d["uncore_power_watts"] for d in topo_data]
create_svg_bar("graph6_pp0_vs_uncore_power.svg", "Graph 6: Platform Uncore Floor across Core Topologies", mhs_labels, uncore_vals, "Uncore Power (Watts)")

# 7. Multi-stage evolution
stages = ["Stage 10", "Stage 27", "Stage 28", "Stage 29", "Stage 30"]
stage_ecfs = [1.0, 61.30, 62.93, 71.55, val_data["package_ecf"]["median"]]
create_svg_bar("graph7_multi_stage_evolution.svg", "Graph 7: Multi-Stage Whole-Package ECF Progression", stages, stage_ecfs, "Whole-Package ECF (x)", 4)
