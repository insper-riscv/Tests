# Where each CI job runs

🌐 [Português](../../pt-br/testing/runners.md) · [English](runners.md)

The repository workflows use GitHub-hosted runners and the lab's own runners, depending on what each job needs.

## 1. Jobs per runner

| Workflow | Job | Runner | Container |
| :--- | :--- | :--- | :--- |
| `sim.yml` | `Python: Unit-Test (host)`, `VHDL: Simulation (<arch>-<base>)`, `VHDL: Simulation (sdram-flash)`, `VHDL: Simulation (flash-slow)`, `VHDL: Simulation (update, <config>)`, `VHDL: Unit-Test`, `VHDL: Simulation (regression)` | `self-hosted` with the `sim` label | `ghcr.io/insper-riscv/ci-elf:latest` |
| `sim.yml` | `VHDL: Simulation (stepper-motor)` | `ubuntu-26.04` | `ghcr.io/insper-riscv/ci-elf:latest` |
| `sim.yml` | `VHDL: Simulation (all)` (aggregator) and `CI: Reuse` | `ubuntu-26.04` | none |
| `lint.yml` | `Repository: Guides` | `ubuntu-26.04` | `ghcr.io/insper-riscv/ci-elf:latest` |
| `version-bump.yml` | `Repository: Version-Bump` | `ubuntu-26.04` | none |
| `tree.yml` | `Repository: Tree` | `ubuntu-26.04` | none |
| `sim-fpga.yml` | all | as defined in the file itself | as defined in the file itself |
| `real.yml` | board tests | `self-hosted` with the `quartus` label and, per job, `DE0-CV` or `DE2-115` | as defined in the file itself |

The GHDL and cocotb simulations on the `sim` runner need neither Quartus nor a board.

## 2. RUNNERS_SIM variable

The `RUNNERS_SIM` repository variable selects the runner of the `sim.yml` simulation jobs.

| Situation | Runner of the simulation jobs |
| :--- | :--- |
| `RUNNERS_SIM` unset or set to any value other than `hosted` | `self-hosted` with the `sim` label |
| `RUNNERS_SIM` equal to `hosted` | `ubuntu-26.04` |
| Pull request from a fork, any `RUNNERS_SIM` value | `ubuntu-26.04` |

## 3. Board runners

`real.yml` has one job per kind of board, with the `quartus` label and `DE0-CV` or `DE2-115`, so each job goes to any free runner of that kind. The DE2-115 job writes the NOR FLASH of the board. A paused runner takes no job, and without a free runner the job waits in the queue.

From the start of the programming to the last program, the job holds the board lock file (`/tmp/de0cv-<host>.lock` or `/tmp/de2115-<host>.lock`), the same one every other user of the board takes. The lock does not move the job to another board: whoever is about to use a board by hand pauses its runner first.

---

Copyright 2026 Insper. Licensed under the [Apache License, Version 2.0](../../../LICENSE).
