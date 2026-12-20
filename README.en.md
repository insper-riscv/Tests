# Tests

🌐 [Português](README.md) · [English](README.en.md)

Test suite of the `RV32` RISC-V core of [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V), on the platforms of [Platform](https://github.com/insper-riscv/Platform): C and assembly programs for simulation and FPGA boards.

Each program checks its own result and reports whether it passed. The [`riscv-tools`](https://github.com/insper-riscv/Tools) package compiles, simulates and runs the programs.

## 1. What Is Here

### 1.1. Test Programs

| Folder | What it tests |
| :--- | :--- |
| `asm/`, `c/` | Instructions, extensions and C library; this is the common suite |
| `asm-sdram/`, `c-sdram/` | SDRAM and instruction memory behind the caches |
| `asm-irq/`, `asm-plic/`, `asm-plic-de0-cv/` | Interrupts, access faults and the external interrupt controller (PLIC) |
| `c-boot/`, `cxx-boot/`, `c-boot-seq/` | Startup of each core profile and the test sequence on the board |
| `c-sdram-update/`, `c-sdram-bank-b/` | Update over UART of the program stored in the instruction memory |
| `c-stepper/` | Stepper motor wired to the general purpose pins |
| `programs/` | Programs in C, C++ and Rust: the same matrix product without an operating system and in threads, Zbc and Zbk*, and file reading through semihosting ([base programs](docs/en/testing/base-programs.md)) |
| `FreeRTOS/tests/` | The [FreeRTOS](https://github.com/insper-riscv/FreeRTOS) real-time operating system, as a submodule, with a two-task program switched by the timer interrupt |
| `asm-hpm-reduced/` | Core with fewer event counters |

### 1.2. Tools

| Folder | What it is for |
| :--- | :--- |
| `tools/riscv_build/` | `riscv-tools` configurations, one per platform and program group |
| `tools/board/` | Runs the programs on the boards |
| `tools/regression/` | Runs the full regression and compares with the Spike reference simulator |
| `tools/programs/`, `tools/sim/` | Simulate, debug and trace the base programs and run the matrix of Z extensions |
| `tools/boot/`, `tools/headers/`, `tools/flash_update/` | Check the boot and the headers and build the update image |
| `tests/host/`, `tests/python/` | Tests of the tools on the computer and tests in VHDL |

## 2. How to Run

The simulation only needs Docker. The `dev_tools` image carries the compiler, the simulator and `riscv-tools`.

```bash
git clone --recurse-submodules https://github.com/insper-riscv/Tests.git
cd Tests
docker run --rm -it --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/w" -w /w \
  ghcr.io/insper-riscv/dev_tools:latest bash
```

Inside the container:

```bash
riscv-tools --config tools/riscv_build/config.yaml generate-header
riscv-tools --config tools/riscv_build/config.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.yaml sim --exclude trap-misaligned-ldst
/opt/riscv-tools/riscv-tools/bin/python -m unittest discover -s tests/host
```

The excluded program expects a core without hardware misaligned access (Zicclsm extension).

Running on a board needs Quartus and the board connected over JTAG; see the [board runner](docs/en/testing/board-runner.md).

## 3. Where to Start

| I want to ... | Read ... |
| :--- | :--- |
| Know what is in each folder | [Repository map](docs/en/testing/repository-layout.md) |
| Run a specific group of programs | [Commands by group](docs/en/testing/program-groups.md) |
| Write a new test | [Configurations and new tests](tools/riscv_build/README.en.md) |
| See all documents | [Documentation index](docs/en/README.md) |
| Contribute | [Contribution guide](CONTRIBUTING.en.md) |

## 4. Authors and License

See the [authors](AUTHORS.en.md), the [citation data](CITATION.cff) and the [Apache 2.0 license](LICENSE).

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
