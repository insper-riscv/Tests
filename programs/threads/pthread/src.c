// RV32_EXT: M, Zicsr
//
// Produto de matrizes em quatro threads POSIX sobre o FreeRTOS. As matrizes são
// preenchidas uma única vez, por pthread_once, com as quatro threads disputando
// o once. Cada uma calcula um bloco de linhas e guarda quantas fez num dado por
// thread (pthread_key_t), que o destrutor soma no fim dela. Imprime o resumo e
// termina com 0 quando tudo confere.
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>

#include "matmul.h"

static constexpr int kThreads = 4;
static constexpr int kRows = MATMUL_N / kThreads;
// Vezes que o once cede o processador à espera das outras threads.
static constexpr int kYields = 100;

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_once_t filled = PTHREAD_ONCE_INIT;
static pthread_key_t owned_key;
static int owned_rows[kThreads];
static int arrived;
static bool contended;
static int fills;
static int rows_done;

// Quantas threads já chegaram ao once.
static int arrivals(void) {
    pthread_mutex_lock(&lock);
    int count = arrived;
    pthread_mutex_unlock(&lock);
    return count;
}

// Preenche as matrizes, só depois de as outras threads chegarem ao once.
static void fill_once(void) {
    for (int turn = 0; turn < kYields && arrivals() < kThreads; turn++) {
        sched_yield();
    }
    contended = arrivals() == kThreads;
    sched_yield();
    matmul_fill();
    fills++;
}

// Destrutor do dado por thread: soma as linhas que a thread fez.
static void count_rows(void* value) {
    pthread_mutex_lock(&lock);
    rows_done += *(const int*)value;
    pthread_mutex_unlock(&lock);
}

static void* worker(void* parameter) {
    int id = (int)(intptr_t)parameter;
    pthread_mutex_lock(&lock);
    arrived++;
    pthread_mutex_unlock(&lock);
    pthread_once(&filled, fill_once);
    owned_rows[id] = kRows;
    pthread_setspecific(owned_key, &owned_rows[id]);
    multiply_rows(id * kRows, (id + 1) * kRows);
    sched_yield();
    // Cada thread lê de volta o próprio valor, e não o de outra.
    bool own = pthread_getspecific(owned_key) == &owned_rows[id];
    return own ? parameter : (void*)(intptr_t)-1;
}

int main(void) {
    if (pthread_key_create(&owned_key, count_rows) != 0) {
        return 1;
    }
    pthread_t threads[kThreads];
    int created = 0;
    for (int id = 0; id < kThreads; id++) {
        if (pthread_create(&threads[id], nullptr, worker,
                           (void*)(intptr_t)id) == 0) {
            created++;
        }
    }
    int own_values = 0;
    for (int id = 0; id < created; id++) {
        void* result = nullptr;
        if (pthread_join(threads[id], &result) == 0 && (intptr_t)result == id) {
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
