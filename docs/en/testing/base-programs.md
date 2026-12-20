# Base programs in C, C++ and Rust

🌐 [Português](../../pt-br/testing/base-programs.md) · [English](base-programs.md)

The base programs are written in C (`-std=gnu23`), C++ (`-std=gnu++23`) and Rust. Most of them compute the same 16 by 16 matrix product. The digest of the product was computed outside the processor, and each of those programs ends with 0 only when it reaches it, after writing it as `matmul 0x........`.

## 1. Programs

| Program | Language | Execution |
| :--- | :--- | :--- |
| `matmul-c`, `matmul-cxx`, `matmul-rust` | C, C++ and Rust | No operating system |
| `threads-pthread` | C | Four `pthread.h` threads |
| `threads-c11` | C | Four `threads.h` threads |
| `threads-cxx` | C++ | Four `std::thread` with `std::mutex` and `std::condition_variable` |
| `threads-rust` | Rust | Four threads of the `freertos-threads` crate |
| `crypto-cxx`, `crypto-rust` | C++ and Rust | `Zbc`, `Zbkb` and `Zbkx` instructions, only in the simulation of the `rv32imb` variant |
| `file-c`, `file-cxx`, `file-rust` | C, C++ and Rust | Read a file of the computer through semihosting, only under the debugger |

The threads run on [FreeRTOS](https://github.com/insper-riscv/FreeRTOS), without the A extension. The sources are in `programs/`, and the product is in `programs/include/matmul.h` and in the `programs/rust/kernel` crate.

In the threaded C and C++ programs, the four threads compete to fill the matrices, which happens only once, and the program checks that all of them reached that point while it was running.

| Program | Only once | Per-thread data, with destructor |
| :--- | :--- | :--- |
| `threads-pthread` | `pthread_once` | `pthread_key_t` |
| `threads-c11` | `call_once` | `tss_t` |
| `threads-cxx` | `std::call_once` | Not used |

The cryptography programs digest the results of `clmul`, `clmulh`, `clmulr`, `brev8`, `zip`, `unzip`, `xperm4`, `xperm8`, `pack` and `packh` over the same operands, and compare the digest with the one computed outside the processor.

## 2. Simulation

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/programs.py sim
```

Each variant compiles the programs, checks in the disassembly that the extension shows up and simulates them on the modular platform, with the memories inside the chip.

| Variant | Extensions of the programs |
| :--- | :--- |
| `rv32im` | `M` and `Zicsr` |
| `rv32imc` | With compression (`C`) |
| `rv32imb` | With bit manipulation (`B`), `Zbc`, `Zbkb`, `Zbkc` and `Zbkx` |
| `rv32im_zce` | With `Zce` |

The `--variant` option picks one variant, and `--only` one program. The C and C++ libraries of each variant are generated on the first run, which takes a few minutes. The simulation of a C or C++ program with threads uses about 7 GB of memory, and with less GHDL ends with exit code 255 and no message.

## 3. Debugging

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/programs.py debug
```

Each product or file program is compiled without optimization, with and without compression, and debugged on Spike through `riscv-tools debug`, with GDB or, for Rust, `rust-gdb`. The session stops at a function of the program, reads an argument and the stack, continues to the end and checks the line the program wrote.

The file programs open `programs/file/host.txt` on the computer, through `picolibc` in C and C++ and through the module that `riscv-tools debug-semihosting` generates in Rust, and write the line they read as `file: ...`.

The programs with threads use a Spike opened by the script itself, attached to `riscv-tools debug --target remote-bitbang`, because the Spike of the `spike` target starts without the timer. They start at `0x2000`, after the boot ROM of that Spike.

## 4. Trace

```bash
/opt/riscv-tools/riscv-tools/bin/python -I tools/programs/traced.py
```

The seven product programs run on the modular platform with the trace encoder, without and with compression (`rv32im` and `rv32imc`), in E-Trace and in N-Trace. The hardware has `Zca` in both variants, and what changes is the code of the program. The program itself turns the trace on before `main`, through `programs/runtime/trace.c`, and the testbench records what comes out of the ATB bridge.

`riscv-tools trace decode` rebuilds the path down to the source line. Each program passes when the path reaches the lines marked with `// [traced]` in its source and in the product, when it is a run of what the hart retired and when it is the same one an independent decoder reads, `nexrv` for N-Trace and, for E-Trace without threads, `etrace-decode`. The `--protocol`, `--variant` and `--only` options choose a subset.

E-Trace with threads has no second decoder. `etrace-decode` stops with `UnprocessedBranches` on an interrupt right after a branch, which the FreeRTOS timer causes.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
