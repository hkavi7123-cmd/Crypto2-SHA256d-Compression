#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <windows.h>
#include "../../src/pfta/nonce_scheduler.h"

#define NUM_WORKERS 4
#define TOTAL_NONCES 100000
#define CHUNK_SIZE 1000

typedef struct {
    NonceScheduler *sched;
    int worker_id;
    uint32_t allocated_count;
    uint8_t *seen_map;
    CRITICAL_SECTION *map_lock;
} TestWorkerParam;

static DWORD WINAPI test_worker_fn(LPVOID p) {
    TestWorkerParam *prm = (TestWorkerParam*)p;
    uint32_t start, count;

    while (nonce_scheduler_next_range(prm->sched, &start, &count)) {
        prm->allocated_count += count;

        /* Verify that nonces in [start, start+count) have not been claimed by any other worker */
        EnterCriticalSection(prm->map_lock);
        for (uint32_t i = 0; i < count; ++i) {
            uint32_t idx = start + i;
            assert(idx < TOTAL_NONCES);
            assert(prm->seen_map[idx] == 0); /* 0 means never seen before! Zero duplicates allowed! */
            prm->seen_map[idx] = 1;
        }
        LeaveCriticalSection(prm->map_lock);
    }
    return 0;
}

int main(void) {
    printf("--- Running test_nonce_scheduler ---\n");

    NonceScheduler sched;
    nonce_scheduler_init(&sched, 0, TOTAL_NONCES, CHUNK_SIZE);

    uint8_t *seen_map = (uint8_t*)calloc(TOTAL_NONCES, 1);
    CRITICAL_SECTION map_lock;
    InitializeCriticalSection(&map_lock);

    HANDLE workers[NUM_WORKERS];
    TestWorkerParam params[NUM_WORKERS];

    for (int i = 0; i < NUM_WORKERS; ++i) {
        params[i].sched = &sched;
        params[i].worker_id = i;
        params[i].allocated_count = 0;
        params[i].seen_map = seen_map;
        params[i].map_lock = &map_lock;
        workers[i] = CreateThread(NULL, 0, test_worker_fn, &params[i], 0, NULL);
    }

    uint32_t total_dispatched = 0;
    for (int i = 0; i < NUM_WORKERS; ++i) {
        WaitForSingleObject(workers[i], INFINITE);
        CloseHandle(workers[i]);
        total_dispatched += params[i].allocated_count;
    }

    assert(total_dispatched == TOTAL_NONCES);
    for (uint32_t i = 0; i < TOTAL_NONCES; ++i) {
        assert(seen_map[i] == 1); /* Every single nonce evaluated exactly once */
    }
    printf("  [PASS] 100%% disjoint ranges verified across %d concurrent workers (%d nonces, 0 duplicates, 0 skips)\n",
           NUM_WORKERS, TOTAL_NONCES);

    /* Test stop condition */
    NonceScheduler sched2;
    nonce_scheduler_init(&sched2, 0, 1000, 100);
    uint32_t s, c;
    assert(nonce_scheduler_next_range(&sched2, &s, &c));
    nonce_scheduler_stop(&sched2);
    assert(!nonce_scheduler_next_range(&sched2, &s, &c));
    printf("  [PASS] Stop condition stops scheduling immediately\n");

    /* Test target found condition */
    NonceScheduler sched3;
    nonce_scheduler_init(&sched3, 0, 1000, 100);
    uint8_t dummy_dig[32] = {0x00, 0x01, 0x02};
    nonce_scheduler_report_target_found(&sched3, 42, dummy_dig);
    assert(nonce_scheduler_has_found_target(&sched3));
    uint32_t win_n;
    uint8_t win_dig[32];
    assert(nonce_scheduler_get_winning_candidate(&sched3, &win_n, win_dig));
    assert(win_n == 42);
    assert(memcmp(win_dig, dummy_dig, 32) == 0);
    printf("  [PASS] Target discovery reported and certified\n");

    DeleteCriticalSection(&map_lock);
    free(seen_map);
    nonce_scheduler_destroy(&sched);
    nonce_scheduler_destroy(&sched2);
    nonce_scheduler_destroy(&sched3);

    printf("ALL NONCE SCHEDULER TESTS PASSED\n");
    return 0;
}
