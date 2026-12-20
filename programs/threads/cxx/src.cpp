// RV32_EXT: M, Zicsr
//
// Produto de matrizes em quatro std::thread sobre o FreeRTOS, com std::mutex e
// std::condition_variable. As matrizes são preenchidas uma única vez, por
// std::call_once, com as quatro threads disputando o once. Imprime o resumo e
// termina com 0 quando tudo confere.
#include <sched.h>

#include <array>
#include <cinttypes>
#include <condition_variable>
#include <cstdio>
#include <mutex>
#include <thread>

#include "matmul.h"

// A libstdc++ sem threads, como a que o clang-tidy enxerga na imagem, não
// declara std::thread: nela o programa só devolve falha.
#ifndef _GLIBCXX_HAS_GTHREADS

int main() { return 2; }

#else

namespace {

// Número de threads e de linhas de cada uma.
constexpr int kThreads = 4;
constexpr int kRows = MATMUL_N / kThreads;
// Vezes que o once cede o processador à espera das outras threads.
constexpr int kYields = 100;

// Trava dos contadores e aviso de que um bloco terminou.
std::mutex lock;
std::condition_variable finished;
// O once do preenchimento das matrizes.
std::once_flag filled;
// Threads que chegaram ao once, se todas chegaram durante ele, preenchimentos
// feitos e linhas prontas.
int arrived;
bool contended;
int fills;
int rows_done;

// Quantas threads já chegaram ao once.
int Arrivals() {
    const std::lock_guard<std::mutex> guard(lock);
    return arrived;
}

// Preenche as matrizes, só depois de as outras threads chegarem ao once.
// Cede o processador com sched_yield, porque o std::this_thread::yield da
// libstdc++ gerada não cede.
void FillOnce() {
    for (int turn = 0; turn < kYields && Arrivals() < kThreads; turn++) {
        sched_yield();
    }
    contended = Arrivals() == kThreads;
    sched_yield();
    matmul_fill();
    fills++;
}

// Um bloco de linhas do produto.
void Worker(int id) {
    {
        const std::lock_guard<std::mutex> guard(lock);
        arrived++;
    }
    std::call_once(filled, FillOnce);
    multiply_rows(id * kRows, (id + 1) * kRows);
    const std::lock_guard<std::mutex> guard(lock);
    rows_done += kRows;
    finished.notify_one();
}

}  // namespace

int main() {
    std::array<std::thread, kThreads> threads;
    for (int id = 0; id < kThreads; id++) {
        threads[id] = std::thread(Worker, id);
    }
    {
        std::unique_lock<std::mutex> guard(lock);
        finished.wait(guard, [] { return rows_done == MATMUL_N; });
    }
    for (auto& thread : threads) {
        thread.join();
    }
    const uint32_t checksum = matmul_checksum();
    std::printf("matmul 0x%08" PRIx32 "\n", checksum);  // [traced]
    return contended && fills == 1 && checksum == MATMUL_EXPECTED ? 0 : 1;
}

#endif
