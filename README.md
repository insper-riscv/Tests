# Testes

🌐 [Português](README.md) · [English](README.en.md)

Suíte de testes do núcleo RISC-V `RV32` do [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V), sobre as plataformas do [Platform](https://github.com/insper-riscv/Platform): programas em C e assembly para simulação e placas FPGA.

Cada programa confere o próprio resultado e informa se passou. O pacote [`riscv-tools`](https://github.com/insper-riscv/Tools) compila, simula e executa os programas.

## 1. O que há aqui

### 1.1. Programas de teste

| Pasta | O que testa |
| :--- | :--- |
| `asm/`, `c/` | Instruções, extensões e biblioteca C; é a suíte comum |
| `asm-sdram/`, `c-sdram/` | SDRAM e memória de instruções atrás das caches |
| `asm-irq/`, `asm-plic/`, `asm-plic-de0-cv/` | Interrupções, falhas de acesso e o controlador de interrupções externas (PLIC) |
| `c-boot/`, `cxx-boot/`, `c-boot-seq/` | Inicialização de cada perfil do núcleo e a sequência de testes na placa |
| `c-sdram-update/`, `c-sdram-bank-b/` | Atualização pela UART do programa gravado na memória de instruções |
| `c-stepper/` | Motor de passo ligado aos pinos de uso geral |
| `asm-hpm-reduced/` | Núcleo com menos contadores de eventos |
| `programs/` | Programas em C, C++ e Rust: o mesmo produto de matrizes sem sistema operacional e em threads, Zbc e Zbk* e leitura de arquivo por semihosting ([programas base](docs/pt-br/testing/base-programs.md)) |
| `FreeRTOS/tests/` | Sistema operacional de tempo real [FreeRTOS](https://github.com/insper-riscv/FreeRTOS), como submódulo, com um programa de duas tarefas trocadas pela interrupção do temporizador |

### 1.2. Ferramentas

| Pasta | Para que serve |
| :--- | :--- |
| `tools/riscv_build/` | Configurações do `riscv-tools`, uma por plataforma e grupo de programas |
| `tools/board/` | Roda os programas nas placas |
| `tools/regression/` | Roda a regressão completa e compara com o simulador de referência Spike |
| `tools/programs/`, `tools/sim/` | Simulam, depuram e reconstroem pelo trace os programas base e rodam a matriz de extensões Z |
| `tools/boot/`, `tools/headers/`, `tools/flash_update/` | Conferem o boot e os cabeçalhos e montam a imagem de atualização |
| `tests/host/`, `tests/python/` | Testes das ferramentas no computador e testes em VHDL |

## 2. Como rodar

A simulação precisa só do Docker. A imagem `dev_tools` traz o compilador, o simulador e o `riscv-tools`.

```bash
git clone --recurse-submodules https://github.com/insper-riscv/Tests.git
cd Tests
docker run --rm -it --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/w" -w /w \
  ghcr.io/insper-riscv/dev_tools:latest bash
```

Dentro do contêiner:

```bash
riscv-tools --config tools/riscv_build/config.yaml generate-header
riscv-tools --config tools/riscv_build/config.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.yaml sim --exclude trap-misaligned-ldst
/opt/riscv-tools/riscv-tools/bin/python -m unittest discover -s tests/host
```

O programa excluído espera um núcleo sem acesso desalinhado em hardware (extensão Zicclsm).

Para rodar numa placa são necessários o Quartus e a placa ligada por JTAG; veja o [runner das placas](docs/pt-br/testing/board-runner.md).

## 3. Por onde começar

| Quero ... | Leia ... |
| :--- | :--- |
| Saber o que há em cada pasta | [Mapa do repositório](docs/pt-br/testing/repository-layout.md) |
| Rodar um grupo específico de programas | [Comandos por grupo](docs/pt-br/testing/program-groups.md) |
| Escrever um teste novo | [Configurações e testes novos](tools/riscv_build/README.md) |
| Ver todos os documentos | [Índice da documentação](docs/pt-br/README.md) |
| Contribuir | [Guia de contribuição](CONTRIBUTING.md) |

## 4. Autores e licença

Veja os [autores](AUTHORS.md), os [dados de citação](CITATION.cff) e a [licença Apache 2.0](LICENSE).

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
