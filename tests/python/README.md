# `tests/python`: testes de VHDL que precisam das memórias de simulação (cocotb e GHDL)

🌐 [Português](README.md) · [English](README.en.md)

## 1. Escopo

Os testes por entidade do núcleo (ALU, banco de registradores, controle, unidades de hazard e de forwarding, extensores, gerenciador de store, bubble mux, decodificador de instrução) foram para o [Core](https://github.com/insper-riscv/Core), os testes dos modelos de memória para o [Memory](https://github.com/insper-riscv/Memory) e o do gerador de clocks para o [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V), com o histórico. O que fica aqui precisa do topo de simulação da plataforma: os testes de instrução do núcleo inteiro (`unittests/instructions`), todos com `skip`, e os programas de interrupção (`unittests/irq`, entrada `irq-programs`), que rodam.

Os caminhos do `tests.json` são relativos à raiz deste repositório: `Insper-RISC-V/Core/...` para o núcleo, `Insper-RISC-V/Memory/...` para as memórias e `Insper-RISC-V/src/...` para o topo de simulação. Os testbenches são módulos cocotb que elaboram alguns `.vhd` por teste e dirigem as portas a partir do Python, sem o compilador, o linker nem o `config.yaml` do `riscv-tools`.

## 2. Estrutura

```text
tests/python/
├── runner.py        # carregador do catálogo e driver cocotb/GHDL
├── tests.json       # catálogo: nome -> {toplevel, sources, test_module, ...}
├── utils/           # auxiliares compartilhados pelos módulos de teste
├── unittests/
│   ├── entities/    # testes por entidade (vazia, foram para os repositórios de VHDL)
│   ├── instructions/# sequências de instrução montadas à mão
│   │   └── codes/   # as imagens que esses testes carregam
│   └── irq/         # os programas de asm-irq/ no núcleo com um modelo de CLINT
└── sim_build/       # gerada, uma pasta por teste
```

Os testes de interrupção estão descritos em [interrupt-programs.md](../../docs/pt-br/testing/interrupt-programs.md).

## 3. Execução

```bash
uv run python tests/python/runner.py             # toda entrada do tests.json que não tem skip
uv run python tests/python/runner.py irq-programs  # uma entrada, pela chave do tests.json
```

A variável `SIM` escolhe o simulador, `ghdl` por padrão. O comando é o mesmo que o `.github/workflows/sim.yml` roda no CI.

## 4. O Catálogo

Cada entrada do `tests.json` é o nome de um teste, usado como argumento da linha de comando, com os campos abaixo.

| Campo | Significado |
| :--- | :--- |
| `toplevel` | Entidade VHDL a elaborar, em minúsculas |
| `sources` | Todo `.vhd` de que a entidade precisa, relativo à raiz deste repositório |
| `test_module` | Caminho Python do arquivo de teste, por exemplo `tests.python.unittests.irq.programs` |
| `parameters` | Opcional, os generics VHDL a passar |
| `skip` e `skip_reason` | Opcionais, fora da varredura completa com o motivo impresso, e ainda executados quando chamados pelo nome |

O `runner.py` deriva o grupo de saída (`entities`, `instructions` ou `misc`) do `test_module` e dá esse nome à subpasta de `sim_build/`.

## 5. Escrever um Teste

1. Criar o módulo de teste em `tests/python/unittests/`, por exemplo:

   ```python
   import cocotb
   from cocotb.triggers import Timer


   @cocotb.test()
   async def test_basic(dut):
       dut.my_input.value = 1
       await Timer(1, units="ns")
       assert int(dut.my_output.value) == 1
   ```

   Um `assert` simples marca o teste como falho no cocotb 2.0.

2. Acrescentar a entrada ao `tests.json`:

   ```json
   "MyEntity": {
       "toplevel": "myentity",
       "sources": ["Insper-RISC-V/Core/src/MyEntity.vhd"],
       "test_module": "tests.python.unittests.entities.MyEntity"
   }
   ```

3. Rodar só ele com `uv run python tests/python/runner.py MyEntity`.

## 6. Os Testes `instructions`

Os dez testes do grupo `instructions` (`one`, `two`, `three`, `four`, `five`, `six`, `MUL`, `FWD`, `LOAD_USE` e `MEXT`) supõem que o código começa a executar no endereço `0` sem atraso de boot, o que não é como o núcleo sai do reset. Eles levam `"skip": true`, e [per-entity-tests-ci-breakage.md](../../docs/pt-br/bugs/per-entity-tests-ci-breakage.md) lista as condições para habilitá-los de novo.

## 7. Formas de Onda

Cada execução grava `waves.ghw` em `sim_build/<grupo>/<nome>/`, e o GTKWave o abre:

```bash
gtkwave tests/python/sim_build/instructions/one/waves.ghw
```

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../LICENSE).
