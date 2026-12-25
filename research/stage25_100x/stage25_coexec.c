#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdbool.h>
#include <windows.h>

#include "telemetry_pdh.h"
#include "oracle_validator.h"

#define FROZEN_BASELINE_JOULES 1.405988e-5
#define TARGET_100X_JOULES     1.405988e-7

/* External Native 2-Way Energy-Optimal SHA-NI Kernel */
extern void masm_energy_opt_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

/* Bitcoin Genesis Block Header (76 bytes) */
static const char *GENESIS_HEX = 
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d";

static void get_genesis_header(uint8_t hdr[76]) {
    for (int i = 0; i < 76; ++i) {
        unsigned int b;
        sscanf(GENESIS_HEX + 2 * i, "%02x", &b);
        hdr[i] = (uint8_t)b;
    }
}

static void compute_midstate_pre(const uint8_t header76[76], uint32_t midstate[8]) {
    static const uint32_t K256[64] = {
        0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U,
        0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
        0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
        0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
        0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU,
        0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
        0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U,
        0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
        0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
        0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
        0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U,
        0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
        0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U,
        0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
        0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
        0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
    };
    #define ROTR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))
    #define CH(x, y, z) (((x) & (y)) ^ (~(x) & (z)))
    #define MAJ(x, y, z) (((x) & (y)) ^ ((x) & (z)) ^ ((y) & (z)))
    #define EP0(x) (ROTR(x, 2) ^ ROTR(x, 13) ^ ROTR(x, 22))
    #define EP1(x) (ROTR(x, 6) ^ ROTR(x, 11) ^ ROTR(x, 25))
    #define SIG0(x) (ROTR(x, 7) ^ ROTR(x, 18) ^ ((x) >> 3))
    #define SIG1(x) (ROTR(x, 17) ^ ROTR(x, 19) ^ ((x) >> 10))

    uint32_t state[8] = {
        0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
        0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
    };
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)header76[4 * i] << 24) |
               ((uint32_t)header76[4 * i + 1] << 16) |
               ((uint32_t)header76[4 * i + 2] << 8) |
               ((uint32_t)header76[4 * i + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        W[i] = SIG1(W[i - 2]) + W[i - 7] + SIG0(W[i - 15]) + W[i - 16];
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t T1 = h + EP1(e) + CH(e, f, g) + K256[i] + W[i];
        uint32_t T2 = EP0(a) + MAJ(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }
    midstate[0] = state[0] + a; midstate[1] = state[1] + b;
    midstate[2] = state[2] + c; midstate[3] = state[3] + d;
    midstate[4] = state[4] + e; midstate[5] = state[5] + f;
    midstate[6] = state[6] + g; midstate[7] = state[7] + h;
}

typedef struct {
    uint64_t hashes;
    double elapsed_s;
    double mhs;
    double pkg_joules;
    double pp0_joules;
    double pkg_watts;
    double pp0_watts;
    double non_pp0_watts;
    double j_per_hash_pkg;
    double j_per_hash_pp0;
    double compression_pkg;
    double compression_pp0;
    bool exact;
} RunRecord;

typedef struct {
    const uint32_t *midstate;
    uint32_t W0, W1, W2;
    uint32_t start_nonce;
    uint32_t count;
    int core_id;
    int thread_priority;
} ThreadWorkArg;

static DWORD WINAPI thread_worker_exec(LPVOID p) {
    ThreadWorkArg *arg = (ThreadWorkArg*)p;
    if (arg->core_id >= 0) {
        DWORD_PTR mask = ((DWORD_PTR)1) << arg->core_id;
        SetThreadAffinityMask(GetCurrentThread(), mask);
    }
    SetThreadPriority(GetCurrentThread(), arg->thread_priority);
    masm_energy_opt_batch(arg->midstate, arg->W0, arg->W1, arg->W2, arg->start_nonce, arg->count, NULL);
    return 0;
}

/* Executes a run across specified cores with independent nonce ranges */
static void execute_coexec_run(
    TelemetryEngine *te,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t total_hashes,
    int num_workers,
    const int *core_ids,
    const int *priorities,
    const double *work_shares, // NULL for equal distribution
    RunRecord *out_rec
) {
    memset(out_rec, 0, sizeof(*out_rec));
    uint32_t midstate[8];
    compute_midstate_pre(header76, midstate);

    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) | ((uint32_t)header76[66] << 8) | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) | ((uint32_t)header76[70] << 8) | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) | ((uint32_t)header76[74] << 8) | ((uint32_t)header76[75]);

    /* Warm-up: 500,000 hashes per worker to stabilize clocks */
    for (int t = 0; t < num_workers; ++t) {
        masm_energy_opt_batch(midstate, W0, W1, W2, 0, 500000, NULL);
    }
    Sleep(50);

    /* Allocate work per worker */
    uint32_t *counts = (uint32_t*)malloc(sizeof(uint32_t) * num_workers);
    uint32_t sum_assigned = 0;
    if (work_shares) {
        for (int t = 0; t < num_workers; ++t) {
            uint32_t c = (uint32_t)(total_hashes * work_shares[t]);
            c = (c + 1) & ~1U; // Ensure even for 2-way kernel
            counts[t] = c;
            sum_assigned += c;
        }
        // Adjust remainder to worker 0
        if (sum_assigned < total_hashes) {
            counts[0] += (total_hashes - sum_assigned);
        }
    } else {
        uint32_t per_worker = (total_hashes / num_workers) & ~1U;
        for (int t = 0; t < num_workers; ++t) {
            counts[t] = (t == num_workers - 1) ? (total_hashes - t * per_worker) : per_worker;
        }
    }

    HANDLE *threads = (HANDLE*)malloc(sizeof(HANDLE) * num_workers);
    ThreadWorkArg *args = (ThreadWorkArg*)malloc(sizeof(ThreadWorkArg) * num_workers);

    telemetry_pdh_start(te);

    uint32_t cur_nonce = start_nonce;
    for (int t = 0; t < num_workers; ++t) {
        args[t].midstate = midstate;
        args[t].W0 = W0; args[t].W1 = W1; args[t].W2 = W2;
        args[t].start_nonce = cur_nonce;
        args[t].count = counts[t];
        args[t].core_id = core_ids[t];
        args[t].thread_priority = priorities ? priorities[t] : THREAD_PRIORITY_NORMAL;
        cur_nonce += counts[t];
        threads[t] = CreateThread(NULL, 0, thread_worker_exec, &args[t], 0, NULL);
    }

    WaitForMultipleObjects(num_workers, threads, TRUE, INFINITE);

    TelemetryResult tr;
    telemetry_pdh_stop(te, &tr);

    for (int t = 0; t < num_workers; ++t) CloseHandle(threads[t]);
    free(threads);
    free(args);
    free(counts);

    double el = tr.elapsed_seconds > 0.0 ? tr.elapsed_seconds : 1e-9;
    double mhs = ((double)total_hashes / el) / 1e6;
    double jph_pkg = tr.pkg_energy_joules / (double)total_hashes;
    double jph_pp0 = tr.pp0_energy_joules / (double)total_hashes;

    out_rec->hashes = total_hashes;
    out_rec->elapsed_s = el;
    out_rec->mhs = mhs;
    out_rec->pkg_joules = tr.pkg_energy_joules;
    out_rec->pp0_joules = tr.pp0_energy_joules;
    out_rec->pkg_watts = tr.pkg_power_watts;
    out_rec->pp0_watts = tr.pp0_power_watts;
    out_rec->non_pp0_watts = tr.pkg_power_watts - tr.pp0_power_watts;
    out_rec->j_per_hash_pkg = jph_pkg;
    out_rec->j_per_hash_pp0 = jph_pp0;
    out_rec->compression_pkg = FROZEN_BASELINE_JOULES / jph_pkg;
    out_rec->compression_pp0 = FROZEN_BASELINE_JOULES / jph_pp0;

    /* Exactness spot-check */
    uint8_t sample_hdr[80];
    memcpy(sample_hdr, header76, 76);
    sample_hdr[76] = 0xAA; sample_hdr[77] = 0xBB; sample_hdr[78] = 0xCC; sample_hdr[79] = 0xDD;
    uint8_t act[64], exp[32];
    ref_oracle_sha256d(sample_hdr, 80, exp);
    masm_energy_opt_batch(midstate, W0, W1, W2, 0xDDCCBBAA, 2, act);
    out_rec->exact = (memcmp(act, exp, 32) == 0);
}

