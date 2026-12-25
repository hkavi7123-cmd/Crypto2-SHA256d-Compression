#define _CRT_SECURE_NO_WARNINGS 1
#include "pfta_scheduler.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static DWORD WINAPI worker_thread_entry(LPVOID param) {
    WorkerThread *wt = (WorkerThread*)param;
    WorkerPool *pool = (WorkerPool*)wt->pool_ptr;

    /* Pin thread to its dedicated CPU core */
    if (wt->core_id >= 0) {
        DWORD_PTR mask = ((DWORD_PTR)1) << wt->core_id;
        SetThreadAffinityMask(GetCurrentThread(), mask);
    }
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_TIME_CRITICAL);

    while (InterlockedCompareExchange(&pool->pool_running, 1, 1) == 1) {
        /* Await start signal for next job */
        WaitForSingleObject(wt->hStartEvent, INFINITE);
        if (InterlockedCompareExchange(&pool->pool_running, 1, 1) == 0) {
            break;
        }

        /* Check if this worker is active in current job */
        if (InterlockedCompareExchange(&wt->is_active, 1, 1) == 1) {
            while (InterlockedCompareExchange(&pool->scheduler.stop_flag, 0, 0) == 0) {
                LONG chunk = InterlockedCompareExchange(&pool->scheduler.chunk_size, 0, 0);
                if (chunk <= 0) chunk = 65536;

                /* Atomic disjoint nonce range allocation */
                LONG offset = InterlockedAdd(&pool->scheduler.current_nonce_offset, chunk) - chunk;
                if (offset >= (LONG)pool->scheduler.total_count) {
                    break;
                }

                LONG count = chunk;
                if (offset + count > (LONG)pool->scheduler.total_count) {
                    count = (LONG)pool->scheduler.total_count - offset;
                }

                uint32_t nonce = pool->scheduler.start_nonce + (uint32_t)offset;
                uint8_t *digest_dest = pool->out_digests ? (pool->out_digests + 32 * offset) : NULL;

                /* Execute kernel */
                pool->kernel_fn(
                    pool->midstate,
                    pool->W0, pool->W1, pool->W2,
                    nonce,
                    (uint32_t)count,
                    digest_dest
                );

                InterlockedAdd(&pool->scheduler.hashes_completed, count);
                wt->worker_hashes_done += count;

                if (pool->throttle_delay_us > 0) {
                    /* Supported gentle power pacing */
                    LARGE_INTEGER f, t0, t1;
                    QueryPerformanceFrequency(&f);
                    QueryPerformanceCounter(&t0);
                    int64_t target_ticks = (int64_t)((double)pool->throttle_delay_us * (double)f.QuadPart / 1e6);
                    do {
                        QueryPerformanceCounter(&t1);
                    } while ((t1.QuadPart - t0.QuadPart) < target_ticks);
                }
            }
        }

        /* Signal job completion for this worker */
        SetEvent(wt->hDoneEvent);
    }

    return 0;
}

bool worker_pool_init(WorkerPool *pool, int num_workers, const int *core_ids, WorkerKernelFunc kernel_fn) {
    if (!pool || num_workers <= 0 || !kernel_fn) return false;
    memset(pool, 0, sizeof(*pool));

    pool->num_workers = (num_workers <= MAX_PFTA_WORKERS) ? num_workers : MAX_PFTA_WORKERS;
    pool->kernel_fn = kernel_fn;
    pool->pool_running = 1;
    pool->throttle_delay_us = 0;

    for (int i = 0; i < pool->num_workers; ++i) {
        WorkerThread *wt = &pool->workers[i];
        wt->worker_id = i;
        wt->core_id = (core_ids != NULL) ? core_ids[i] : -1;
        wt->pool_ptr = pool;
        wt->is_active = 1;
        wt->worker_hashes_done = 0;

        wt->hStartEvent = CreateEvent(NULL, FALSE, FALSE, NULL); /* Auto-reset */
        wt->hDoneEvent = CreateEvent(NULL, TRUE, FALSE, NULL);   /* Manual-reset */

        wt->hThread = CreateThread(NULL, 0, worker_thread_entry, wt, 0, NULL);
        if (!wt->hThread) {
            worker_pool_destroy(pool);
            return false;
        }
    }

    return true;
}

void worker_pool_dispatch(
    WorkerPool *pool,
    const uint32_t midstate[8],
    uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce,
    uint32_t total_count,
    uint32_t chunk_size,
    int active_workers,
    uint8_t *out_digests
) {
    if (!pool || !midstate || total_count == 0) return;

    pool->midstate = midstate;
    pool->W0 = W0;
    pool->W1 = W1;
    pool->W2 = W2;
    pool->out_digests = out_digests;

    pool->scheduler.start_nonce = start_nonce;
    pool->scheduler.total_count = total_count;
    pool->scheduler.current_nonce_offset = 0;
    pool->scheduler.hashes_completed = 0;
    pool->scheduler.stop_flag = 0;
    pool->scheduler.chunk_size = (chunk_size > 0) ? (LONG)chunk_size : 65536;

    if (active_workers <= 0 || active_workers > pool->num_workers) {
        active_workers = pool->num_workers;
    }

    /* Reset done events and awaken active workers */
    for (int i = 0; i < pool->num_workers; ++i) {
        WorkerThread *wt = &pool->workers[i];
        ResetEvent(wt->hDoneEvent);
        wt->is_active = (i < active_workers) ? 1 : 0;
        SetEvent(wt->hStartEvent);
    }
}

void worker_pool_wait(WorkerPool *pool) {
    if (!pool) return;
    HANDLE done_events[MAX_PFTA_WORKERS];
    int count = 0;
    for (int i = 0; i < pool->num_workers; ++i) {
        done_events[count++] = pool->workers[i].hDoneEvent;
    }
    if (count > 0) {
        WaitForMultipleObjects(count, done_events, TRUE, INFINITE);
    }
}

void worker_pool_set_chunk_size(WorkerPool *pool, uint32_t new_chunk_size) {
    if (!pool || new_chunk_size == 0) return;
    InterlockedExchange(&pool->scheduler.chunk_size, (LONG)new_chunk_size);
}

void worker_pool_set_throttle_us(WorkerPool *pool, int delay_us) {
    if (!pool) return;
    pool->throttle_delay_us = (delay_us >= 0) ? delay_us : 0;
}

void worker_pool_set_active_workers(WorkerPool *pool, int active_workers) {
    if (!pool) return;
    if (active_workers > pool->num_workers) active_workers = pool->num_workers;
    for (int i = 0; i < pool->num_workers; ++i) {
        InterlockedExchange(&pool->workers[i].is_active, (i < active_workers) ? 1 : 0);
    }
}

void worker_pool_destroy(WorkerPool *pool) {
    if (!pool) return;
    InterlockedExchange(&pool->pool_running, 0);

    for (int i = 0; i < pool->num_workers; ++i) {
        WorkerThread *wt = &pool->workers[i];
        if (wt->hStartEvent) {
            SetEvent(wt->hStartEvent);
        }
    }

    for (int i = 0; i < pool->num_workers; ++i) {
        WorkerThread *wt = &pool->workers[i];
        if (wt->hThread) {
            WaitForSingleObject(wt->hThread, 2000);
            CloseHandle(wt->hThread);
            wt->hThread = NULL;
        }
        if (wt->hStartEvent) {
            CloseHandle(wt->hStartEvent);
            wt->hStartEvent = NULL;
        }
        if (wt->hDoneEvent) {
            CloseHandle(wt->hDoneEvent);
            wt->hDoneEvent = NULL;
        }
    }
    pool->num_workers = 0;
}
