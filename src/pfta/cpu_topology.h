#ifndef CPU_TOPOLOGY_H
#define CPU_TOPOLOGY_H

#include <stdint.h>
#include <stdbool.h>
#include <windows.h>

#ifdef __cplusplus
extern "C" {
#endif

#define MAX_TOPOLOGY_CORES 64

typedef enum {
    CORE_TYPE_E_CORE = 0, /* Gracemont Efficiency Core */
    CORE_TYPE_P_CORE = 1, /* Golden Cove Performance Core */
    CORE_TYPE_UNKNOWN = 2
} CoreType;

typedef struct {
    int core_id;
    CoreType type;
    int efficiency_class;
    bool has_smt;
    int thread_count;
    KAFFINITY mask;
    int logical_cpus[MAX_TOPOLOGY_CORES];
} PhysicalCoreInfo;

typedef struct {
    char cpu_brand[64];
    int total_logical_processors;
    int total_physical_cores;
    int p_core_count;
    int e_core_count;
    
    KAFFINITY e_core_mask;
    KAFFINITY p_core_mask;
    KAFFINITY p_core_primary_mask; /* Non-hyperthreaded physical thread per P-core */
    KAFFINITY all_physical_mask;
    KAFFINITY all_logical_mask;

    PhysicalCoreInfo cores[MAX_TOPOLOGY_CORES];

    bool frequency_control_available;
    uint32_t current_frequency_mhz;
    uint32_t max_frequency_mhz;
} CPUTopology;

/* Initialize and detect CPU topology */
bool cpu_topology_init(CPUTopology *topo);

/* Print detailed topology report to stdout */
void cpu_topology_print(const CPUTopology *topo);

/*
 * Returns an affinity mask for 'num_workers' targeting optimal cores.
 * Mode:
 *   0: Prefer E-cores first (energy-optimal)
 *   1: Prefer P-cores first (high single-thread throughput)
 *   2: Symmetric distribution across all physical cores
 */
KAFFINITY cpu_topology_get_worker_mask(const CPUTopology *topo, int num_workers, int mode);

#ifdef __cplusplus
}
#endif

#endif /* CPU_TOPOLOGY_H */
