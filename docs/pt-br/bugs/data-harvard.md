# Inicialização de `.data` no core Harvard

🌐 [Português](data-harvard.md) · [English](../../en/bugs/data-harvard.md)

Este documento descreve como o core acessa a memória de instruções a partir do estágio MEM, como o `.data` chega à memória de dados antes de `main` e o que isso permite aos programas de teste.

## 1. Barramentos do core

O [Core](https://github.com/insper-riscv/Core) é Harvard. Os barramentos de instrução e de dado são fisicamente independentes.

| Barramento | Origem do endereço | Alcança |
| :--- | :--- | :--- |
| Busca de instrução | O contador de programa | BOOT_MEMORY e memória de instruções |
| Dado | O resultado da ALU de um `lw` ou `sw` | memória de dados |
| Segunda porta de leitura do estágio MEM | O mesmo resultado da ALU, quando ele cai na memória de instruções | memória de instruções, como dado |

Sem a segunda porta, nenhum `lw` alcançaria a memória de instruções, e nem o `.data` nem o `.rodata` poderiam ser lidos de lá. A separação dos barramentos é uma escolha deste core, e a ISA RISC-V não a exige.

A divisão da memória em BOOT_MEMORY (bootloader fixo), memória de instruções (firmware de cada teste) e memória de dados (dado), com o mapa de endereços, está descrita na [documentação de memória do Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/memoria.md).

## 2. Cópia de `.data` antes de `main`

A BOOT_MEMORY não copia nada. A cópia é do `crt0` da picolibc, que vai dentro da imagem de cada teste: ele copia o `.data` da memória de instruções para a memória de dados com `memcpy` e zera o `.bss` com `memset`. Cada leitura da memória de instruções passa pela segunda porta do estágio MEM. A origem do `crt0` e do linker script está no [runtime do Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/runtime.md), e a regra das seções de dados pequenos, no documento de [dados pequenos](small-data-section.md).

## 3. O que isso permite a um teste

Um inicializador C comum em escopo de arquivo funciona:

```c
static volatile uint32_t value = 0xCAFEBABEu;

int main(void) {
    if (value != 0xCAFEBABEu) RV32_FAIL(1);
    RV32_PASS();
}
```

Os testes `c/data-init-byte`, `c/data-init-halfword`, `c/data-init-word`, `c/data-init-word-array` e `c/data-initialization` verificam essa inicialização, cada um com um tamanho ou forma de dado diferente.

## 4. Leitura do veredito pelo JTAG

O programa grava o veredito na palavra `tohost` da memória de dados: 1 é PASS e `(código << 1) | 1` é FAIL. Na placa, o `riscv-tools run` lê essa palavra por JTAG em intervalos de `quartus.poll_interval_seconds`, e um programa que não responde dentro do tempo dele é reportado como `TIMEOUT/UNKNOWN`. Um intervalo maior abre menos sessões de JTAG, trocando latência de detecção por confiabilidade de leitura.

Para repetir um único programa:

```bash
riscv-tools --config tools/riscv_build/config.sdram-flash-regression.yaml run --only data-init-byte
```

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
