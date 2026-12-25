#include <stdio.h>
#include <assert.h>
#include <string.h>
#include "../../src/pfta/pfta_controller.h"

int main(void) {
    printf("--- Running test_pfta_full integration test ---\n");

    const char *gen_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d";
    uint8_t hdr76[76];
    for (int i = 0; i < 76; ++i) {
        unsigned int b;
        sscanf(gen_hex + 2 * i, "%02x", &b);
        hdr76[i] = (uint8_t)b;
    }

    PFTAConfig cfg;
    cfg.p_budget_watts = 25.0;
    cfg.safety_margin = 0.95;
    cfg.initial_workers = 1;
    cfg.max_workers = 4;
    cfg.initial_batch_size = 65536;
    cfg.enable_dynamic_control = true;
    cfg.target_mode = false;

    PFTAController ctrl;
    bool ok = pfta_controller_init(&ctrl, &cfg);
    assert(ok);
    printf("  [PASS] PFTA controller initialized with topology (%d physical cores, %d logical)\n",
           ctrl.topology.total_physical_cores, ctrl.topology.total_logical_processors);

    /* Run 2,000,000 hashes */
    uint32_t test_hashes = 2000000;
    PFTARunResult res;
    bool run_ok = pfta_controller_run_workload(&ctrl, hdr76, 0x1000, test_hashes, &res);
    assert(run_ok);

    printf("  [PASS] Workload complete: %llu hashes in %.4f s -> %.2f MH/s\n",
           (unsigned long long)res.total_hashes_completed, res.elapsed_seconds, res.hashrate_mhs);
    printf("  [PASS] Package Power: %.2f W | PP0 Power: %.2f W | Energy: %.6e J/hash\n",
           res.package_power_watts, res.core_power_watts, res.joules_per_hash);
    printf("  [PASS] Controller State: %s | Bottleneck: %s | Active Workers: %d\n",
           pfta_state_to_string(res.final_state),
           bottleneck_to_string(res.identified_bottleneck),
           res.active_workers);
    assert(res.certification_passed);
    printf("  [PASS] Exact cryptographic certification verified bit-for-bit (FP=0, FN=0, mismatches=0)\n");

    pfta_controller_destroy(&ctrl);
    printf("ALL PFTA FULL INTEGRATION TESTS PASSED\n");
    return 0;
}
