// Produto de matrizes que todos os programas base calculam. O resultado
// esperado foi calculado fora do processador, e as versões em C, C++ e Rust têm
// de chegar a ele.
#ifndef MATMUL_H_
#define MATMUL_H_

#include <stdint.h>

// Lado das matrizes.
#define MATMUL_N 16
// Resumo FNV-1a (palavra a palavra) do produto.
#define MATMUL_EXPECTED UINT32_C(0xbcc775c5)

static int32_t matmul_a[MATMUL_N][MATMUL_N];
static int32_t matmul_b[MATMUL_N][MATMUL_N];
static int32_t matmul_c[MATMUL_N][MATMUL_N];

// Preenche os dois operandos.
static inline void matmul_fill(void) {
    for (int row = 0; row < MATMUL_N; row++) {
        for (int col = 0; col < MATMUL_N; col++) {
            matmul_a[row][col] = row + col + 1;
            matmul_b[row][col] = (row * 3) - (col * 2);
        }
    }
}

// Calcula as linhas de first até last, sem incluir last.
static inline void multiply_rows(int first, int last) {
    for (int row = first; row < last; row++) {
        for (int col = 0; col < MATMUL_N; col++) {
            int32_t sum = 0;
            for (int k = 0; k < MATMUL_N; k++) {
                sum += matmul_a[row][k] * matmul_b[k][col];  // [traced]
            }
            matmul_c[row][col] = sum;  // [traced]
        }
    }
}

// Resume o produto numa palavra.
static inline uint32_t matmul_checksum(void) {
    uint32_t hash = UINT32_C(2166136261);
    for (int row = 0; row < MATMUL_N; row++) {
        for (int col = 0; col < MATMUL_N; col++) {
            hash = (hash ^ (uint32_t)matmul_c[row][col]) * UINT32_C(16777619);
        }
    }
    return hash;
}

#endif  // MATMUL_H_
