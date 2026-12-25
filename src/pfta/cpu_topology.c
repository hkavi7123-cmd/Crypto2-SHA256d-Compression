#define _CRT_SECURE_NO_WARNINGS 1
#include "cpu_topology.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <intrin.h>
#include <powerbase.h>

#pragma comment(lib, "powrprof.lib")

typedef struct _PROCESSOR_POWER_INFORMATION {
    ULONG Number;
    ULONG MaxMhz;
    ULONG CurrentMhz;
    ULONG MhzLimit;
    ULONG MaxIdleState;
    ULONG CurrentIdleState;
} PROCESSOR_POWER_INFORMATION, *PPROCESSOR_POWER_INFORMATION;

bool cpu_topology_init(CPUTopology *topo) {
    if (!topo) return false;
    memset(topo, 0, sizeof(*topo));

    /* 1. CPU Brand String */
    int cpuInfo[4];
    __cpuid(cpuInfo, 0x80000000);
    if ((unsigned int)cpuInfo[0] >= 0x80000004) {
        char *brand = topo->cpu_brand;
        for (int i = 0; i < 3; ++i) {
            __cpuid((int*)(brand + 16 * i), 0x80000002 + i);
        }
    }

    /* 2. Logical processor count */
    SYSTEM_INFO sys;
    GetSystemInfo(&sys);
    topo->total_logical_processors = (int)sys.dwNumberOfProcessors;
    topo->all_logical_mask = (KAFFINITY)((1ULL << topo->total_logical_processors) - 1);

    /* 3. Query Processor Core Information */
    DWORD length = 0;
    GetLogicalProcessorInformationEx(RelationProcessorCore, NULL, &length);
    if (GetLastError() != ERROR_INSUFFICIENT_BUFFER || length == 0) {
        return false;
    }

    PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX buffer = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)malloc(length);
    if (!buffer) return false;

    if (!GetLogicalProcessorInformationEx(RelationProcessorCore, buffer, &length)) {
        free(buffer);
        return false;
    }

    BYTE *ptr = (BYTE*)buffer;
    BYTE *end = ptr + length;
    int core_idx = 0;

    topo->e_core_mask = 0;
    topo->p_core_mask = 0;
    topo->p_core_primary_mask = 0;
    topo->all_physical_mask = 0;

    while (ptr < end && core_idx < MAX_TOPOLOGY_CORES) {
        PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX info = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)ptr;
        if (info->Relationship == RelationProcessorCore) {
            PhysicalCoreInfo *c = &topo->cores[core_idx];
            c->core_id = core_idx;
            c->efficiency_class = info->Processor.EfficiencyClass;
            c->has_smt = (info->Processor.Flags & 1) != 0;
            c->mask = info->Processor.GroupMask[0].Mask;
            c->thread_count = 0;

            int primary_cpu = -1;
            for (int bit = 0; bit < 64; ++bit) {
                if (c->mask & ((KAFFINITY)1 << bit)) {
                    c->logical_cpus[c->thread_count++] = bit;
                    if (primary_cpu < 0) primary_cpu = bit;
                }
            }

            if (c->efficiency_class > 0) {
                c->type = CORE_TYPE_P_CORE;
                topo->p_core_count++;
                topo->p_core_mask |= c->mask;
                if (primary_cpu >= 0) {
                    topo->p_core_primary_mask |= ((KAFFINITY)1 << primary_cpu);
                }
            } else {
                c->type = CORE_TYPE_E_CORE;
                topo->e_core_count++;
                topo->e_core_mask |= c->mask;
            }

            if (primary_cpu >= 0) {
                topo->all_physical_mask |= ((KAFFINITY)1 << primary_cpu);
            }
            core_idx++;
        }
        ptr += info->Size;
    }
    topo->total_physical_cores = core_idx;
    free(buffer);

    /* 4. Query Frequency & OS Power Policy Status */
    topo->frequency_control_available = false;
    ULONG ppi_size = sizeof(PROCESSOR_POWER_INFORMATION) * topo->total_logical_processors;
    PPROCESSOR_POWER_INFORMATION ppi = (PPROCESSOR_POWER_INFORMATION)malloc(ppi_size);
    if (ppi) {
        LONG status = CallNtPowerInformation(ProcessorInformation, NULL, 0, ppi, ppi_size);
        if (status == 0 && topo->total_logical_processors > 0) {
            topo->current_frequency_mhz = ppi[0].CurrentMhz;
            topo->max_frequency_mhz = ppi[0].MaxMhz;
        }
        free(ppi);
    }

    return true;
}

