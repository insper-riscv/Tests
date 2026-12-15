# `.data` initialization on the Harvard core

🌐 [Português](../../pt-br/bugs/data-harvard.md) · [English](data-harvard.md)

This document describes how the core accesses the instruction memory from the MEM stage, how `.data` reaches the data memory before `main`, and what this allows the test programs to do.

## 1. Core buses

The [Core](https://github.com/insper-riscv/Core) is Harvard. The instruction and data buses are physically independent.

| Bus | Address source | Reaches |
| :--- | :--- | :--- |
| Instruction fetch | The program counter | BOOT_MEMORY and instruction memory |
| Data | The ALU result of a `lw` or `sw` | data memory |
| Second read port of the MEM stage | The same ALU result, when it falls in the instruction memory | instruction memory, as data |

Without the second port, no `lw` would reach the instruction memory, and neither `.data` nor `.rodata` could be read from there. The bus separation is a choice of this core, and the RISC-V ISA does not require it.

The split of the memory into BOOT_MEMORY (fixed bootloader), instruction memory (firmware of each test), and data memory (data), with the address map, is described in the [Insper-RISC-V memory documentation](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/memoria.md).

## 2. Copying `.data` before `main`

The BOOT_MEMORY copies nothing. The copy belongs to the picolibc `crt0`, which goes inside the image of each test: it copies `.data` from the instruction memory to the data memory with `memcpy` and zeroes `.bss` with `memset`. Each read of the instruction memory goes through the second port of the MEM stage. Where the `crt0` and the linker script come from is in the [Insper-RISC-V runtime](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/runtime.md), and the rule of the small data sections is in the [small data](small-data-section.md) document.

## 3. What this allows a test to do

An ordinary C initializer at file scope works:

```c
static volatile uint32_t value = 0xCAFEBABEu;

int main(void) {
    if (value != 0xCAFEBABEu) RV32_FAIL(1);
    RV32_PASS();
}
```

The tests `c/data-init-byte`, `c/data-init-halfword`, `c/data-init-word`, `c/data-init-word-array`, and `c/data-initialization` check this initialization, each with a different data size or shape.

## 4. Reading the verdict over JTAG

The program writes the verdict to the `tohost` word of the data memory: 1 is PASS and `(code << 1) | 1` is FAIL. On the board, `riscv-tools run` reads that word over JTAG every `quartus.poll_interval_seconds`, and a program that does not answer within its time is reported as `TIMEOUT/UNKNOWN`. A longer interval opens fewer JTAG sessions, trading detection latency for read reliability.

To repeat a single program:

```bash
riscv-tools --config tools/riscv_build/config.sdram-flash-regression.yaml run --only data-init-byte
```

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
