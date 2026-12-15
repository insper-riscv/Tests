# `tests/python`: VHDL tests that need the simulation memories (cocotb and GHDL)

🌐 [Português](README.md) · [English](README.en.md)

## 1. Scope

The per-entity tests of the core (ALU, register file, control, hazard and forwarding units, extenders, store manager, bubble mux, instruction decoder) live in [Core](https://github.com/insper-riscv/Core), the memory model tests in [Memory](https://github.com/insper-riscv/Memory) and the clock generator test in [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V). What stays here needs the simulation top of the platform: the whole-core instruction tests (`unittests/instructions`), all marked `skip`, and the interrupt programs (`unittests/irq`, entry `irq-programs`), which run.

The paths in `tests.json` are relative to the root of this repository: `Insper-RISC-V/Platform/Core/...` for the core, `Insper-RISC-V/Platform/Memory/...` for the memories and `Insper-RISC-V/src/...` for the simulation top. The testbenches are cocotb modules that elaborate a few `.vhd` sources per test and drive the ports from Python, without the compiler, the linker or the `config.yaml` of `riscv-tools`.

## 2. Structure

```text
tests/python/
├── runner.py        # catalog loader and cocotb/GHDL driver
├── tests.json       # catalog: name -> {toplevel, sources, test_module, ...}
├── utils/           # helpers shared by the test modules
├── unittests/
│   ├── entities/    # per-entity tests (empty, they moved to the VHDL repositories)
│   ├── instructions/# raw hand-assembled instruction sequences
│   │   └── codes/   # the images those tests load
│   └── irq/         # the asm-irq/ programs on the core with a CLINT model
└── sim_build/       # generated, one folder per test
```

The interrupt tests are described in [interrupt-programs.md](../../docs/en/testing/interrupt-programs.md).

## 3. Running

```bash
uv run python tests/python/runner.py             # every entry of tests.json that is not marked skip
uv run python tests/python/runner.py irq-programs  # one entry, by its tests.json key
```

The `SIM` variable picks the simulator, `ghdl` by default. The command is the same one that `.github/workflows/sim.yml` runs in CI.

## 4. The Catalog

Each entry of `tests.json` is a test name, used as the command-line argument, mapped to the fields below.

| Field | Meaning |
| :--- | :--- |
| `toplevel` | VHDL entity to elaborate, in lowercase |
| `sources` | Every `.vhd` file the entity needs, relative to the root of this repository |
| `test_module` | Dotted Python path of the test file, for example `tests.python.unittests.irq.programs` |
| `parameters` | Optional, the VHDL generics to pass |
| `skip` and `skip_reason` | Optional, excluded from the full sweep with the reason printed, and still run when invoked by name |

`runner.py` derives the output group (`entities`, `instructions` or `misc`) from the `test_module` and names the `sim_build/` subfolder after it.

## 5. Writing a Test

1. Create the test module under `tests/python/unittests/`, for example:

   ```python
   import cocotb
   from cocotb.triggers import Timer


   @cocotb.test()
   async def test_basic(dut):
       dut.my_input.value = 1
       await Timer(1, unit="ns")
       assert int(dut.my_output.value) == 1
   ```

   A plain `assert` marks the test as failed under cocotb 2.0.

2. Add the entry to `tests.json`:

   ```json
   "MyEntity": {
       "toplevel": "myentity",
       "sources": ["Insper-RISC-V/Platform/Core/src/MyEntity.vhd"],
       "test_module": "tests.python.unittests.entities.MyEntity"
   }
   ```

3. Run it alone with `uv run python tests/python/runner.py MyEntity`.

## 6. The `instructions` Tests

The ten tests of the `instructions` group (`one`, `two`, `three`, `four`, `five`, `six`, `MUL`, `FWD`, `LOAD_USE` and `MEXT`) assume that the code starts executing at address `0` with no boot delay, which is not how the core resets. They carry `"skip": true`, and [per-entity-tests-ci-breakage.md](../../docs/en/bugs/per-entity-tests-ci-breakage.md) lists the conditions to enable them again.

## 7. Waveforms

Every run writes `waves.ghw` into `sim_build/<group>/<name>/`, and GTKWave opens it:

```bash
gtkwave tests/python/sim_build/instructions/one/waves.ghw
```

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../LICENSE).
