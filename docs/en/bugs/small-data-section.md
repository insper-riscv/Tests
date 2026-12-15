# Small data (`.sdata`, `.sbss`) and the `gp` register

🌐 [Português](../../pt-br/bugs/small-data-section.md) · [English](small-data-section.md)

This document describes how RISC-V GCC places small globals in their own sections, what the `crt0` and the linker script must do for those globals to work, and how to diagnose a failure in this area.

## 1. Small globals and `gp`

By ABI default, RISC-V GCC places small globals in `.sdata` (initialized) and `.sbss` (zeroed), and accesses them relative to the `gp` register (`lb rd, offset(gp)`) instead of by absolute address. The instructions become shorter, but the access is only correct if `gp` points near the middle of the small data region, by the `__global_pointer$` convention.

Two requirements follow from this.

| Requirement | Where it is met |
| :--- | :--- |
| `gp` initialized before any access relative to it | `_start` of the picolibc `crt0` |
| `.sdata` and `.sbss` within the ranges the `crt0` copies and zeroes | `picolibc.ld` linker script |

Both come from the toolchain, and the project has no `crt0` or linker script of its own for test programs. The BOOT_MEMORY does not prepare `gp`, `.data` or `.bss`. The complete state at the moment `main()` is called is in the [Insper-RISC-V boot document](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/boot.md).

## 2. Effect of breaking the requirements

A program linked with another linker script or another startup may break one of the two requirements.

| Violation | Effect |
| :--- | :--- |
| `.sdata` outside the copy range | The global keeps whatever the data memory holds |
| `gp` not initialized | Every access relative to it goes to an arbitrary address |

The visible result may be a program that never writes the verdict, because the trap handler that the BOOT installs holds the core in a loop.

## 3. Diagnosis

The commands below, on the `.elf` that `riscv-tools compile` leaves in the build folder, confirm the situation.

| Command | What to look for |
| :--- | :--- |
| `riscv32-unknown-elf-nm build/real/<test>.elf \| grep __global_pointer` | The value `gp` must have |
| `riscv32-unknown-elf-readelf -S build/real/<test>.elf \| grep -E "data\|bss"` | Address and size of `.data` and `.bss` in the data memory, and no data section outside them |

The `data-init-byte` test (`c/data-init-byte/src.c`) isolates the case of a single initialized byte in `.data`.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
