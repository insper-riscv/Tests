// RV32_EXT: M, Zicsr
//
// Produto de matrizes em quatro threads de <threads.h> sobre o FreeRTOS. As
// matrizes são preenchidas uma única vez, por call_once, com as quatro threads
// disputando o once. Cada uma calcula um bloco de linhas e guarda quantas fez
// num dado por thread (tss_t), que o destrutor soma no fim dela. Imprime o
// resumo e termina com 0 quando tudo confere.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <threads.h>

#include "matmul.h"

static constexpr int kThreads = 4;
static constexpr int kRows = MATMUL_N / kThreads;
// Vezes que o once cede o processador à espera das outras threads.
static constexpr int kYields = 100;

static mtx_t lock;
static once_flag filled = ONCE_FLAG_INIT;
static tss_t owned_key;
static int owned_rows[kThreads];
static int arrived;
static bool contended;
static int fills;
static int rows_done;

// Quantas threads já chegaram ao once.
static int arrivals(void) {
    mtx_lock(&lock);
    int count = arrived;
    mtx_unlock(&lock);
    return count;
}

// Preenche as matrizes, só depois de as outras threads chegarem ao once.
static void fill_once(void) {
    for (int turn = 0; turn < kYields && arrivals() < kThreads; turn++) {
        thrd_yield();
    }
    contended = arrivals() == kThreads;
    thrd_yield();
    matmul_fill();
    fills++;
}

// Destrutor do dado por thread: soma as linhas que a thread fez.
static void count_rows(void* value) {
    mtx_lock(&lock);
    rows_done += *(const int*)value;
    mtx_unlock(&lock);
}

static int worker(void* parameter) {
    int id = (int)(intptr_t)parameter;
    mtx_lock(&lock);
    arrived++;
    mtx_unlock(&lock);
    call_once(&filled, fill_once);
    owned_rows[id] = kRows;
    if (tss_set(owned_key, &owned_rows[id]) != thrd_success) {
        return -1;
    }
    multiply_rows(id * kRows, (id + 1) * kRows);
    thrd_yield();
    // Cada thread lê de volta o próprio valor, e não o de outra.
    return tss_get(owned_key) == &owned_rows[id] ? id : -1;
}

int main(void) {
    if (mtx_init(&lock, mtx_plain) != thrd_success ||
        tss_create(&owned_key, count_rows) != thrd_success) {
        return 1;
    }
    thrd_t threads[kThreads];
    int created = 0;
    for (int id = 0; id < kThreads; id++) {
        if (thrd_create(&threads[id], worker, (void*)(intptr_t)id) ==
            thrd_success) {
            created++;
        }
    }
    int own_values = 0;
    for (int id = 0; id < created; id++) {
        int result = -1;
        if (thrd_join(threads[id], &result) == thrd_success && result == id) {
            own_values++;
        }
    }
    uint32_t checksum = matmul_checksum();
    printf("matmul 0x%08" PRIx32 "\n", checksum);  // [traced]
    return (own_values == kThreads && contended && fills == 1 &&
            rows_done == MATMUL_N && checksum == MATMUL_EXPECTED)
               ? 0
               : 1;
}
