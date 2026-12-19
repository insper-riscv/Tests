# Documentation

🌐 [Português](../pt-br/README.md) · [English](README.md)

## 1. Using the Tests

| Document | Contents |
| :--- | :--- |
| [Repository map](testing/repository-layout.md) | What is in each folder and the prerequisites |
| [Base programs](testing/base-programs.md) | The same matrix product in C, C++ and Rust, simulated and debugged on Spike |
| [Commands by group](testing/program-groups.md) | How to run UART, stepper motor, counters, SDRAM and PLIC |
| [Configurations and new tests](../../tools/riscv_build/README.en.md) | The configuration files and how to write a test |
| [VHDL tests](../../tests/python/README.en.md) | cocotb tests that need the simulation top |
| [Regression](../../tools/regression/README.en.md) | Full run cross-checked with Spike |
| [Test levels](testing/test-levels.md) | What each VHDL verification level catches |
| [CI jobs](testing/runners.md) | Which machine runs each job |

## 2. Programs and Boards

| Document | Contents |
| :--- | :--- |
| [Board runner](testing/board-runner.md) | Running the programs on each board and the report |
| [Board results](testing/board-results.md) | Program verdicts on the boards and the conditions of each measurement |
| [Boot per profile](testing/boot-per-profile.md) | Programs that check the boot of each core profile |
| [Interrupts](testing/interrupt-programs.md) | Interrupt and access fault programs |

## 3. Troubleshooting

| Document | Contents |
| :--- | :--- |
| [PLL lock](bugs/pll-lock-loss.md) | The board answers over JTAG, but the design does not |
| [Small data](bugs/small-data-section.md) | Small globals and the `gp` register |
| [`.data` initialization](bugs/data-harvard.md) | How data reaches the data memory before `main` |
| [Per-entity tests](bugs/per-entity-tests-ci-breakage.md) | The instruction test group marked with `skip` |

## 4. Platform

These documents live in the Insper-RISC-V repository.

| Document | Contents |
| :--- | :--- |
| [Board](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/guide/placa.md) | How to compile and program the board |
| [Memory](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/memoria.md) | Memory map and architecture |
| [Runtime](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/runtime.md) | C runtime, standard output and Spike |
| [Boot](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/boot.md) | State of the core up to `main` |
| [Program update](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/atualizacao-de-programa.md) | Rewriting the instruction memory over JTAG |
| [Simulation](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/guide/simulacao.md) | Hardware top with the Quartus memories |
| [Stepper motor](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/stepper-motor.md) | Motor wiring and test program |
| [riscv-tools](https://github.com/insper-riscv/Tools/blob/main/README.en.md) | Reference of each subcommand |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../LICENSE).
