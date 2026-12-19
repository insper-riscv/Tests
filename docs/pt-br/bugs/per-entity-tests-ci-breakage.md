# Testes por entidade (`tests/python/`)

🌐 [Português](per-entity-tests-ci-breakage.md) · [English](../../en/bugs/per-entity-tests-ci-breakage.md)

Este documento descreve a suíte cocotb de `tests/python/` e as condições para que o grupo `instructions` volte a rodar.

## 1. A suíte

A suíte roda com `uv run python tests/python/runner.py`, separada da suíte do `riscv-tools` (`asm` e `c`). Cada entrada de `tests/python/tests.json` elabora o topo VHDL que declara, sem passar pelo compilador, pelo linker nem pelo `config.yaml` do `riscv-tools`. Os testes de blocos isolados (ALU, banco de registradores, memórias) ficam no repositório de cada bloco.

| Entradas | Conteúdo | Na varredura completa |
| :--- | :--- | :--- |
| `irq-programs` | Os programas de `asm-irq/` no core, com um modelo de CLINT | roda |
| `one`, `two`, `three`, `four`, `five`, `six`, `MUL`, `FWD`, `LOAD_USE` e `MEXT` | Sequências cruas de instruções no topo de simulação da `internal-mem` | puladas |

## 2. Entradas com `skip`

Uma entrada com `"skip": true` e um `"skip_reason"` fica fora da varredura completa; o runner imprime o motivo e segue. Chamada pelo nome (`uv run python tests/python/runner.py one`), a mesma entrada roda, o que permite ver o erro atual sem editar o `tests.json`.

## 3. Por que o grupo `instructions` está pulado

O topo de simulação instancia duas memórias de instrução, uma para a BOOT_MEMORY (generic `boot_memory_file`) e outra para a memória de instruções (generic `instr_file`). As dez entradas do grupo só passam `INSTR_FILE`. A BOOT_MEMORY usa então o valor padrão da entidade, `default.hex`, que não existe, e a elaboração falha antes de qualquer teste.

Passar `boot_memory_file` faria a elaboração passar, mas os testes seguiriam errados.

| Suposição dos testes | O que o hardware faz |
| :--- | :--- |
| O reset executa o conteúdo de `instr_file` a partir do endereço 0 | O reset entra pela BOOT_MEMORY, e a memória de instruções começa em `0x1000` |
| O PC da instrução $n$ é $4n$, sem bolhas | O salto da BOOT_MEMORY desloca o PC e acrescenta bolhas |
| O topo tem a porta `CLK` | A porta de clock do topo é `i_clk` |

## 4. Condições para reativar um teste do grupo

Cada um dos dez testes precisa de três itens.

1. Uma imagem real em `boot_memory_file`, ou um stub mínimo que só salta para `0x1000`.
2. O `.hex` do teste gerado de novo, posicionado a partir da base da memória de instruções.
3. O módulo Python reescrito com os nomes de portas e sinais atuais e com as contas de PC e de ciclos incluindo o atraso do boot.

A arquitetura de memória e o boot estão descritos na [documentação de memória do Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/memoria.md).

## 5. Falha de teste no cocotb 2

No cocotb 2, qualquer exceção levantada dentro do teste o marca como FAIL, e a classe `TestFailure` de `cocotb.result` não existe. Os testes falham com `AssertionError`:

```python
raise AssertionError("mensagem")
```

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
