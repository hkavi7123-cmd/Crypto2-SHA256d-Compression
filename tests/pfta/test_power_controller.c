#include <stdio.h>
#include <assert.h>
#include <string.h>
#include "../../src/pfta/power_controller.h"

int main(void) {
    printf("--- Running test_power_controller ---\n");

    PowerController pc;
    power_controller_init(&pc, 25.0, 0.95, 1, 4, 65536);

    assert(pc.p_budget_watts == 25.0);
    assert(pc.p_limit_watts == 23.75); /* 25.0 * 0.95 */
    assert(pc.current_workers == 1); /* Starts conservatively */
    printf("  [PASS] Controller initialized with P_budget=%.2fW, P_limit=%.2fW, Workers=%d\n",
           pc.p_budget_watts, pc.p_limit_watts, pc.current_workers);

    /* Test 1: Low power (10W), large headroom (13.75W) -> UNDERUTILIZED, worker scale up */
    power_controller_update(&pc, 10.0, 8.0, 25.0);
    assert(pc.current_state == PFTA_STATE_UNDERUTILIZED);
    assert(pc.current_workers == 2);
    printf("  [PASS] Underutilized state transitions workers 1 -> 2\n");

    /* Scale up to max workers */
    power_controller_update(&pc, 11.0, 9.0, 50.0);
    assert(pc.current_workers == 3);
    power_controller_update(&pc, 12.0, 10.0, 75.0);
    assert(pc.current_workers == 4);

    /* When at max workers and power still low -> COMPUTE_LIMITED */
    power_controller_update(&pc, 13.0, 11.0, 100.0);
    assert(pc.current_state == PFTA_STATE_COMPUTE_LIMITED);
    assert(pc.identified_bottleneck == BOTTLENECK_CPU_COMPUTE_LIMITED);
    printf("  [PASS] Compute-limited saturation correctly identified\n");

    /* Test 2: Power spike (25W >= 23.75W limit) -> POWER_LIMITED, worker scale down */
    power_controller_update(&pc, 25.0, 20.0, 90.0);
    assert(pc.current_state == PFTA_STATE_POWER_LIMITED);
    assert(pc.identified_bottleneck == BOTTLENECK_POWER_LIMITED);
    assert(pc.current_workers == 3);
    printf("  [PASS] Power-limited throttle scales workers 4 -> 3\n");

    /* Test 3: Normal operating point (23.0W) -> NORMAL */
    power_controller_update(&pc, 23.0, 18.0, 80.0);
    assert(pc.current_state == PFTA_STATE_NORMAL);
    printf("  [PASS] Normal state within safety margin\n");

    printf("ALL POWER CONTROLLER TESTS PASSED\n");
    return 0;
}
