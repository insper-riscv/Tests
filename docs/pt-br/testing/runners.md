# Onde cada job do CI roda

🌐 [Português](runners.md) · [English](../../en/testing/runners.md)

Os workflows do repositório usam runners hospedados pelo GitHub e runners próprios do laboratório, conforme o que cada job precisa.

## 1. Jobs por runner

| Workflow | Job | Runner | Contêiner |
| :--- | :--- | :--- | :--- |
| `sim.yml` | `Python: Unit-Test (host)`, `VHDL: Simulation (<arch>-<base>)`, `VHDL: Simulation (sdram-flash)`, `VHDL: Simulation (flash-slow)`, `VHDL: Simulation (update, <config>)`, `VHDL: Unit-Test`, `VHDL: Simulation (regression)` | `self-hosted` com o rótulo `sim` | `ghcr.io/insper-riscv/ci-elf:latest` |
| `sim.yml` | `VHDL: Simulation (stepper-motor)` | `ubuntu-26.04` | `ghcr.io/insper-riscv/ci-elf:latest` |
| `sim.yml` | `VHDL: Simulation (all)` (agregador) e `CI: Reuse` | `ubuntu-26.04` | nenhum |
| `lint.yml` | `Repository: Guides` | `ubuntu-26.04` | `ghcr.io/insper-riscv/ci-elf:latest` |
| `version-bump.yml` | `Repository: Version-Bump` | `ubuntu-26.04` | nenhum |
| `tree.yml` | `Repository: Tree` | `ubuntu-26.04` | nenhum |
| `sim-fpga.yml` | todos | como definido no próprio arquivo | como definido no próprio arquivo |
| `real.yml` | testes na placa | `self-hosted` com o rótulo `quartus` e, em cada job, `DE0-CV` ou `DE2-115` | como definido no próprio arquivo |

As simulações com GHDL e cocotb do runner `sim` não precisam de Quartus nem de placa.

## 2. Variável RUNNERS_SIM

A variável de repositório `RUNNERS_SIM` escolhe o runner dos jobs de simulação do `sim.yml`.

| Situação | Runner dos jobs de simulação |
| :--- | :--- |
| `RUNNERS_SIM` indefinida ou com qualquer valor diferente de `hosted` | `self-hosted` com o rótulo `sim` |
| `RUNNERS_SIM` igual a `hosted` | `ubuntu-26.04` |
| Pull request vindo de fork, qualquer valor de `RUNNERS_SIM` | `ubuntu-26.04` |

## 3. Runners das placas

O `real.yml` tem um job por tipo de placa, com os rótulos `quartus` e `DE0-CV` ou `DE2-115`, então cada job vai para qualquer runner livre daquele tipo. O job da DE2-115 grava a FLASH NOR da placa. Um runner pausado não recebe job, e sem runner livre o job espera na fila.

Do começo da gravação ao último programa, o job segura o arquivo de trava da placa (`/tmp/de0cv-<host>.lock` ou `/tmp/de2115-<host>.lock`), o mesmo que os demais usuários dela tomam. A trava não redireciona o job para outra placa: quem vai usar uma placa à mão pausa o runner dela antes.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
