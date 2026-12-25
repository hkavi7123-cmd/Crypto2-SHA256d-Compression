import json

def generate_markdown_tables():
    with open('artifacts/stage2/stage2_results.json') as f:
        data = json.load(f)

    out = []
    out.append("### SECTION 27 RESULTS TABLE\n")
    out.append("| Tier | Workload | N | Independent Work | Shared Work | Residual Work | Overhead | Total Work | CCR | mu(N) | Exactness | Classification |")
    out.append("| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |")
    for tier_key in ['tier1', 'tier2', 'tier3']:
        t = data[tier_key]
        for row in t['scaling_results']:
            overhead = row['construction_cost'] + row['lookup_cost'] + row['verification_cost'] + row['transfer_cost']
            out.append(f"| {row['tier']} | {row['workload']} | {row['N']:,} | {row['independent_work']:,.0f} | {row['shared_work']:,.0f} | {row['residual_work']:,.0f} | {overhead:,.0f} | {row['total_work']:,.0f} | {row['ccr']:.4f}x | {row['mu_N']:.4f} | {row['exact']} | {row['classification']} |")

    out.append("\n### SECTION 28 RESOURCE TABLE\n")
    out.append("| Tier | N | ALU | Memory (bytes) | Lookup | Construction | Verification | Transfer | Total |")
    out.append("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    with open('artifacts/stage2/ledgers/stage2_resource_ledger.json', encoding='utf-8') as f:
        resources = json.load(f)
    for r in resources:
        out.append(f"| {r['tier']} | {r['N']:,} | {r['alu']:,.0f} | {r['memory_bytes']:,} | {r['lookup']:,.0f} | {r['construction']:,.0f} | {r['verification']:,.0f} | {r['transfer']:,.0f} | {r['total']:,.0f} |")

    out.append("\n### SECTION 29 COMPARISON TABLE\n")
    out.append("| Property | Tier 1 N-body/FMM | Tier 2 FDTD/PDE | Tier 3 SHA-256d |")
    out.append("| :--- | ---: | ---: | ---: |")
    with open('artifacts/stage2/stage2_comparison.json', encoding='utf-8') as f:
        comp = json.load(f)
    for prop, vals in comp.items():
        out.append(f"| {prop} | {vals['Tier 1 N-body/FMM']} | {vals['Tier 2 FDTD/PDE']} | {vals['Tier 3 SHA-256d']} |")

    content = "\n".join(out)
    with open('artifacts/stage2/tables.md', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Tables generated successfully in artifacts/stage2/tables.md")

if __name__ == '__main__':
    generate_markdown_tables()
