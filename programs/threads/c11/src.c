// RV32_EXT: M, Zicsr
//
// Produto de matrizes em quatro threads de <threads.h> sobre o FreeRTOS.
// Imprime o resumo e termina com 0 quando tudo confere.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <threads.h>

#include "matmul.h"

static constexpr int kThreads = 4;
static constexpr int kRows = MATMUL_N / kThreads;

static mtx_t lock;
static int rows_done;

static int worker(void* parameter) {
    int first = (int)(intptr_t)parameter * kRows;
    multiply_rows(first, first + kRows);
    mtx_lock(&lock);
    rows_done += kRows;
    mtx_unlock(&lock);
    return 0;
}

int main(void) {
    matmul_fill();
    if (mtx_init(&lock, mtx_plain) != thrd_success) {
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
    for (int id = 0; id < created; id++) {
        thrd_join(threads[id], nullptr);
    }
    uint32_t checksum = matmul_checksum();
    printf("matmul 0x%08" PRIx32 "\n", checksum);
    return (created == kThreads && rows_done == MATMUL_N &&
            checksum == MATMUL_EXPECTED)
               ? 0
               : 1;
}
