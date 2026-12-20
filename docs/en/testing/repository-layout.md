# Repository Map

🌐 [Português](../../pt-br/testing/repository-layout.md) · [English](repository-layout.md)

Where each test program and tool lives, and what is needed to run them. The platform configuration comes from the [Platform](https://github.com/insper-riscv/Platform) submodule.

## 1. Prerequisites

Real-hardware tests require a workstation with Quartus, Docker, `uv`, the board on JTAG, and a self-hosted GitHub Actions runner; the RISC-V GCC comes from the `ci-elf` image of the [Infra](https://github.com/insper-riscv/Infra) repository. The simulation runs inside the `ci-elf` or `dev_tools` images, which carry the RISC-V GCC with picolibc, Spike, GHDL, and `riscv-tools`.

## 2. Folders

| Path | Contents |
| :--- | :--- |
| `asm/`, `c/` | The 132 common tests of the suite (91 in assembly and 41 in C), one `<name>/src.S` or `<name>/src.c` per folder |
| `c-stepper/` | The `stepper-motor` and `stepper-uart` programs, exclusive to the `internal-mem` motor GPIO and run with `config.stepper-motor.yaml` |
| `asm-hpm-reduced/` | The `hpm-reduced` program, which expects the core with 4 event counters of 40 bits and so lives apart from `asm/` (which runs on the full profile); it runs with `config.hpm-reduced.yaml` |
| `c-sdram/`, `asm-sdram/` | C and assembly programs that use the SDRAM and the instruction memory behind the caches (`de0-cv` platform), one `<name>/src.c` or `<name>/src.S` per folder |
| `asm-irq/` | Interrupt and access fault programs ([interrupt-programs.md](interrupt-programs.md)) |
| `asm-plic/`, `asm-plic-de0-cv/` | External interrupt programs through the PLIC, on the `modular` platform and on the `de0-cv` simulation |
| `FreeRTOS/` | [FreeRTOS](https://github.com/insper-riscv/FreeRTOS) submodule: the port, the FreeRTOS kernel and, in `tests/`, the programs that run on the `modular` platform with `config.freertos.yaml` (`make freertos`) |
| `c-sdram-update/` | The instruction memory program update programs, `flash-update` (complete update of bank B) and `flash-update-interrupted` (the header of bank B is not written, the system returns to bank A); each receives the image of `uart_input.txt` over the UART and runs with `config.sdram-flash-update.yaml` (fast chip) and `config.sdram-flash-update-slow.yaml` (slow chip) |
| `c-sdram-bank-b/` | The bank B program that the update tests send (`update-new`), linked from bank B and packed as version 2; `make flash-update-images` rebuilds it and writes the `uart_input.txt` of the tests |
| `c-boot/`, `cxx-boot/`, `c-boot-seq/` | The boot programs per profile: the state the BOOT leaves at `main` and the wait between tests (`c-boot/`), C++ on top of the `crt0` (`cxx-boot/`) and the programs that pass, fail and hang on purpose, for the board sequence (`c-boot-seq/`); they run in simulation, on the DE0-CV and on the DE2-115 ([boot-per-profile.md](boot-per-profile.md)) |
| `programs/` | The base programs in C, C++ and Rust ([base-programs.md](base-programs.md)) |
| `tools/programs/`, `tools/sim/` | `programs.py`, which simulates and debugs the base programs, `traced.py`, which rebuilds them from the trace, and `variations.py`, which runs the suite on one memory architecture, one base and each Z variation |
| `tools/flash_update/` | `make_images.sh`, which builds the image of bank B and checks it against the `uart_input.txt` with `--check` |
| `tools/regression/` | `regression.py` and `plan.json`, which run every program on each platform, cross-check the result on Spike and write the single report (`make regression`, [README](../../../tools/regression/README.en.md)) |
| `tools/riscv_build/` | This project's configuration for `riscv-tools` (`config.yaml`, `config.fpga-sim.yaml`, `config.sdram-flash.yaml` and its variants for the DE0-CV, `config.hpm-reduced.yaml` and `config.hpm-reduced-asm.yaml` for the core of 4 counters of 40 bits): it extends the `config.platform-*.yaml` that `riscv-tools platform sync` generates from the [Platform](https://github.com/insper-riscv/Platform) submodule (toolchain, memory map, runtime, Quartus project, and simulation), and adds only the test paths |
| `tools/board/` | `board_run.py`, which runs the programs on the DE0-CV, DE0-Nano, DE10-Lite and DE2-115 boards, and `board_update.py`, which drives the instruction memory update programs ([board-runner.md](board-runner.md)) |
| `tools/boot/` | `boot_profile.py`, which runs the boot programs of each profile in the simulation of the modular platform and checks the size, the wait point and the `fence.i` of the BOOT that was built ([boot-per-profile.md](boot-per-profile.md)) |
| `tools/headers/` | `check_platform_headers.py`, which checks each `include-<board>/rv32_platform.h` against the `platform.yaml` of the platform (`make check-headers`) |
| `tests/host/` | Unit tests of the physical UART harness, the board runner, the regression and the header check, with no board needed |
| `tests/python/` | Remaining per-entity tests in `tests.json`: raw instruction sequences, all marked `skip`, and `irq-programs`, which runs the interrupt programs on the core ([documentation](../../../tests/python/README.en.md)) |
| `.github/workflows/` | `real.yml` (real hardware), `sim.yml` (simulation), `sim-fpga.yml` (hardware-top simulation), `tree.yml` (repository tree, with `riscv-tools check-tree`), `lint.yml` (Markdown and Bash guides), and `version-bump.yml` (project version) |
| `docs/` | Hardware and test references in `docs/en/bugs/` and `docs/en/testing/`; the memory architecture, boot, runtime, and board programming are in the `docs/` of the [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V) repository |

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
