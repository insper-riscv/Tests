// RV32_EXT: M, B, Zicsr, Zbc, Zbkc, Zbkb, Zbkx
//
// Instruções de Zbc e Zbk* a partir de C++: clmul, clmulh, clmulr, brev8, zip,
// unzip, xperm4 e xperm8 pelas funções embutidas, pack pelo código que o
// compilador gera e packh em __asm__. O resumo dos resultados foi calculado
// fora do processador; o programa o escreve como "crypto 0x........" e termina
// com 0 quando ele confere.
#include <riscv_bitmanip.h>

#include <cinttypes>
#include <cstdint>
#include <cstdio>

namespace {

// Operandos testados.
constexpr int kRounds = 32;
// Resumo esperado, o mesmo do programa em Rust.
constexpr std::uint32_t kExpected = 0xf5d4894e;

// Semente volátil, para o compilador não calcular os resultados.
volatile std::uint32_t seed = 0x12345678;

// Próximo operando (xorshift de 32 bits).
std::uint32_t Next(std::uint32_t state) {
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

// Acrescenta um resultado ao resumo FNV-1a.
std::uint32_t Mix(std::uint32_t hash, std::uint32_t value) {
    return (hash ^ value) * 16777619U;
}

// Junta os bytes baixos dos dois operandos. O GCC não gera packh a partir de
// C++ nem traz uma função embutida para ela.
std::uint32_t Packh(std::uint32_t first, std::uint32_t second) {
    std::uint32_t result = 0;
    __asm__("packh %0, %1, %2" : "=r"(result) : "r"(first), "r"(second));
    return result;
}

}  // namespace

int main() {
    std::uint32_t state = seed;
    std::uint32_t hash = 2166136261U;
    for (int round = 0; round < kRounds; round++) {
        const std::uint32_t a = Next(state);
        const std::uint32_t b = Next(a);
        state = b;
        hash = Mix(hash, __riscv_clmul_32(a, b));
        hash = Mix(hash, __riscv_clmulh_32(a, b));
        hash = Mix(hash, __riscv_clmulr_32(a, b));
        hash = Mix(hash, __riscv_brev8_32(a));
        hash = Mix(hash, __riscv_zip_32(a));
        hash = Mix(hash, __riscv_unzip_32(a));
        hash = Mix(hash, __riscv_xperm4_32(a, b));
        // Índices de 0 a 7: metade deles fora da palavra, que dá zero.
        hash = Mix(hash, __riscv_xperm8_32(a, b & 0x07070707U));
        hash = Mix(hash, (a & 0xffffU) | (b << 16));
        hash = Mix(hash, Packh(a, b));
    }
    std::printf("crypto 0x%08" PRIx32 "\n", hash);
    return hash == kExpected ? 0 : 1;
}
