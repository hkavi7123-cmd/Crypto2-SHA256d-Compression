"""Stage 32: Generate Vector SVG Graphs.

Generates the 12 required graphs from Section 21 of the Stage 32 specification:
1. graph_1_n_vs_operator_construction_cost.svg: N vs Operator Construction Cost
2. graph_2_n_vs_operator_application_cost.svg: N vs Operator Application Cost
3. graph_3_n_vs_total_cost.svg: N vs Total Cost
4. graph_4_n_vs_ocf.svg: N vs OCF
5. graph_5_n_vs_ccf.svg: N vs CCF
6. graph_6_n_vs_alpha.svg: N vs Alpha
7. graph_7_operator_size_vs_n.svg: Operator Size vs N
8. graph_8_transition_power_k_vs_cost.svg: Transition Power k vs Cost
9. graph_9_sha_rounds_vs_ocf.svg: SHA Rounds vs OCF
10. graph_10_sha_rounds_vs_ccf.svg: SHA Rounds vs CCF
11. graph_11_shared_operator_nodes_vs_n.svg: Shared Operator Nodes vs N
12. graph_12_operator_construction_vs_direct_sha_cost.svg: Construction vs Direct SHA Cost
"""

import os
import json
import math

RESULTS_DIR = os.path.abspath("results/stage32_operator")

with open(os.path.join(RESULTS_DIR, "scaling_results.json")) as f:
    scaling_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "operator_powering.json")) as f:
    power_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "reduced_rounds_sweep.json")) as f:
    rounds_data = json.load(f)