void cpu_topology_print(const CPUTopology *topo) {
    if (!topo) return;

    printf("================================================================================\n");
    printf("CPU TOPOLOGY & HARDWARE DISCOVERY\n");
    printf("================================================================================\n");
    printf("Processor Brand:        %s\n", topo->cpu_brand[0] ? topo->cpu_brand : "Unknown");
    printf("Total Logical CPUs:     %d threads\n", topo->total_logical_processors);
    printf("Total Physical Cores:   %d cores (%d P-cores, %d E-cores)\n",
           topo->total_physical_cores, topo->p_core_count, topo->e_core_count);
    printf("Gracemont E-Core Mask:  0x%016llX (%d cores)\n",
           (unsigned long long)topo->e_core_mask, topo->e_core_count);
    printf("Golden Cove P-Core Mask:0x%016llX (%d cores, SMT: 8 threads)\n",
           (unsigned long long)topo->p_core_mask, topo->p_core_count);
    printf("All Physical Mask:      0x%016llX\n", (unsigned long long)topo->all_physical_mask);
    printf("All Logical Mask:       0x%016llX\n", (unsigned long long)topo->all_logical_mask);
    if (topo->max_frequency_mhz > 0) {
        printf("Current / Max Clock:    %u MHz / %u MHz\n", topo->current_frequency_mhz, topo->max_frequency_mhz);
    }
    printf("OS Frequency Control:   %s\n",
           topo->frequency_control_available ? "AVAILABLE" : "UNAVAILABLE (Controlled via Workload/Affinity)");
    printf("--------------------------------------------------------------------------------\n");
    for (int i = 0; i < topo->total_physical_cores; ++i) {
        const PhysicalCoreInfo *c = &topo->cores[i];
        printf("  Core %2d: %s | Eff=%d | SMT=%-5s | Mask=0x%04llX | CPUs=[",
               c->core_id,
               c->type == CORE_TYPE_E_CORE ? "Gracemont E-Core" : "Golden Cove P-Core",
               c->efficiency_class,
               c->has_smt ? "YES" : "NO",
               (unsigned long long)c->mask);
        for (int t = 0; t < c->thread_count; ++t) {
            printf("%d%s", c->logical_cpus[t], (t + 1 < c->thread_count) ? ", " : "");
        }
        printf("]\n");
    }
    printf("================================================================================\n");
}

KAFFINITY cpu_topology_get_worker_mask(const CPUTopology *topo, int num_workers, int mode) {
    if (!topo || num_workers <= 0) return 0;

    KAFFINITY mask = 0;
    int assigned = 0;

    if (mode == 0) {
        /* Prefer E-cores first (high energy efficiency) */
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].type == CORE_TYPE_E_CORE) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[0]);
                assigned++;
            }
        }
        /* If more workers needed, add P-core physical threads */
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].type == CORE_TYPE_P_CORE) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[0]);
                assigned++;
            }
        }
        /* If still more workers needed, add P-core SMT threads */
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].type == CORE_TYPE_P_CORE && topo->cores[i].thread_count > 1) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[1]);
                assigned++;
            }
        }
    } else if (mode == 1) {
        /* Prefer P-cores first */
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].type == CORE_TYPE_P_CORE) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[0]);
                assigned++;
            }
        }
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].type == CORE_TYPE_E_CORE) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[0]);
                assigned++;
            }
        }
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].type == CORE_TYPE_P_CORE && topo->cores[i].thread_count > 1) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[1]);
                assigned++;
            }
        }
    } else {
        /* All physical cores symmetrically */
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[0]);
            assigned++;
        }
        for (int i = 0; i < topo->total_physical_cores && assigned < num_workers; ++i) {
            if (topo->cores[i].thread_count > 1) {
                mask |= ((KAFFINITY)1 << topo->cores[i].logical_cpus[1]);
                assigned++;
            }
        }
    }

    return mask;
}
