"""Stage 31: Generate Vector SVG Graphs.

Generates the 10 required graphs from Section 21 of the Stage 31 specification:
1. graph_1_n_vs_total_computational_cost.svg: N vs Total Computational Cost
2. graph_2_n_vs_ccf.svg: N vs CCF
3. graph_3_n_vs_oaf.svg: N vs OAF
4. graph_4_n_vs_alpha.svg: N vs alpha
5. graph_5_group_size_vs_oaf.svg: Group size k vs OAF
6. graph_6_roc_level_vs_amplification.svg: ROC level vs Amplification
7. graph_7_roc_level_vs_representation_size.svg: ROC level vs Representation Size
8. graph_8_roc_level_vs_transformation_cost.svg: ROC level vs Transformation Cost
9. graph_9_sha_rounds_vs_roc_compression.svg: SHA rounds vs ROC Compression
10. graph_10_memory_vs_represented_logical_work.svg: Memory vs Represented Logical Work
"""

import os
import json
import math

RESULTS_DIR = os.path.abspath("results/stage31_roc")

with open(os.path.join(RESULTS_DIR, "scaling_results.json")) as f:
    scaling_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "operator_compression_results.json")) as f:
    op_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "recursive_roc_sweep.json")) as f:
    roc_sweep_data = json.load(f)


def create_svg_line(
    filename,
    title,
    x_labels,
    y_values,
    x_label,
    y_label,
    color="#89b4fa",
    baseline_y=None,
    baseline_label=None,
):
    width, height = 800, 450
    margin = {"top": 60, "right": 50, "bottom": 80, "left": 90}
    chart_w = width - margin["left"] - margin["right"]
    chart_h = height - margin["top"] - margin["bottom"]

    min_y = 0.0
    max_y = max(y_values) * 1.15 if y_values else 1.0
    if baseline_y is not None:
        max_y = max(max_y, baseline_y * 1.15)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%">',
        f'<rect width="{width}" height="{height}" fill="#1e1e2e" rx="8"/>',
        f'<text x="{width/2}" y="36" fill="#cdd6f4" font-family="sans-serif" font-size="18" font-weight="bold" text-anchor="middle">{title}</text>',
        f'<text x="25" y="{height/2}" fill="#a6adc8" font-family="sans-serif" font-size="13" transform="rotate(-90 25 {height/2})" text-anchor="middle">{y_label}</text>',
        f'<text x="{width/2}" y="{height - 20}" fill="#a6adc8" font-family="sans-serif" font-size="13" text-anchor="middle">{x_label}</text>',
    ]

    # Gridlines & Y-ticks
    for i in range(5):
        y_val = min_y + (max_y - min_y) * (i / 4.0)
        y_pos = margin["top"] + chart_h - (chart_h * (i / 4.0))
        svg.append(
            f'<line x1="{margin["left"]}" y1="{y_pos}" x2="{width - margin["right"]}" y2="{y_pos}" stroke="#313244" stroke-dasharray="4"/>'
        )
        if max_y >= 1000000:
            lbl_str = f"{y_val/1e6:.1f}M"
        elif max_y >= 1000:
            lbl_str = f"{y_val/1e3:.1f}k"
        elif max_y < 10:
            lbl_str = f"{y_val:.2f}"
        else:
            lbl_str = f"{y_val:.1f}"
        svg.append(
            f'<text x="{margin["left"] - 10}" y="{y_pos + 4}" fill="#a6adc8" font-family="sans-serif" font-size="11" text-anchor="end">{lbl_str}</text>'
        )

    # Optional baseline
    if baseline_y is not None:
        y_base = (
            margin["top"]
            + chart_h
            - ((baseline_y - min_y) / (max_y - min_y)) * chart_h
        )
        svg.append(
            f'<line x1="{margin["left"]}" y1="{y_base}" x2="{width - margin["right"]}" y2="{y_base}" stroke="#f38ba8" stroke-width="2" stroke-dasharray="6,4"/>'
        )
        if baseline_label:
            svg.append(
                f'<text x="{width - margin["right"] - 10}" y="{y_base - 8}" fill="#f38ba8" font-family="sans-serif" font-size="11" text-anchor="end">{baseline_label}</text>'
            )

    # Line points
    N = len(y_values)
    points = []
    for idx, (xl, yv) in enumerate(zip(x_labels, y_values)):
        px = margin["left"] + (idx / max(1, N - 1)) * chart_w
        py = margin["top"] + chart_h - ((yv - min_y) / (max_y - min_y)) * chart_h
        points.append((px, py))

    # Path
    path_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in points)
    svg.append(
        f'<path d="{path_d}" fill="none" stroke="{color}" stroke-width="3"/>'
    )

    # Dots & X labels
    for idx, ((px, py), xl, yv) in enumerate(zip(points, x_labels, y_values)):
        svg.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{color}" stroke="#1e1e2e" stroke-width="2"/>'
        )
        svg.append(
            f'<text x="{px:.1f}" y="{margin["top"] + chart_h + 24}" fill="#cdd6f4" font-family="sans-serif" font-size="11" text-anchor="middle">{xl}</text>'
        )

    svg.append("</svg>")
    out_path = os.path.join(RESULTS_DIR, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"Generated {filename}")


