# Commands by Program Group

🌐 [Português](../../pt-br/testing/program-groups.md) · [English](program-groups.md)

How to run each group of programs, from the repository root with the submodules initialized. The folders are in the [repository map](repository-layout.md).

## 1. Common Suite

The host tests and the UART harness import `riscv-tools`, which the `uv` environment of this repository does not install. On the host they run with the environment of a [Tools](https://github.com/insper-riscv/Tools) clone next to it (`--project ../Tools`), and in the `ci-*` and `dev_tools` images, with `/opt/riscv-tools/riscv-tools/bin/python`.

```bash
riscv-tools --config tools/riscv_build/config.yaml generate-header
riscv-tools --config tools/riscv_build/config.yaml compile --emit mif   # real hardware
riscv-tools --config tools/riscv_build/config.yaml compile --emit hex   # simulation
uv run --project ../Tools python -m unittest discover -s tests/host -v   # UART harness, no board
riscv-tools --config tools/riscv_build/config.yaml sim --exclude trap-misaligned-ldst   # includes all four UART tests

# real hardware: one synthesis, dedicated physical UART, then tohost/JTAG
riscv-tools --config tools/riscv_build/config.yaml program build/real/uart-echo.mif
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --skip-program
riscv-tools --config tools/riscv_build/config.yaml run \
  --exclude uart-echo,uart-tx,uart-errors,uart-stdio --skip-reconfigure
riscv-tools --root Insper-RISC-V check-memory-map --platform src/simulation/internal-mem/platform.yaml   # memory map (in the platform)
```

## 2. UART

The `uart-tx`, `uart-echo`, `uart-errors`, and `uart-stdio` programs run in the simulation of the `internal-mem` platform and on the board because they use the serial pins of the hardware top. `uart-stdio` integrates picolibc `printf` and `scanf` with the TX/RX queues. In the simulation of the `de0-cv` platform, whose top only has the UART over JTAG, they are left out with `--exclude uart-echo,uart-tx,uart-errors,uart-stdio`.

## 3. Stepper Motor

The `stepper-motor` and `stepper-uart` programs use the four-bit GPIO of the `internal-mem` platform and run with `config.stepper-motor.yaml`. The former automatically performs 1024 half steps in each direction. The latter waits for `d` or `e` through `scanf`, performs 1024 half steps in the selected direction, and replies over the UART through `printf`. Simulation injects a command into RX and checks both the TX response and the pin sequence. The JP2-to-ULN2003 wiring is in [stepper-motor.md](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/stepper-motor.md).

## 4. Event Counters

The `hpm-*` programs cover the 29 Zihpm indices. In `asm/`, `hpm-full` expects the full profile (29 counters of 64 bits), while `hpm-sweep`, `hpm-fused-high` and `hpm-inhibit-select` adapt to the profile of the core. `hpm-reduced` expects 4 counters of 40 bits and runs in another configuration:

```bash
riscv-tools --config tools/riscv_build/config.hpm-reduced.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.hpm-reduced.yaml sim
riscv-tools --config tools/riscv_build/config.hpm-reduced-asm.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.hpm-reduced-asm.yaml sim --only hpm-sweep,hpm-fused-high,hpm-inhibit-select
```

## 5. SDRAM and instruction memory in Simulation

The simulation of the `de0-cv` (`config.sdram-flash.yaml`) runs every program of `c-sdram/` and `asm-sdram/`, `flash-const` and `cpi-kernels` included, which need the instruction memory behind the caches. Only `hex-id` is left out, because its pauses are made for a person to look at the display on the board; the `display` program covers the write and the read of the register in the simulation.

## 6. Modular Platform

The `modular` platform of the submodule runs the programs of `c/` and `asm/` in any combination of internal or external instruction and data memories, with and without instruction and data caches, chosen on the command line, without changing any versioned file. `include-modular/` holds the header with its map. The example runs architecture C (external instruction memory behind the cache, internal data memory). The `fpga-*` platforms of the submodule's ten platforms use the header of `include-fpga-integrated/`, `include-fpga-external-instruction/` or `include-fpga-sdram/`, according to the data memory map, and the `test-*` ones use the header of `include-modular/`.

```bash
ulimit -s unlimited
riscv-tools --profile rv32im_zicclsm_zicntr_zihpm_zifencei --memory instr=ext,data=int,icache=on,dcache=off \
  platform sync --prefix Insper-RISC-V --source Insper-RISC-V/src/simulation/modular/config.yaml \
  --output tools/riscv_build/config.generated.yaml
printf 'extends: config.generated.yaml\npaths: {include_dir: tools/riscv_build/include-modular, build_dir: build, c_dir: c, asm_dir: asm}\n' \
  > tools/riscv_build/config.variation.yaml
riscv-tools --config tools/riscv_build/config.variation.yaml generate-header
riscv-tools --config tools/riscv_build/config.variation.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.variation.yaml sim --exclude uart-echo,uart-tx,uart-errors,uart-stdio
```

## 7. External Interrupts through the PLIC

The programs in `asm-plic/` prove the external interrupts end to end on the `modular` platform, which has the timer, the two GPIOs, the two UARTs and the PLIC. For each source the program enables the cause in the peripheral and in the PLIC, raises the event, enters the handler, claims, services, completes and checks the logged id and status: `plic-timer` (overflow), `plic-switches` and `plic-keys` (rising edge, falling edge, high level and low level, and a pin outside the mask), `plic-uart` (transmitter empty, a received byte with TX wired to RX by the testbench, error) and `plic-uart-jtag` (the same three, with the JTAG host simulated by the testbench and commanded by the program through `fromhost`). `plic-priority` checks priority, the lower-id tie-break, the threshold and priority zero with two sources. The simulated `de0-cv` platform has the instruction memory chip, and `asm-plic-de0-cv/plic-flash` checks the completion and the refusal of a command and the transmitter-empty cause of the JTAG UART.

```bash
ulimit -s unlimited
riscv-tools --profile rv32im_zicclsm_zicsr --memory instr=ext,data=int,icache=on,dcache=off \
  platform sync --prefix Insper-RISC-V --source Insper-RISC-V/src/simulation/modular/config.yaml \
  --output tools/riscv_build/config.generated-plic.yaml
riscv-tools --config tools/riscv_build/config.plic.yaml generate-header
riscv-tools --config tools/riscv_build/config.plic.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.plic.yaml sim
riscv-tools --config tools/riscv_build/config.plic-de0-cv.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.plic-de0-cv.yaml sim
```

The map of the programs is in `include-plic/` (modular) and `include-plic-de0-cv/`, and the shared macros in `include-plic/rv32_plic_macros.h`. With `SIM_TRACE_IRQ=1` before the simulation command the testbench logs every change of the PLIC lines and of `MEIP`. The same programs run on the board with the `fpga-*` platform that has the sources, after `generate-header` and `compile`.

## 8. FreeRTOS

The programs of `FreeRTOS/tests/` run on the `modular` platform, which has the CLINT, the block that counts time and raises the periodic interrupt of the scheduler. Each one is linked with the FreeRTOS kernel, the RV32 port and the `FreeRTOSConfig.h` of the `FreeRTOS` submodule, and ends with code 0 when it passes. The command runs inside the image, from the root of the repository.

```bash
make freertos
```

The preparation rewrites, for the `rv32im_zicsr` profile, files of the memory map in the `Insper-RISC-V` submodule. The command `git -C Insper-RISC-V checkout .` restores them.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
