# Dados pequenos (`.sdata`, `.sbss`) e o registrador `gp`

🌐 [Português](small-data-section.md) · [English](../../en/bugs/small-data-section.md)

Este documento descreve como o GCC RISC-V coloca globais pequenos em seções próprias, o que o `crt0` e o linker script precisam fazer para que esses globais funcionem e como diagnosticar uma falha nessa região.

## 1. Globais pequenos e `gp`

Por padrão da ABI, o GCC RISC-V coloca globais pequenos em `.sdata` (inicializados) e `.sbss` (zerados), e os acessa relativos ao registrador `gp` (`lb rd, offset(gp)`) em vez de por endereço absoluto. As instruções ficam mais curtas, mas o acesso só é correto se `gp` apontar para perto do meio da região de dados pequenos, pela convenção `__global_pointer$`.

Dois requisitos decorrem disso.

| Requisito | Onde é atendido |
| :--- | :--- |
| `gp` inicializado antes de qualquer acesso relativo a ele | `_start` do `crt0` da picolibc |
| `.sdata` e `.sbss` dentro dos intervalos que o `crt0` copia e zera | Linker script `picolibc.ld` |

Os dois vêm da toolchain, e o projeto não tem `crt0` nem linker script próprios para programas de teste. A BOOT_MEMORY não prepara `gp`, `.data` nem `.bss`. O estado completo no instante em que `main()` é chamado está no [documento de boot do Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/boot.md).

## 2. Efeito de violar os requisitos

Um programa ligado com outro linker script ou outro startup pode quebrar um dos dois requisitos.

| Violação | Efeito |
| :--- | :--- |
| `.sdata` fora do intervalo de cópia | O global fica com o conteúdo que a memória de dados tiver |
| `gp` sem inicializar | Todo acesso relativo a ele vai para um endereço arbitrário |

O resultado visível pode ser um programa que nunca escreve o veredito, porque o tratador de trap que a BOOT instala prende o núcleo num laço.

## 3. Diagnóstico

Os comandos abaixo, sobre o `.elf` que o `riscv-tools compile` deixa na pasta de build, confirmam a situação.

| Comando | O que procurar |
| :--- | :--- |
| `riscv32-unknown-elf-nm build/real/<teste>.elf \| grep __global_pointer` | O valor que `gp` deve ter |
| `riscv32-unknown-elf-readelf -S build/real/<teste>.elf \| grep -E "data\|bss"` | Endereço e tamanho de `.data` e `.bss` na memória de dados, e nenhuma seção de dados fora delas |

O teste `data-init-byte` (`c/data-init-byte/src.c`) isola o caso de um único byte inicializado em `.data`.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
