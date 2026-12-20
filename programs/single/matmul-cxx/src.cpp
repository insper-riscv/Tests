// RV32_EXT: M, Zicsr
//
// Produto de matrizes em C++, sem sistema operacional. Imprime o resumo e
// termina com 0 quando ele é o esperado.
#include <cinttypes>
#include <cstdio>

#include "matmul.h"

int main() {
    matmul_fill();
    multiply_rows(0, MATMUL_N);
    const uint32_t checksum = matmul_checksum();
    std::printf("matmul 0x%08" PRIx32 "\n", checksum);  // [traced]
    return checksum == MATMUL_EXPECTED ? 0 : 1;
}
