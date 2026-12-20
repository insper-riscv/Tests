# Documentação

🌐 [Português](README.md) · [English](../en/README.md)

## 1. Uso dos testes

| Documento | Conteúdo |
| :--- | :--- |
| [Mapa do repositório](testing/repository-layout.md) | O que há em cada pasta e os pré-requisitos |
| [Programas base](testing/base-programs.md) | O mesmo produto de matrizes em C, C++ e Rust, na simulação e depurado no Spike |
| [Comandos por grupo](testing/program-groups.md) | Como rodar UART, motor de passo, contadores, SDRAM e PLIC |
| [Configurações e testes novos](../../tools/riscv_build/README.md) | Os arquivos de configuração e como escrever um teste |
| [Testes em VHDL](../../tests/python/README.md) | Testes cocotb que precisam do topo de simulação |
| [Regressão](../../tools/regression/README.md) | Execução completa conferida com o Spike |
| [Níveis de teste](testing/test-levels.md) | O que cada nível de verificação do VHDL pega |
| [Jobs do CI](testing/runners.md) | Em que máquina cada job roda |

## 2. Programas e placas

| Documento | Conteúdo |
| :--- | :--- |
| [Runner das placas](testing/board-runner.md) | Execução dos programas em cada placa e o relatório |
| [Resultados nas placas](testing/board-results.md) | Veredito dos programas nas placas e as condições de cada medida |
| [Boot por perfil](testing/boot-per-profile.md) | Programas que conferem o boot de cada perfil do núcleo |
| [Interrupções](testing/interrupt-programs.md) | Programas de interrupção e de falha de acesso |

## 3. Diagnóstico

| Documento | Conteúdo |
| :--- | :--- |
| [Lock do PLL](bugs/pll-lock-loss.md) | A placa responde no JTAG, mas o circuito não |
| [Dados pequenos](bugs/small-data-section.md) | Globais pequenos e o registrador `gp` |
| [Inicialização de `.data`](bugs/data-harvard.md) | Como os dados chegam à memória de dados antes do `main` |
| [Testes por entidade](bugs/per-entity-tests-ci-breakage.md) | O grupo de testes de instrução marcado com `skip` |

## 4. Plataforma

Estes documentos ficam no repositório Insper-RISC-V.

| Documento | Conteúdo |
| :--- | :--- |
| [Placa](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/guide/placa.md) | Como compilar e programar a placa |
| [Memória](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/memoria.md) | Mapa e arquitetura de memória |
| [Runtime](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/runtime.md) | Runtime C, saída padrão e Spike |
| [Boot](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/boot.md) | Estado do núcleo até o `main` |
| [Atualização de programa](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/atualizacao-de-programa.md) | Reescrita da memória de instruções por JTAG |
| [Simulação](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/guide/simulacao.md) | Topo de hardware com as memórias do Quartus |
| [Motor de passo](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/stepper-motor.md) | Ligação do motor e programa de teste |
| [riscv-tools](https://github.com/insper-riscv/Tools/blob/main/README.md) | Referência de cada subcomando |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../LICENSE).