typedef struct {
    double min;
    double max;
    double median;
    double mean;
    double stddev;
    double cv_percent;
    double ci95_low;
    double ci95_high;
} StatDist;

static int cmp_dbl(const void *a, const void *b) {
    double da = *(const double*)a, db = *(const double*)b;
    return (da < db) ? -1 : (da > db) ? 1 : 0;
}

static void compute_stat_dist(const double *arr, int n, StatDist *out) {
    if (!arr || n <= 0 || !out) return;
    double *s = (double*)malloc(sizeof(double) * n);
    memcpy(s, arr, sizeof(double) * n);
    qsort(s, n, sizeof(double), cmp_dbl);

    out->min = s[0];
    out->max = s[n - 1];
    out->median = (n % 2 == 1) ? s[n / 2] : 0.5 * (s[n / 2 - 1] + s[n / 2]);

    double sum = 0.0;
    for (int i = 0; i < n; ++i) sum += arr[i];
    out->mean = sum / (double)n;

    double var = 0.0;
    for (int i = 0; i < n; ++i) {
        double d = arr[i] - out->mean;
        var += d * d;
    }
    out->stddev = (n > 1) ? sqrt(var / (double)(n - 1)) : 0.0;
    out->cv_percent = (out->mean > 0.0) ? (out->stddev / out->mean * 100.0) : 0.0;

    double margin = 1.96 * (out->stddev / sqrt((double)n));
    out->ci95_low = out->mean - margin;
    out->ci95_high = out->mean + margin;
    free(s);
}

