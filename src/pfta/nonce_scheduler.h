#ifndef NONCE_SCHEDULER_H
#define NONCE_SCHEDULER_H

#include <stdint.h>
#include <stdbool.h>
#include <windows.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    uint32_t current_nonce;
    uint32_t max_nonce;
    uint32_t chunk_size;
    uint64_t total_dispatched;
    
    volatile LONG is_stopped;
    volatile LONG target_found;
    uint32_t winning_nonce;
    uint8_t winning_digest[32];
    uint8_t target_difficulty_prefix[32]; /* Target bytes to beat (little-endian or big-endian target) */
    bool has_target_condition;

    CRITICAL_SECTION lock;
} NonceScheduler;

/* Initialize thread-safe nonce scheduler */
void nonce_scheduler_init(
    NonceScheduler *sched,
    uint32_t start_nonce,
    uint32_t total_count,
    uint32_t chunk_size
);

/* Set target threshold for candidate discovery */
void nonce_scheduler_set_target(
    NonceScheduler *sched,
    const uint8_t target[32]
);

/* Cleanup resources */
void nonce_scheduler_destroy(NonceScheduler *sched);

/*
 * Thread-safe range dispenser:
 * Returns true if range [out_start, out_start + out_count) is allocated.
 * Returns false if space is exhausted or scheduler stopped.
 * Guarantees 100% disjoint intervals across concurrent workers.
 */
bool nonce_scheduler_next_range(
    NonceScheduler *sched,
    uint32_t *out_start,
    uint32_t *out_count
);

/* Dynamic chunk size update by controller */
void nonce_scheduler_set_chunk_size(NonceScheduler *sched, uint32_t new_chunk_size);

/* Stop all workers and scheduling */
void nonce_scheduler_stop(NonceScheduler *sched);

/* Query whether scheduler is stopped */
bool nonce_scheduler_is_stopped(const NonceScheduler *sched);

/*
 * Report a candidate nonce found that meets target condition.
 * Stops further scheduling and triggers independent verification certification.
 */
void nonce_scheduler_report_target_found(
    NonceScheduler *sched,
    uint32_t nonce,
    const uint8_t digest[32]
);

/* Returns whether a target was found */
bool nonce_scheduler_has_found_target(const NonceScheduler *sched);

/* Retrieve winning candidate details */
bool nonce_scheduler_get_winning_candidate(
    const NonceScheduler *sched,
    uint32_t *out_nonce,
    uint8_t out_digest[32]
);

#ifdef __cplusplus
}
#endif

#endif /* NONCE_SCHEDULER_H */