def create_svg_bar(
    filename,
    title,
    labels,
    values,
    y_label,
    color="#89b4fa",
    highlight_idx=-1,
    threshold_y=None,
    threshold_label=None,
):
    width, height = 800, 450
    margin = {"top": 60, "right": 50, "bottom": 80, "left": 90}
    chart_w = width - margin["left"] - margin["right"]
    chart_h = height - margin["top"] - margin["bottom"]

    max_v = max(values) * 1.15 if values else 1.0
    if threshold_y is not None:
        max_v = max(max_v, threshold_y * 1.15)
    bar_w = chart_w / len(values) * 0.65
    gap = chart_w / len(values)

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%">',
        f'<rect width="{width}" height="{height}" fill="#1e1e2e" rx="8"/>',
        f'<text x="{width/2}" y="36" fill="#cdd6f4" font-family="sans-serif" font-size="18" font-weight="bold" text-anchor="middle">{title}</text>',
        f'<text x="25" y="{height/2}" fill="#a6adc8" font-family="sans-serif" font-size="13" transform="rotate(-90 25 {height/2})" text-anchor="middle">{y_label}</text>',
    ]

    for i in range(5):
        y_val = max_v * i / 4.0
        y_pos = margin["top"] + chart_h - (chart_h * i / 4.0)
        svg.append(
            f'<line x1="{margin["left"]}" y1="{y_pos}" x2="{width - margin["right"]}" y2="{y_pos}" stroke="#313244" stroke-dasharray="4"/>'
        )
        lbl_str = (
            f"{y_val/1e6:.1f}M"
            if max_v >= 1e6
            else f"{y_val/1e3:.1f}k"
            if max_v >= 1e3
            else f"{y_val:.2f}"
            if max_v < 10
            else f"{y_val:.1f}"
        )
        svg.append(
            f'<text x="{margin["left"] - 10}" y="{y_pos + 4}" fill="#a6adc8" font-family="sans-serif" font-size="11" text-anchor="end">{lbl_str}</text>'
        )

    if threshold_y is not None:
        y_thresh = (
            margin["top"] + chart_h - (threshold_y / max_v) * chart_h
        )
        svg.append(
            f'<line x1="{margin["left"]}" y1="{y_thresh}" x2="{width - margin["right"]}" y2="{y_thresh}" stroke="#f38ba8" stroke-width="2" stroke-dasharray="6,4"/>'
        )
        if threshold_label:
            svg.append(
                f'<text x="{width - margin["right"] - 10}" y="{y_thresh - 8}" fill="#f38ba8" font-family="sans-serif" font-size="11" text-anchor="end">{threshold_label}</text>'
            )

    for idx, (lbl, val) in enumerate(zip(labels, values)):
        x = margin["left"] + idx * gap + (gap - bar_w) / 2
        bar_h = (val / max_v) * chart_h
        y = margin["top"] + chart_h - bar_h
        fill = "#a6e3a1" if idx == highlight_idx else color
        svg.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" fill="{fill}" rx="4"/>'
        )
        val_str = (
            f"{val/1e6:.1f}M"
            if val >= 1e6
            else f"{val/1e3:.1f}k"
            if val >= 1e3
            else f"{val:.2f}"
            if val < 10
            else f"{val:.1f}"
        )
        svg.append(
            f'<text x="{x + bar_w/2:.1f}" y="{y - 8}" fill="#cdd6f4" font-family="sans-serif" font-size="11" text-anchor="middle">{val_str}</text>'
        )
        svg.append(
            f'<text x="{x + bar_w/2:.1f}" y="{margin["top"] + chart_h + 24}" fill="#a6adc8" font-family="sans-serif" font-size="11" text-anchor="middle">{lbl}</text>'
        )

    svg.append("</svg>")
    out_path = os.path.join(RESULTS_DIR, filename)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(svg))
    print(f"Generated {filename}")