static void print_json_record(FILE *f, const char *cfg_name, const RunRecord *r) {
    fprintf(f, "    \"%s\": {\n", cfg_name);
    fprintf(f, "      \"hashes\": %llu,\n", (unsigned long long)r->hashes);
    fprintf(f, "      \"elapsed_seconds\": %.4f,\n", r->elapsed_s);
    fprintf(f, "      \"throughput_mhs\": %.2f,\n", r->mhs);
    fprintf(f, "      \"package_power_watts\": %.2f,\n", r->pkg_watts);
    fprintf(f, "      \"pp0_power_watts\": %.2f,\n", r->pp0_watts);
    fprintf(f, "      \"uncore_power_watts\": %.2f,\n", r->non_pp0_watts);
    fprintf(f, "      \"j_per_hash_pkg\": %.6e,\n", r->j_per_hash_pkg);
    fprintf(f, "      \"j_per_hash_pp0\": %.6e,\n", r->j_per_hash_pp0);
    fprintf(f, "      \"compression_pkg\": %.2f,\n", r->compression_pkg);
    fprintf(f, "      \"compression_pp0\": %.2f,\n", r->compression_pp0);
    fprintf(f, "      \"exact\": %s\n", r->exact ? "true" : "false");
    fprintf(f, "    }");
}

