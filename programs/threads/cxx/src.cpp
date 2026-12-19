// RV32_EXT: M, Zicsr
//
// Produto de matrizes em quatro std::thread sobre o FreeRTOS, com std::mutex e
// std::condition_variable. Imprime o resumo e termina com 0 quando tudo
// confere.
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

constexpr int kThreads = 4;
constexpr int kRows = MATMUL_N / kThreads;

std::mutex lock;
std::condition_variable finished;
int rows_done;

void worker(int id) {
    multiply_rows(id * kRows, (id + 1) * kRows);
    const std::lock_guard<std::mutex> guard(lock);
    rows_done += kRows;
    finished.notify_one();
}

}  // namespace

int main() {
    matmul_fill();
    std::array<std::thread, kThreads> threads;
    for (int id = 0; id < kThreads; id++) {
        threads[id] = std::thread(worker, id);
    }
    {
        std::unique_lock<std::mutex> guard(lock);
        finished.wait(guard, [] { return rows_done == MATMUL_N; });
    }
    for (auto& thread : threads) {
        thread.join();
    }
    const uint32_t checksum = matmul_checksum();
    std::printf("matmul 0x%08" PRIx32 "\n", checksum);
    return checksum == MATMUL_EXPECTED ? 0 : 1;
}

#endif
