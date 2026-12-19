// RV32_EXT: M, Zicsr
//
// Produto de matrizes em quatro threads POSIX sobre o FreeRTOS: cada uma
// calcula um bloco de linhas e conta o que terminou sob uma trava. Imprime o
// resumo e termina com 0 quando tudo confere.
#include <inttypes.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>

#include "matmul.h"

static constexpr int kThreads = 4;
static constexpr int kRows = MATMUL_N / kThreads;

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int rows_done;

static void* worker(void* parameter) {
    int first = (int)(intptr_t)parameter * kRows;
    multiply_rows(first, first + kRows);
    pthread_mutex_lock(&lock);
    rows_done += kRows;
    pthread_mutex_unlock(&lock);
    return nullptr;
}

int main(void) {
    matmul_fill();
    pthread_t threads[kThreads];
    int created = 0;
    for (int id = 0; id < kThreads; id++) {
        if (pthread_create(&threads[id], nullptr, worker,
                           (void*)(intptr_t)id) == 0) {
            created++;
        }
    }
    for (int id = 0; id < created; id++) {
        pthread_join(threads[id], nullptr);
    }
    uint32_t checksum = matmul_checksum();
    printf("matmul 0x%08" PRIx32 "\n", checksum);
    return (created == kThreads && rows_done == MATMUL_N &&
            checksum == MATMUL_EXPECTED)
               ? 0
               : 1;
}