def main():
    ledger = scaling_data["scaling_ledger"]

    # Graph 1: N vs Total Computational Cost
    x_n = [f"2^{int(math.log2(entry['N']))}" for entry in ledger]
    y_cost = [entry["c_total"] for entry in ledger]
    create_svg_line(
        "graph_1_n_vs_total_computational_cost.svg",
        "Graph 1: Workload Size N vs Total Computational Cost C(N)",
        x_n,
        y_cost,
        "Workload Size N",
        "Total Physical Operations C(N)",
        color="#89b4fa",
    )

    # Graph 2: N vs CCF
    y_ccf = [entry["ccf"] for entry in ledger]
    create_svg_line(
        "graph_2_n_vs_ccf.svg",
        "Graph 2: Workload Size N vs Computational Compression Factor CCF(N)",
        x_n,
        y_ccf,
        "Workload Size N",
        "CCF(N) (Exact Logical Work / Physical Work)",
        color="#a6e3a1",
        baseline_y=1.0,
        baseline_label="Baseline CCF = 1.0x",
    )

    # Graph 3: N vs OAF
    y_oaf = [entry["oaf"] for entry in ledger]
    create_svg_line(
        "graph_3_n_vs_oaf.svg",
        "Graph 3: Workload Size N vs Operator Amplification Factor OAF",
        x_n,
        y_oaf,
        "Workload Size N",
        "Operator Amplification Factor OAF",
        color="#fab387",
        baseline_y=1.0,
        baseline_label="Break-even OAF = 1.0",
    )

    # Graph 4: N vs Alpha (Local Scaling Exponent)
    # Estimate alpha between successive points
    y_alphas = []
    x_alpha_labels = []
    for i in range(len(ledger) - 1):
        n1, n2 = ledger[i]["N"], ledger[i + 1]["N"]
        c1, c2 = ledger[i]["c_total"], ledger[i + 1]["c_total"]
        local_alpha = math.log(c2 / c1) / math.log(n2 / n1)
        y_alphas.append(local_alpha)
        x_alpha_labels.append(f"2^{int(math.log2(n2))}")

    create_svg_line(
        "graph_4_n_vs_alpha.svg",
        "Graph 4: Local Scaling Exponent alpha across Workload Size N",
        x_alpha_labels,
        y_alphas,
        "Workload Size N",
        "Scaling Exponent alpha (C(N) ~ N^alpha)",
        color="#f38ba8",
        baseline_y=1.0,
        baseline_label="Linear Scaling (alpha = 1.0)",
    )

    # Graph 5: Group Size vs OAF
    oaf_sweep = op_data["oaf_group_size_sweep"]
    x_k = [f"k={entry['group_size_k']}" for entry in oaf_sweep]
    y_k_oaf = [entry["oaf_exact"] for entry in oaf_sweep]
    create_svg_bar(
        "graph_5_group_size_vs_oaf.svg",
        "Graph 5: Residual Group Size k vs Exact Operator Amplification Factor OAF(k)",
        x_k,
        y_k_oaf,
        "Operator Amplification Factor OAF(k)",
        color="#cba6f7",
        threshold_y=1.0,
        threshold_label="Sublinear Threshold (OAF > 1.0)",
    )

    # Graph 6: ROC Level vs Amplification
    level_sweep = roc_sweep_data["level_sweep"]
    x_lvl = [f"Level {entry['level']}" for entry in level_sweep]
    y_lvl_oaf = [entry["oaf"] for entry in level_sweep]
    create_svg_bar(
        "graph_6_roc_level_vs_amplification.svg",
        "Graph 6: Recursive ROC Level vs Operator Amplification Factor OAF",
        x_lvl,
        y_lvl_oaf,
        "OAF at Recursive Level m",
        color="#94e2d5",
        threshold_y=1.0,
        threshold_label="Break-even OAF = 1.0",
    )

    # Graph 7: ROC Level vs Representation Size (bytes per candidate)
    y_lvl_bytes = [
        entry["representation_bytes"] / entry["total_hashes_represented"]
        for entry in level_sweep
    ]
    create_svg_bar(
        "graph_7_roc_level_vs_representation_size.svg",
        "Graph 7: Recursive ROC Level vs Memory Footprint (Bytes / Candidate)",
        x_lvl,
        y_lvl_bytes,
        "Representation Footprint (Bytes / Hash)",
        color="#f9e2af",
    )

    # Graph 8: ROC Level vs Transformation Cost (ops per candidate)
    y_lvl_trans_cost = [
        entry["c_transformation"] / entry["total_hashes_represented"]
        for entry in level_sweep
    ]
    create_svg_bar(
        "graph_8_roc_level_vs_transformation_cost.svg",
        "Graph 8: Recursive ROC Level vs Physical Transformation Cost (Ops / Hash)",
        x_lvl,
        y_lvl_trans_cost,
        "Transformation Operations per Hash",
        color="#eba0ac",
    )

    # Graph 9: SHA Rounds vs ROC Compression
    rounds_sweep = roc_sweep_data["rounds_sweep"]
    x_r = [f"R{entry['rounds']}" for entry in rounds_sweep]
    y_r_oaf = [entry["oaf"] for entry in rounds_sweep]
    create_svg_line(
        "graph_9_sha_rounds_vs_roc_compression.svg",
        "Graph 9: SHA-256 Round Count vs Operator Amplification Factor OAF",
        x_r,
        y_r_oaf,
        "SHA Round Count",
        "OAF across Rounds (Pass 1 & Pass 2)",
        color="#b4befe",
        baseline_y=1.0,
        baseline_label="Break-even OAF = 1.0",
    )

    # Graph 10: Memory vs Represented Logical Work
    x_mem = [f"{entry['N']/1e6:.1f}M" for entry in ledger]
    # Memory footprint in KB for tracking N states
    y_mem_kb = [(entry["N"] * 32) / 1024.0 for entry in ledger]
    create_svg_line(
        "graph_10_memory_vs_represented_logical_work.svg",
        "Graph 10: Represented Candidates N vs Working Set Memory Footprint",
        x_mem,
        y_mem_kb,
        "Total Candidates N (Millions)",
        "Peak State Memory Footprint (KB)",
        color="#a6e3a1",
    )

    print("\nAll 10 required vector SVG graphs successfully generated!")


if __name__ == "__main__":
    main()
