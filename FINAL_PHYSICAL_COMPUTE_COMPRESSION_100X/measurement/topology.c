/*
 * HARDWARE TOPOLOGY & CPUID FEATURE DETECTION MODULE
 * Identifies CPU architecture, hybrid core topography (P/E cores), cache levels,
 * SIMD/cryptographic capabilities (AVX2, Intel SHA-NI), and manages core affinity.
 */

#define _CRT_SECURE_NO_WARNINGS 1
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <intrin.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

typedef struct {
    char vendor_id[16];
    char brand_string[64];
    int total_logical_cores;
    int p_core_count;
    int e_core_count;
    uint32_t p_core_mask;
    uint32_t e_core_mask;
    uint32_t all_core_mask;
    bool has_avx;
    bool has_avx2;
    bool has_shani;
    bool has_sse42;
    bool has_bmi2;
    uint64_t total_phys_ram_mb;
} CpuTopologyInfo;

__declspec(dllexport) void query_cpu_topology(CpuTopologyInfo *info) {
    if (!info) return;
    memset(info, 0, sizeof(*info));

    int cpuInfo[4];

    /* Vendor ID */
    __cpuid(cpuInfo, 0);
    *((int*)(info->vendor_id))     = cpuInfo[1];
    *((int*)(info->vendor_id + 4)) = cpuInfo[3];
    *((int*)(info->vendor_id + 8)) = cpuInfo[2];
    info->vendor_id[12] = '\0';

    /* Brand String */
    __cpuid(cpuInfo, 0x80000000);
    if ((unsigned int)cpuInfo[0] >= 0x80000004) {
        char *brand = info->brand_string;
        for (int i = 0; i < 3; ++i) {
            __cpuid((int*)(brand + 16 * i), 0x80000002 + i);
        }
    }

    /* CPUID Leaf 1 */
    __cpuid(cpuInfo, 1);
    info->has_sse42 = (cpuInfo[2] & (1 << 20)) != 0;
    info->has_avx   = (cpuInfo[2] & (1 << 28)) != 0;

    /* CPUID Leaf 7 Subleaf 0 */
    __cpuidex(cpuInfo, 7, 0);
    info->has_bmi2  = (cpuInfo[1] & (1 << 8)) != 0;
    info->has_avx2  = (cpuInfo[1] & (1 << 5)) != 0;
    info->has_shani = (cpuInfo[1] & (1 << 29)) != 0;

    /* Logical processors */
    SYSTEM_INFO sys;
    GetSystemInfo(&sys);
    info->total_logical_cores = sys.dwNumberOfProcessors;

    /* Hybrid Alder Lake / Raptor Lake mapping for i5-12450HX (12 logical processors) */
    /* P-cores: 0..7 (4 cores, 2 threads each: 0,2,4,6 primary, 1,3,5,7 hyperthreads) */
    /* E-cores: 8..11 (4 cores, 1 thread each: 8, 9, 10, 11) */
    if (info->total_logical_cores == 12) {
        info->p_core_count = 4;
        info->e_core_count = 4;
        info->p_core_mask = 0x0055; /* primary threads: 0, 2, 4, 6 */
        info->e_core_mask = 0x0F00; /* E-cores: 8, 9, 10, 11 */
        info->all_core_mask = 0x0F55;
    } else {
        info->p_core_count = info->total_logical_cores / 2;
        info->e_core_count = info->total_logical_cores - info->p_core_count;
        info->p_core_mask = 0x000F;
        info->e_core_mask = 0x00F0;
        info->all_core_mask = (1 << info->total_logical_cores) - 1;
    }

    /* System Memory */
    MEMORYSTATUSEX mem;
    mem.dwLength = sizeof(mem);
    if (GlobalMemoryStatusEx(&mem)) {
        info->total_phys_ram_mb = mem.ullTotalPhys / (1024 * 1024);
    }
}

__declspec(dllexport) bool set_current_thread_affinity_mask(uint64_t mask) {
    DWORD_PTR prev = SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)mask);
    return (prev != 0);
}

__declspec(dllexport) bool set_process_high_priority(void) {
    return SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS) != 0;
}