int main(int argc, char **argv) {
    uint8_t hdr[76];
    get_genesis_header(hdr);

    TelemetryEngine te;
    if (!telemetry_pdh_init(&te)) {
        fprintf(stderr, "Failed to initialize PDH telemetry.\n");
        return 1;
    }

    uint32_t default_hashes = 20000000; // 20 million per quick trial
    int num_trials = 1;
    const char *out_json = NULL;
    const char *target_cfg = NULL;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--hashes") == 0 && i + 1 < argc) {
            default_hashes = (uint32_t)strtoul(argv[++i], NULL, 10);
        } else if (strcmp(argv[i], "--trials") == 0 && i + 1 < argc) {
            num_trials = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--json") == 0 && i + 1 < argc) {
            out_json = argv[++i];
        } else if (strcmp(argv[i], "--config") == 0 && i + 1 < argc) {
            target_cfg = argv[++i];
        }
    }

    printf("================================================================================\n");
    printf("STAGE 25: P/E CORE CO-EXECUTION & POWER CAPPING EXPERIMENT\n");
    printf("Platform: Intel Core i5-12450HX (4 Golden Cove P-cores + 4 Gracemont E-cores)\n");
    printf("Workload: %u hashes per run, %d trials\n", default_hashes, num_trials);
    printf("================================================================================\n");

    /* Define configurations to benchmark */
    struct {
        const char *name;
        int num_cores;
        int core_ids[8];
        int priorities[8];
        double work_shares[8];
        bool has_custom_shares;
    } configs[] = {
        /* Pure E-Cores */
        {"E1", 1, {8}, {0}, {0}, false},
        {"E2", 2, {8, 9}, {0, 0}, {0}, false},
        {"E3", 3, {8, 9, 10}, {0, 0, 0}, {0}, false},
        {"E4", 4, {8, 9, 10, 11}, {0, 0, 0, 0}, {0}, false},

        /* Pure P-Cores */
        {"P1", 1, {0}, {0}, {0}, false},
        {"P2", 2, {0, 2}, {0, 0}, {0}, false},
        {"P3", 3, {0, 2, 4}, {0, 0, 0}, {0}, false},
        {"P4", 4, {0, 2, 4, 6}, {0, 0, 0, 0}, {0}, false},

        /* Heterogeneous E4 + P combinations (Equal distribution) */
        {"E4_P1", 5, {8, 9, 10, 11, 0}, {0, 0, 0, 0, 0}, {0}, false},
        {"E4_P2", 6, {8, 9, 10, 11, 0, 2}, {0, 0, 0, 0, 0, 0}, {0}, false},
        {"E4_P3", 7, {8, 9, 10, 11, 0, 2, 4}, {0, 0, 0, 0, 0, 0, 0}, {0}, false},
        {"E4_P4", 8, {8, 9, 10, 11, 0, 2, 4, 6}, {0, 0, 0, 0, 0, 0, 0, 0}, {0}, false},

        /* Throttled P-Core Combinations (Attack 7: P-cores at BELOW_NORMAL priority) */
        {"E4_P1_Throttled", 5, {8, 9, 10, 11, 0}, {0, 0, 0, 0, THREAD_PRIORITY_BELOW_NORMAL}, {0}, false},
        {"E4_P2_Throttled", 6, {8, 9, 10, 11, 0, 2}, {0, 0, 0, 0, THREAD_PRIORITY_BELOW_NORMAL, THREAD_PRIORITY_BELOW_NORMAL}, {0}, false},

        /* Workload Partitioning (Attack 8: Asymmetric load sharing) */
        /* E4 gets 90%, P1 gets 10% */
        {"E4_P1_Part_90_10", 5, {8, 9, 10, 11, 0}, {0, 0, 0, 0, 0}, {0.225, 0.225, 0.225, 0.225, 0.10}, true},
        /* E4 gets 80%, P2 gets 20% (10% each P-core) */
        {"E4_P2_Part_80_20", 6, {8, 9, 10, 11, 0, 2}, {0, 0, 0, 0, 0, 0}, {0.20, 0.20, 0.20, 0.20, 0.10, 0.10}, true},
        /* E4 gets 70%, P2 gets 30% (15% each P-core) */
        {"E4_P2_Part_70_30", 6, {8, 9, 10, 11, 0, 2}, {0, 0, 0, 0, 0, 0}, {0.175, 0.175, 0.175, 0.175, 0.15, 0.15}, true}
    };
    int num_configs = sizeof(configs) / sizeof(configs[0]);

    printf("%-20s | %-10s | %-9s | %-9s | %-9s | %-12s | %-10s | %-6s\n",
           "Configuration", "Throughput", "PKG Power", "PP0 Power", "Uncore Gap", "PKG J/hash", "ECF", "Exact");
    printf("-------------------------------------------------------------------------------------------------------\n");

    FILE *fjson = out_json ? fopen(out_json, "w") : NULL;
    if (fjson) {
        fprintf(fjson, "{\n");
        fprintf(fjson, "  \"timestamp\": \"2026-10-01T00:50:00Z\",\n");
        fprintf(fjson, "  \"hardware\": \"12th Gen Intel Core i5-12450HX\",\n");
        fprintf(fjson, "  \"hashes_per_trial\": %u,\n", default_hashes);
        fprintf(fjson, "  \"configurations\": {\n");
    }

    RunRecord best_rec;
    memset(&best_rec, 0, sizeof(best_rec));
    best_rec.j_per_hash_pkg = 1e9;
    char best_cfg_name[64] = "None";

    int printed_count = 0;
    for (int c = 0; c < num_configs; ++c) {
        if (target_cfg && strcmp(configs[c].name, target_cfg) != 0) continue;
        RunRecord rec;
        Sleep(100);

        execute_coexec_run(
            &te, hdr, 0, default_hashes,
            configs[c].num_cores,
            configs[c].core_ids,
            configs[c].priorities,
            configs[c].has_custom_shares ? configs[c].work_shares : NULL,
            &rec
        );

        printf("%-20s | %6.2f MH/s | %6.2f W  | %6.2f W  | %6.2f W  | %.6e | %6.2fx  | %s\n",
               configs[c].name, rec.mhs, rec.pkg_watts, rec.pp0_watts,
               rec.non_pp0_watts, rec.j_per_hash_pkg, rec.compression_pkg,
               rec.exact ? "PASS" : "FAIL");

        if (rec.j_per_hash_pkg < best_rec.j_per_hash_pkg && rec.exact) {
            best_rec = rec;
            strncpy(best_cfg_name, configs[c].name, sizeof(best_cfg_name) - 1);
        }

        if (fjson) {
            if (printed_count > 0) fprintf(fjson, ",\n");
            print_json_record(fjson, configs[c].name, &rec);
            printed_count++;
        }
    }
    if (fjson && printed_count > 0) fprintf(fjson, "\n");

    if (fjson) {
        fprintf(fjson, "  },\n");
        fprintf(fjson, "  \"best_configuration\": {\n");
        fprintf(fjson, "    \"name\": \"%s\",\n", best_cfg_name);
        fprintf(fjson, "    \"throughput_mhs\": %.2f,\n", best_rec.mhs);
        fprintf(fjson, "    \"pkg_power_watts\": %.2f,\n", best_rec.pkg_watts);
        fprintf(fjson, "    \"pp0_power_watts\": %.2f,\n", best_rec.pp0_watts);
        fprintf(fjson, "    \"uncore_power_watts\": %.2f,\n", best_rec.non_pp0_watts);
        fprintf(fjson, "    \"j_per_hash_pkg\": %.6e,\n", best_rec.j_per_hash_pkg);
        fprintf(fjson, "    \"compression_pkg\": %.2f,\n", best_rec.compression_pkg);
        fprintf(fjson, "    \"target_100x_achieved\": %s\n", (best_rec.j_per_hash_pkg <= TARGET_100X_JOULES) ? "true" : "false");
        fprintf(fjson, "  }\n");
        fprintf(fjson, "}\n");
        fclose(fjson);
    }

    printf("================================================================================\n");
    printf("BEST CONFIGURATION: %s\n", best_cfg_name);
    printf("  Throughput:           %.2f MH/s\n", best_rec.mhs);
    printf("  Package Power:        %.2f Watts (PP0: %.2f W, Uncore: %.2f W)\n",
           best_rec.pkg_watts, best_rec.pp0_watts, best_rec.non_pp0_watts);
    printf("  Package Energy/Hash:  %.6e J/hash\n", best_rec.j_per_hash_pkg);
    printf("  Whole-Package ECF:    %.2fx\n", best_rec.compression_pkg);
    printf("  100x Target Met:      %s\n", (best_rec.j_per_hash_pkg <= TARGET_100X_JOULES) ? "YES" : "NO");
    printf("================================================================================\n");

    telemetry_pdh_cleanup(&te);
    return 0;
}
