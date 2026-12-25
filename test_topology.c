#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <windows.h>

int main(void) {
    DWORD length = 0;
    GetLogicalProcessorInformationEx(RelationProcessorCore, NULL, &length);
    if (GetLastError() != ERROR_INSUFFICIENT_BUFFER || length == 0) {
        printf("GetLogicalProcessorInformationEx length query failed\n");
        return 1;
    }

    PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX buffer = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)malloc(length);
    if (!buffer) return 1;

    if (!GetLogicalProcessorInformationEx(RelationProcessorCore, buffer, &length)) {
        printf("GetLogicalProcessorInformationEx call failed\n");
        free(buffer);
        return 1;
    }

    BYTE *ptr = (BYTE*)buffer;
    BYTE *end = ptr + length;
    int core_id = 0;

    printf("=================================================================\n");
    printf("  CPU TOPOLOGY VIA GetLogicalProcessorInformationEx\n");
    printf("=================================================================\n");

    while (ptr < end) {
        PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX info = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)ptr;
        if (info->Relationship == RelationProcessorCore) {
            BYTE eff = info->Processor.EfficiencyClass;
            BYTE flags = info->Processor.Flags;
            bool smt = (flags & 1) != 0;
            KAFFINITY mask = info->Processor.GroupMask[0].Mask;

            printf("Core %d: EfficiencyClass=%d (%s), SMT=%s, Mask=0x%llx, Logical CPUs=[",
                   core_id, eff, eff > 0 ? "P-Core / Golden Cove" : "E-Core / Gracemont",
                   smt ? "True" : "False", (unsigned long long)mask);

            bool first = true;
            for (int bit = 0; bit < 64; ++bit) {
                if (mask & ((KAFFINITY)1 << bit)) {
                    if (!first) printf(", ");
                    printf("%d", bit);
                    first = false;
                }
            }
            printf("]\n");
            core_id++;
        }
        ptr += info->Size;
    }
    free(buffer);
    return 0;
}