with open(os.path.join(RESULTS_DIR, "operator_dag.json")) as f:
    dag_data = json.load(f)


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

    for i in range(5):
        y_val = min_y + (max_y - min_y) * (i / 4.0)
        y_pos = margin["top"] + chart_h - (chart_h * (i / 4.0))
        svg.append(
            f'<line x1="{margin["left"]}" y1="{y_pos}" x2="{width - margin["right"]}" y2="{y_pos}" stroke="#313244" stroke-dasharray="4"/>'
        )
        if max_y >= 1e6:
            lbl_str = f"{y_val/1e6:.1f}M"
        elif max_y >= 1e3:
            lbl_str = f"{y_val/1e3:.1f}k"
        elif max_y < 10:
            lbl_str = f"{y_val:.2f}"
        else:
            lbl_str = f"{y_val:.1f}"
        svg.append(
            f'<text x="{margin["left"] - 10}" y="{y_pos + 4}" fill="#a6adc8" font-family="sans-serif" font-size="11" text-anchor="end">{lbl_str}</text>'
        )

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

    N_pts = len(y_values)
    points = []
    for idx, (xl, yv) in enumerate(zip(x_labels, y_values)):
        px = margin["left"] + (idx / max(1, N_pts - 1)) * chart_w
        py = margin["top"] + chart_h - ((yv - min_y) / (max_y - min_y)) * chart_h
        points.append((px, py))

    path_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in points)
    svg.append(
        f'<path d="{path_d}" fill="none" stroke="{color}" stroke-width="3"/>'
    )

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
    x_n = [f"2^{int(math.log2(entry['N']))}" for entry in ledger]

    # Graph 1: N vs Operator Construction Cost (fixed shared setup = 144 ops)
    y_construct = [144.0 for _ in ledger]
    create_svg_line(
        "graph_1_n_vs_operator_construction_cost.svg",
        "Graph 1: Candidate Count N vs Operator Construction Cost",
        x_n,
        y_construct,
        "Candidate Count N",
        "Construction Operations C_construct",
        color="#cba6f7",
    )

    # Graph 2: N vs Operator Application Cost
    y_apply = [entry["N"] * (3000 - 88) for entry in ledger]
    create_svg_line(
        "graph_2_n_vs_operator_application_cost.svg",
        "Graph 2: Candidate Count N vs Operator Application Cost",
        x_n,
        y_apply,
        "Candidate Count N",
        "Application Operations C_apply(N)",
        color="#89b4fa",
    )

    # Graph 3: N vs Total Cost C(N)
    y_cost = [entry["c_total"] for entry in ledger]
    create_svg_line(
        "graph_3_n_vs_total_cost.svg",
        "Graph 3: Candidate Count N vs Total Computational Cost C(N)",
        x_n,
        y_cost,
        "Candidate Count N",
        "Total Physical Operations C(N)",
        color="#fab387",
    )

    # Graph 4: N vs OCF
    y_ocf = [entry["ocf"] for entry in ledger]
    create_svg_line(
        "graph_4_n_vs_ocf.svg",
        "Graph 4: Candidate Count N vs Operator Compression Factor OCF(N)",
        x_n,
        y_ocf,
        "Candidate Count N",
        "Operator Compression Factor OCF(N)",
        color="#a6e3a1",
        baseline_y=1.0,
        baseline_label="Break-even OCF = 1.0",
    )

    # Graph 5: N vs CCF
    y_ccf = [entry["ccf"] for entry in ledger]
    create_svg_line(
        "graph_5_n_vs_ccf.svg",
        "Graph 5: Candidate Count N vs Computational Compression Factor CCF(N)",
        x_n,
        y_ccf,
        "Candidate Count N",
        "Computational Compression Factor CCF(N)",
        color="#94e2d5",
        baseline_y=1.0,
        baseline_label="Baseline CCF = 1.0x",
    )

    # Graph 6: N vs Alpha (Local Scaling Exponent)
    y_alphas = []
    x_alpha_labels = []
    for i in range(len(ledger) - 1):
        n1, n2 = ledger[i]["N"], ledger[i + 1]["N"]
        c1, c2 = ledger[i]["c_total"], ledger[i + 1]["c_total"]
        local_alpha = math.log(c2 / c1) / math.log(n2 / n1)
        y_alphas.append(local_alpha)
        x_alpha_labels.append(f"2^{int(math.log2(n2))}")

    create_svg_line(
        "graph_6_n_vs_alpha.svg",
        "Graph 6: Local Scaling Exponent alpha across Workload Size N",
        x_alpha_labels,
        y_alphas,
        "Candidate Count N",
        "Scaling Exponent alpha (C(N) ~ N^alpha)",
        color="#f38ba8",
        baseline_y=1.0,
        baseline_label="Linear Scaling (alpha = 1.0)",
    )

    # Graph 7: Operator Size vs N (bytes)
    y_op_bytes = [1024 + entry["N"] * 32 for entry in ledger]
    create_svg_line(
        "graph_7_operator_size_vs_n.svg",
        "Graph 7: Candidate Count N vs Total Operator Memory Footprint",
        x_n,
        y_op_bytes,
        "Candidate Count N",
        "Operator Representation Footprint (Bytes)",
        color="#f9e2af",
    )

    # Graph 8: Transition Power k vs Cost (powering comparison)
    x_k = [f"k={entry['k']}" for entry in power_data[:7]]
    y_k_seq = [entry["c_sequential"] for entry in power_data[:7]]
    y_k_comp = [entry["c_composed_symbolic"] for entry in power_data[:7]]
    create_svg_bar(
        "graph_8_transition_power_k_vs_cost.svg",
        "Graph 8: Transition Power k vs Sequential Application Cost (Ops)",
        x_k,
        y_k_seq,
        "Sequential Operations k * 48",
        color="#eba0ac",
    )

    # Graph 9: SHA Rounds vs OCF
    x_r = [f"R{entry['rounds']}" for entry in rounds_data]
    y_r_ocf = [entry["ocf"] for entry in rounds_data]
    create_svg_line(
        "graph_9_sha_rounds_vs_ocf.svg",
        "Graph 9: SHA-256 Round Count vs Operator Compression Factor OCF",
        x_r,
        y_r_ocf,
        "Round Count",
        "Operator Compression Factor OCF",
        color="#b4befe",
        baseline_y=1.0,
        baseline_label="Break-even OCF = 1.0",
    )

    # Graph 10: SHA Rounds vs CCF
    y_r_ccf = [entry["ccf"] for entry in rounds_data]
    create_svg_line(
        "graph_10_sha_rounds_vs_ccf.svg",
        "Graph 10: SHA-256 Round Count vs Computational Compression Factor CCF",
        x_r,
        y_r_ccf,
        "Round Count",
        "Computational Compression Factor CCF",
        color="#a6e3a1",
        baseline_y=1.0,
        baseline_label="Baseline CCF = 1.0x",
    )

    # Graph 11: Shared Operator Nodes vs N (DAG sharing ratio)
    x_dag = [f"N={entry['N']}" for entry in dag_data]
    y_dag_sharing = [entry["sharing_ratio"] * 100.0 for entry in dag_data]
    create_svg_line(
        "graph_11_shared_operator_nodes_vs_n.svg",
        "Graph 11: Candidate Count N vs DAG Operator Sharing Ratio (%)",
        x_dag,
        y_dag_sharing,
        "Candidate Count N",
        "Shared Subexpression Nodes (%)",
        color="#89dceb",
    )

    # Graph 12: Operator Construction vs Direct SHA Cost
    # Ratio C_construct / (N * C_SHA)
    y_construct_ratio = [(144.0 / (entry["N"] * 3000)) * 100.0 for entry in ledger]
    create_svg_line(
        "graph_12_operator_construction_vs_direct_sha_cost.svg",
        "Graph 12: Operator Construction Overhead Relative to Workload (%)",
        x_n,
        y_construct_ratio,
        "Candidate Count N",
        "Construction Overhead / Total Work (%)",
        color="#f5c2e7",
    )

    print("\nAll 12 required vector SVG graphs successfully generated!")


if __name__ == "__main__":
    main()
