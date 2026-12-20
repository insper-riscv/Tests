# Programas base em C, C++ e Rust

🌐 [Português](base-programs.md) · [English](../../en/testing/base-programs.md)

Os programas base são escritos em C (`-std=gnu23`), C++ (`-std=gnu++23`) e Rust. A maior parte calcula o mesmo produto de matrizes 16 por 16. O resumo do produto foi calculado fora do processador, e cada um desses programas termina com 0 só quando chega a ele e o escreve como `matmul 0x........`.

## 1. Programas

| Programa | Linguagem | Execução |
| :--- | :--- | :--- |
| `matmul-c`, `matmul-cxx`, `matmul-rust` | C, C++ e Rust | Sem sistema operacional |
| `threads-pthread` | C | Quatro threads de `pthread.h` |
| `threads-c11` | C | Quatro threads de `threads.h` |
| `threads-cxx` | C++ | Quatro `std::thread` com `std::mutex` e `std::condition_variable` |
| `threads-rust` | Rust | Quatro threads do crate `freertos-threads` |
| `crypto-cxx`, `crypto-rust` | C++ e Rust | Instruções de `Zbc`, `Zbkb` e `Zbkx`, só na simulação da variante `rv32imb` |
| `file-c`, `file-cxx`, `file-rust` | C, C++ e Rust | Leem um arquivo do computador por semihosting, só na depuração |

As threads rodam sobre o [FreeRTOS](https://github.com/insper-riscv/FreeRTOS), sem a extensão A. Os fontes ficam em `programs/`, e o produto em `programs/include/matmul.h` e no crate `programs/rust/kernel`.

Nos programas com threads em C e C++, as quatro threads disputam o preenchimento das matrizes, feito uma única vez, e o programa confere que todas chegaram a ele enquanto rodava.

| Programa | Uma única vez | Dado por thread, com destrutor |
| :--- | :--- | :--- |
| `threads-pthread` | `pthread_once` | `pthread_key_t` |
| `threads-c11` | `call_once` | `tss_t` |
| `threads-cxx` | `std::call_once` | Não usa |

Os programas de criptografia resumem os resultados de `clmul`, `clmulh`, `clmulr`, `brev8`, `zip`, `unzip`, `xperm4`, `xperm8`, `pack` e `packh` sobre os mesmos operandos, e comparam o resumo com o calculado fora do processador.

## 2. Simulação

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/programs.py sim
```

Cada variante compila os programas, confere no disassembly que a extensão aparece e simula na plataforma modular, com as memórias dentro do chip.

| Variante | Extensões dos programas |
| :--- | :--- |
| `rv32im` | `M` e `Zicsr` |
| `rv32imc` | Com compressão (`C`) |
| `rv32imb` | Com manipulação de bits (`B`), `Zbc`, `Zbkb`, `Zbkc` e `Zbkx` |
| `rv32im_zce` | Com `Zce` |

A opção `--variant` escolhe uma variante, e `--only` um programa. As bibliotecas C e C++ de cada variante são geradas na primeira execução, o que leva alguns minutos. A simulação de um programa com threads em C ou C++ usa cerca de 7 GB de memória, e com menos o GHDL termina com o código 255 sem mensagem.

## 3. Depuração

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/programs.py debug
```

Cada programa do produto ou de arquivo é compilado sem otimização, com e sem compressão, e depurado no Spike pelo `riscv-tools debug`, com o GDB ou, no Rust, com o `rust-gdb`. A sessão para numa função do programa, lê um argumento e a pilha, continua até o fim e confere a linha que o programa escreveu.

Os programas de arquivo abrem `programs/file/host.txt` no computador, pela `picolibc` em C e C++ e pelo módulo que o `riscv-tools debug-semihosting` gera em Rust, e escrevem a linha lida como `file: ...`.

Os programas com threads usam um Spike aberto pelo próprio roteiro, ligado ao `riscv-tools debug --target remote-bitbang`, porque o Spike do alvo `spike` sobe sem o temporizador. Eles começam em `0x2000`, depois da ROM de partida desse Spike.

## 4. Trace

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/traced.py
```

Os sete programas do produto rodam na plataforma modular com o codificador de trace, sem e com compressão (`rv32im` e `rv32imc`), em E-Trace e em N-Trace. O hardware tem a `Zca` nas duas variantes, e o que muda é o código do programa. O próprio programa liga o trace antes do `main`, por `programs/runtime/trace.c`, e o testbench grava o que sai da ponte ATB.

O `riscv-tools trace decode` reconstrói o caminho até a linha do código. Cada programa passa quando o caminho alcança as linhas marcadas com `// [traced]` no fonte dele e no produto, quando é um trecho do que o hart retirou e quando é o mesmo que um decodificador independente lê, o `nexrv` na N-Trace e, na E-Trace sem threads, o `etrace-decode`. As opções `--protocol`, `--variant` e `--only` escolhem um subconjunto.

Na E-Trace com threads não há segundo decodificador. O `etrace-decode` para com `UnprocessedBranches` numa interrupção logo depois de um desvio, o que o temporizador do FreeRTOS provoca.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
