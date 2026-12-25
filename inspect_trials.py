import json

d = json.load(open("results/energy_sweep_raw.json"))
for x in d["batch_size_sweep"]:
    if x["name"] == "Batch-Sweep N=1048576":
        print(f"Configuration: {x['name']}")
        print(f"Batch size: {x['batch_size']}, repeats: {x['total_hashes_measured'] // x['batch_size']}")
        for t in x["trials"]:
            print(f"Trial {t['trial_id']:2d}: J/out={t['joules_per_output']:.6e} | Ratio={t['compression_ratio']:6.2f}x | Watts={t['watts']:5.1f} | MH/s={t['throughput_mops']:5.1f}")
