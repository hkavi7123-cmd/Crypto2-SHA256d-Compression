#ifndef PFTA_SCHEDULER_H
#define PFTA_SCHEDULER_H

#include <windows.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_PFTA_WORKERS 16

typedef struct {
    volatile LONG current_nonce_offset;
    uint32_t start_nonce;
    uint32_t total_count;
    volatile LONG chunk_size;
    volatile LONG hashes_completed;
    volatile LONG stop_flag;
} NonceScheduler;

typedef struct {
    int worker_id;
    int core_id;
    DWORD_PTR affinity_mask;
    HANDLE hThread;
    HANDLE hStartEvent;
    HANDLE hDoneEvent;
    void *pool_ptr; /* Pointer to WorkerPool */
    volatile LONG is_active;
    uint64_t worker_hashes_done;
} WorkerThread;

typedef void (*WorkerKernelFunc)(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

typedef struct {
    int num_workers;
    WorkerThread workers[MAX_PFTA_WORKERS];
    NonceScheduler scheduler;
    WorkerKernelFunc kernel_fn;

    /* Shared job parameters */
    const uint32_t *midstate;
    uint32_t W0, W1, W2;
    uint8_t *out_digests;
    volatile LONG pool_running;
    int throttle_delay_us; /* Supported microsecond pacing if needed for power control */
} WorkerPool;

/* Initialize the worker pool with pinned threads */
bool worker_pool_init(WorkerPool *pool, int num_workers, const int *core_ids, WorkerKernelFunc kernel_fn);

/* Dispatch a parallel workload across the worker pool */
void worker_pool_dispatch(
    WorkerPool *pool,
    const uint32_t midstate[8],
    uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce,
    uint32_t total_count,
    uint32_t chunk_size,
    int active_workers,
    uint8_t *out_digests
);

/* Wait for all active workers to complete the current workload */
void worker_pool_wait(WorkerPool *pool);

/* Dynamically adjust chunk size */
void worker_pool_set_chunk_size(WorkerPool *pool, uint32_t new_chunk_size);

/* Dynamically set pacing delay (0 for full speed) */
void worker_pool_set_throttle_us(WorkerPool *pool, int delay_us);

/* Dynamically adjust active worker count */
void worker_pool_set_active_workers(WorkerPool *pool, int active_workers);

/* Destroy worker pool and terminate persistent threads */
void worker_pool_destroy(WorkerPool *pool);

#endif /* PFTA_SCHEDULER_H */
