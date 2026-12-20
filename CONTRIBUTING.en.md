# Contribution Guide

🌐 [Português](CONTRIBUTING.md) · [English](CONTRIBUTING.en.md)

This document defines the contribution rules for the `Testes` repository. The per-language code rules and the common rules live in the organization guides; only the rules that belong to this repository stay here.

## 1. Organization Guides

The common rules (language, suppressions, secrets, and verification) are in the [guides README](https://github.com/insper-riscv/.github/blob/main/contributing/README.en.md). The guides of the languages this repository uses are:

| Language | Where it is used | Guide |
| :--- | :--- | :--- |
| C | Test programs, runtime, and fixtures (`c*/`) | [c.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/c.md) |
| C++ | Programs in `cxx-boot/` | [cpp.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/cpp.md) |
| Python | `tools/` and `tests/` | [python.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/python.md) |
| Rust | Base programs of `programs/rust/` | [rust.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/rust.md) |
| Bash | `tools/flash_update/make_images.sh` | [bash.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/bash.md) |
| Markdown | Every `.md` | [markdown.md](https://github.com/insper-riscv/.github/blob/main/contributing/en/markdown.md) |

The Markdown guide requires `README`, `CONTRIBUTING`, and `AUTHORS` mirrored in Portuguese (`*.md`) and English (`*.en.md`), with a language switcher, numbered sections, and a license footer.

## 2. C-Specific Rules

The programs run in the hosted picolibc environment, and `riscv-tools` passes the compile flags on every compile. Where this repository is stricter than the C guide, the rule below applies.

| Rule | Specification |
| :--- | :--- |
| Language standard | C23 with GCC extensions (`-std=gnu23`) across all `.c` and `.h` files |
| Warnings | `-Wall -Wextra -Werror`, without `-Wpedantic`; no warning is accepted |
| Headers | The standard guarantees in a freestanding environment only `<float.h>`, `<iso646.h>`, `<limits.h>`, `<stdalign.h>`, `<stdarg.h>`, `<stdbit.h>`, `<stdbool.h>`, `<stddef.h>`, `<stdint.h>`, and `<stdnoreturn.h>` (clause 4); `<stdio.h>` and `<stdlib.h>` come from picolibc and only the programs that test the library include them |
| Naming | Identifiers in English with `snake_case`, constants and macros in `UPPER_SNAKE_CASE`, types with the `_t` suffix |
| Compiler extension | The only one accepted is `__asm__`, restricted to instructions C cannot express (CSR reads, `fence.i`, and the `lh`, `lhu`, `sh`, `lw`, and `sw` that the test measures) and to the instruction memory update routine, always with a comment; for the end of an unreachable path, use `unreachable()` from `<stddef.h>` |

The reference standard is [ISO/IEC 9899:2024](https://www.iso.org/standard/82075.html). In academic work, cite it with the BibTeX entry below:

```bibtex
@misc{iso9899,
  title        = {Information technology, Programming languages, C},
  author       = {{ISO/IEC}},
  year         = {2024},
  note         = {ISO/IEC 9899:2024 (C23)},
  howpublished = {\url{https://www.iso.org/standard/82075.html}}
}
```

## 3. Mandatory Verification Before Opening a Pull Request

Besides the commands of each guide, any change to code, configuration, or documentation must pass all commands below without errors before submission, in the `ghcr.io/insper-riscv/dev_tools` image, from the repository root and with the submodules initialized:

```bash
riscv-tools --config tools/riscv_build/config.yaml generate-header          # Generates rv32_test.h
riscv-tools --config tools/riscv_build/config.yaml compile --emit hex       # Compiles every test program
riscv-tools --config tools/riscv_build/config.yaml sim                      # Runs the simulation suite
riscv-tools --root . check-tree --kind tests                                # Repository tree
/opt/riscv-tools/riscv-tools/bin/python -m unittest discover -s tests/host  # Host tests (harness, runner, regression and headers)
make check-headers                                                          # Each rv32_platform.h against its platform.yaml
```

The CI runs the jobs below on every Pull Request.

| Job | What it checks |
| :--- | :--- |
| `Repository: Tree` | The repository tree, with `riscv-tools check-tree` |
| `Repository: Guides` | The Markdown and Bash guides, with `riscv-tools --root . check-guides --lang markdown,bash` in the `ci-elf` image, and old names, with `riscv-tools --root . check-names` |
| `Repository: Version-Bump` | The version of `pyproject.toml` and `uv.lock` above the one on `main` when the PR changes more than documentation, submodules and CI |
| `Python: Unit-Test (host)` and `VHDL: Unit-Test` | The host tests and the per-entity tests |
| `Rust: Lint` | `rustfmt` and `clippy -D warnings` of `programs/rust/` |
| `VHDL: Simulation (<variant>)` | Each combination of architecture, base and Z extensions, each stage of the regression (only outside Pull Requests) and each variant of the base programs; the stepper motor one, on a GitHub-hosted runner |
| `Programs: Trace (<protocol>, <variant>)` | The base programs rebuilt down to the source line from the trace, with `tools/programs/traced.py`, in E-Trace and N-Trace |
| `Programs: Debug (Spike)` | The base programs debugged on Spike with GDB and `rust-gdb` |
| `VHDL: Simulation (all)` | Passes when none of the jobs it depends on failed or was cancelled; `VHDL: Simulation (stepper-motor)` is not among them |
| `CI: Reuse` | Computes, for each simulation and for each profile of the matrix, the key of the inputs and takes out of the CI the ones that already passed with the same key |

Each simulation test job has a 2-hour time limit.

The key of a simulation is the hash of the versioned tree without the documentation and without the other workflows, with the commit of the `Platform` submodule, and of the digest of the `ci-elf` image. A manual run never reuses a pass. The test on the board (`FPGA: Real-Test`) depends on the state of the board and is never reused.

When adding, renaming, or removing any versioned file, immediately update:
- `tools/riscv_build/config.yaml`
- `docs/`
- `README.md`, `README.en.md`, and the affected documentation

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](LICENSE).
