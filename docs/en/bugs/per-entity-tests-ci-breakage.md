# Per-entity tests (`tests/python/`)

🌐 [Português](../../pt-br/bugs/per-entity-tests-ci-breakage.md) · [English](per-entity-tests-ci-breakage.md)

This document describes the cocotb suite of `tests/python/` and the conditions for the `instructions` group to run again.

## 1. The suite

The suite runs with `uv run python tests/python/runner.py`, separate from the `riscv-tools` suite (`asm` and `c`). Each entry of `tests/python/tests.json` elaborates the VHDL top it declares, without going through the compiler, the linker, or the `config.yaml` of `riscv-tools`. The tests of isolated blocks (ALU, register file, memories) live in the repository of each block.

| Entries | Content | In the full sweep |
| :--- | :--- | :--- |
| `irq-programs` | The `asm-irq/` programs on the core, with a CLINT model | runs |
| `one`, `two`, `three`, `four`, `five`, `six`, `MUL`, `FWD`, `LOAD_USE`, and `MEXT` | Raw instruction sequences on the `internal-mem` simulation top | skipped |

## 2. Entries with `skip`

An entry with `"skip": true` and a `"skip_reason"` stays out of the full sweep; the runner prints the reason and moves on. Called by name (`uv run python tests/python/runner.py one`), the same entry runs, which shows the current error without editing `tests.json`.

## 3. Why the `instructions` group is skipped

The simulation top instantiates two instruction memories, one for the BOOT_MEMORY (generic `boot_memory_file`) and one for the instruction memory (generic `instr_file`). The ten entries of the group only pass `INSTR_FILE`. The BOOT_MEMORY then uses the default of the entity, `default.hex`, which does not exist, and the elaboration fails before any test.

Passing `boot_memory_file` would make the elaboration pass, but the tests would still be wrong.

| Assumption of the tests | What the hardware does |
| :--- | :--- |
| The reset executes the content of `instr_file` from address 0 | The reset enters through the BOOT_MEMORY, and the instruction memory starts at `0x1000` |
| The PC of instruction $n$ is $4n$, with no bubbles | The jump from the BOOT_MEMORY shifts the PC and adds bubbles |
| The top has the `CLK` port | The clock port of the top is `i_clk` |

## 4. Conditions to re-enable a test of the group

Each of the ten tests needs three items.

1. A real image in `boot_memory_file`, or a minimal stub that only jumps to `0x1000`.
2. The `.hex` of the test generated again, placed from the base of the instruction memory.
3. The Python module rewritten with the current port and signal names and with the PC and cycle counts including the boot delay.

The memory architecture and the boot are described in the [Insper-RISC-V memory documentation](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/en/platform/memoria.md).

## 5. Test failure in cocotb 2

In cocotb 2, any exception raised inside the test marks it as FAIL, and the `TestFailure` class of `cocotb.result` does not exist. The tests fail with `AssertionError`:

```python
raise AssertionError("message")
```

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
