#include "nonce_scheduler.h"
#include <string.h>

void nonce_scheduler_init(
    NonceScheduler *sched,
    uint32_t start_nonce,
    uint32_t total_count,
    uint32_t chunk_size
) {
    if (!sched) return;
    memset(sched, 0, sizeof(*sched));

    sched->current_nonce = start_nonce;
    /* Safely compute max_nonce avoiding 32-bit wrap */
    uint64_t max64 = (uint64_t)start_nonce + (uint64_t)total_count;
    sched->max_nonce = (max64 > 0xFFFFFFFFULL) ? 0xFFFFFFFFU : (uint32_t)max64;
    sched->chunk_size = (chunk_size > 0) ? chunk_size : 65536;
    sched->is_stopped = 0;
    sched->target_found = 0;
    sched->has_target_condition = false;

    InitializeCriticalSection(&sched->lock);
}

void nonce_scheduler_set_target(
    NonceScheduler *sched,
    const uint8_t target[32]
) {
    if (!sched || !target) return;
    EnterCriticalSection(&sched->lock);
    memcpy(sched->target_difficulty_prefix, target, 32);
    sched->has_target_condition = true;
    LeaveCriticalSection(&sched->lock);
}

void nonce_scheduler_destroy(NonceScheduler *sched) {
    if (sched) {
        DeleteCriticalSection(&sched->lock);
    }
}

bool nonce_scheduler_next_range(
    NonceScheduler *sched,
    uint32_t *out_start,
    uint32_t *out_count
) {
    if (!sched || !out_start || !out_count) return false;

    if (InterlockedCompareExchange(&sched->is_stopped, 0, 0) != 0) {
        return false;
    }

    EnterCriticalSection(&sched->lock);

    if (sched->is_stopped != 0 || sched->target_found != 0) {
        LeaveCriticalSection(&sched->lock);
        return false;
    }

    if (sched->current_nonce >= sched->max_nonce) {
        LeaveCriticalSection(&sched->lock);
        return false;
    }

    uint32_t remaining = sched->max_nonce - sched->current_nonce;
    uint32_t alloc_count = (remaining < sched->chunk_size) ? remaining : sched->chunk_size;

    *out_start = sched->current_nonce;
    *out_count = alloc_count;

    sched->current_nonce += alloc_count;
    sched->total_dispatched += alloc_count;

    LeaveCriticalSection(&sched->lock);
    return true;
}

void nonce_scheduler_set_chunk_size(NonceScheduler *sched, uint32_t new_chunk_size) {
    if (!sched || new_chunk_size == 0) return;
    EnterCriticalSection(&sched->lock);
    sched->chunk_size = new_chunk_size;
    LeaveCriticalSection(&sched->lock);
}

void nonce_scheduler_stop(NonceScheduler *sched) {
    if (!sched) return;
    InterlockedExchange(&sched->is_stopped, 1);
}

bool nonce_scheduler_is_stopped(const NonceScheduler *sched) {
    if (!sched) return true;
    return InterlockedCompareExchange((LONG*)&sched->is_stopped, 0, 0) != 0;
}

void nonce_scheduler_report_target_found(
    NonceScheduler *sched,
    uint32_t nonce,
    const uint8_t digest[32]
) {
    if (!sched) return;
    EnterCriticalSection(&sched->lock);
    if (!sched->target_found) {
        sched->target_found = 1;
        sched->winning_nonce = nonce;
        if (digest) {
            memcpy(sched->winning_digest, digest, 32);
        }
        sched->is_stopped = 1;
    }
    LeaveCriticalSection(&sched->lock);
}

bool nonce_scheduler_has_found_target(const NonceScheduler *sched) {
    if (!sched) return false;
    return InterlockedCompareExchange((LONG*)&sched->target_found, 0, 0) != 0;
}

bool nonce_scheduler_get_winning_candidate(
    const NonceScheduler *sched,
    uint32_t *out_nonce,
    uint8_t out_digest[32]
) {
    if (!sched || !sched->target_found) return false;
    if (out_nonce) *out_nonce = sched->winning_nonce;
    if (out_digest) memcpy(out_digest, sched->winning_digest, 32);
    return true;
}
