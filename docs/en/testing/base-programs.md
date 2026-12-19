# Base programs in C, C++ and Rust

🌐 [Português](../../pt-br/testing/base-programs.md) · [English](base-programs.md)

The base programs compute the same 16 by 16 matrix product in C (`-std=gnu23`), C++ (`-std=gnu++23`) and Rust. The digest of the product was computed outside the processor, and each program ends with 0 only when it reaches it, after writing it as `matmul 0x........`.

## 1. Programs

| Program | Language | Execution |
| :--- | :--- | :--- |
| `matmul-c`, `matmul-cxx`, `matmul-rust` | C, C++ and Rust | No operating system |
| `threads-pthread` | C | Four `pthread.h` threads |
| `threads-c11` | C | Four `threads.h` threads |
| `threads-cxx` | C++ | Four `std::thread` with `std::mutex` and `std::condition_variable` |
| `threads-rust` | Rust | Four threads of the `freertos-threads` crate |

The threads run on [FreeRTOS](https://github.com/insper-riscv/FreeRTOS), without the A extension. The sources are in `programs/`, and the product is in `programs/include/matmul.h` and in the `programs/rust/kernel` crate.

## 2. Simulation

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/programs.py sim
```

Each variant compiles the programs, checks in the disassembly that the extension shows up and simulates them on the modular platform, with the memories inside the chip.

| Variant | Extensions of the programs |
| :--- | :--- |
| `rv32im` | `M` and `Zicsr` |
| `rv32imc` | With compression (`C`) |
| `rv32imb` | With bit manipulation (`B`) |
| `rv32im_zce` | With `Zce` |

The `--variant` option picks one variant, and `--only` one program. The C and C++ libraries of each variant are generated on the first run, which takes a few minutes. The simulation of a C or C++ program with threads uses about 7 GB of memory, and with less GHDL ends with exit code 255 and no message.

## 3. Debugging

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/programs.py debug
```

Each program is compiled without optimization, with and without compression, and debugged on Spike through `riscv-tools debug`, with GDB or, for Rust, `rust-gdb`. The session stops at the product function, reads the argument and the stack, continues to the end and checks the line the program wrote.

The programs with threads use a Spike opened by the script itself, attached to `riscv-tools debug --target remote-bitbang`, because the Spike of the `spike` target starts without the timer. They start at `0x2000`, after the boot ROM of that Spike.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
