# Mapa do repositório

🌐 [Português](repository-layout.md) · [English](../../en/testing/repository-layout.md)

Onde fica cada programa e ferramenta de teste, e o que é preciso para rodá-los. A configuração de plataforma vem do submódulo [Platform](https://github.com/insper-riscv/Platform).

## 1. Pré-requisitos

Os testes de hardware real exigem uma workstation com Quartus, Docker, `uv`, a placa no JTAG e um runner self-hosted do GitHub Actions; o GCC RISC-V vem da imagem `ci-elf` do repositório [Infra](https://github.com/insper-riscv/Infra). A simulação roda dentro das imagens `ci-elf` ou `dev_tools`, que trazem o GCC RISC-V com picolibc, o Spike, o GHDL e o `riscv-tools`.

## 2. Pastas

| Caminho | Conteúdo |
| :--- | :--- |
| `asm/`, `c/` | Os 132 testes comuns da suíte (91 em assembly, 41 em C), um `<name>/src.S` ou `<name>/src.c` por pasta |
| `c-stepper/` | Os programas `stepper-motor` e `stepper-uart`, exclusivos do GPIO de motor da plataforma `internal-mem` e executados com `config.stepper-motor.yaml` |
| `asm-hpm-reduced/` | O programa `hpm-reduced`, que espera o núcleo com 4 contadores de eventos de 40 bits e por isso fica fora do `asm/` (que roda no perfil completo); roda com `config.hpm-reduced.yaml` |
| `c-sdram/`, `asm-sdram/` | Programas em C e em assembly que usam a SDRAM e a memória de instruções atrás das caches (plataforma `de0-cv`), um `<name>/src.c` ou `<name>/src.S` por pasta |
| `asm-irq/` | Programas de interrupção e de falha de acesso ([interrupt-programs.md](interrupt-programs.md)) |
| `asm-plic/`, `asm-plic-de0-cv/` | Programas das interrupções externas pelo PLIC, na plataforma `modular` e na simulação da `de0-cv` |
| `FreeRTOS/` | Submódulo [FreeRTOS](https://github.com/insper-riscv/FreeRTOS): o porte, o núcleo do FreeRTOS e, em `tests/`, os programas que rodam na plataforma `modular` com `config.freertos.yaml` (`make freertos`) |
| `c-sdram-update/` | Os programas de atualização de programa da memória de instruções, `flash-update` (atualização completa da banca B) e `flash-update-interrupted` (cabeçalho da banca B não gravado, volta à banca A); cada um recebe pela UART a imagem de `uart_input.txt` e roda com `config.sdram-flash-update.yaml` (chip rápido) e `config.sdram-flash-update-slow.yaml` (chip lento) |
| `c-sdram-bank-b/` | O programa da banca B que os testes de atualização enviam (`update-new`), ligado a partir da banca B e empacotado como versão 2; `make flash-update-images` o reconstrói e escreve o `uart_input.txt` dos testes |
| `c-boot/`, `cxx-boot/`, `c-boot-seq/` | Os programas de boot por perfil: o estado que a BOOT deixa na `main` e a espera entre testes (`c-boot/`), o C++ sobre o `crt0` (`cxx-boot/`) e os programas que passam, falham e travam de propósito, para a sequência da placa (`c-boot-seq/`); rodam na simulação, na DE0-CV e na DE2-115 ([boot-per-profile.md](boot-per-profile.md)) |
| `programs/` | Os programas base em C, C++ e Rust ([base-programs.md](base-programs.md)) |
| `tools/programs/`, `tools/sim/` | `programs.py`, que simula e depura os programas base, `traced.py`, que os reconstrói pelo trace, e `variations.py`, que roda a suíte numa arquitetura de memórias, numa base e em cada variação Z |
| `tools/flash_update/` | `make_images.sh`, que constrói a imagem da banca B e a confere contra o `uart_input.txt` com `--check` |
| `tools/regression/` | `regression.py` e `plan.json`, que rodam todos os programas em cada plataforma, conferem o resultado no Spike e escrevem o relatório único (`make regression`, [README](../../../tools/regression/README.md)) |
| `tools/riscv_build/` | Configuração deste projeto para o `riscv-tools` (`config.yaml`, `config.fpga-sim.yaml`, `config.sdram-flash.yaml` e as variantes dela para a DE0-CV, `config.hpm-reduced.yaml` e `config.hpm-reduced-asm.yaml` para o núcleo de 4 contadores de 40 bits): estende o `config.platform-*.yaml` da plataforma, que `riscv-tools platform sync` gera a partir do submódulo [Platform](https://github.com/insper-riscv/Platform) (toolchain, mapa de memória, runtime, projeto do Quartus, simulação), e acrescenta só os caminhos dos testes |
| `tools/board/` | `board_run.py`, que roda os programas nas placas DE0-CV, DE0-Nano, DE10-Lite e DE2-115, e `board_update.py`, que conduz os programas de atualização da memória de instruções ([board-runner.md](board-runner.md)) |
| `tools/boot/` | `boot_profile.py`, que roda os programas de boot de cada perfil na simulação da plataforma modular e confere o tamanho, o ponto de espera e o `fence.i` da BOOT montada ([boot-per-profile.md](boot-per-profile.md)) |
| `tools/headers/` | `check_platform_headers.py`, que confere cada `include-<placa>/rv32_platform.h` com o `platform.yaml` da plataforma (`make check-headers`) |
| `tests/host/` | Testes unitários do harness de UART física, do runner de placa, da regressão e da conferência dos cabeçalhos, sem precisar da placa |
| `tests/python/` | Testes por entidade remanescentes no `tests.json`: sequências de instrução cruas, todas com `skip`, e `irq-programs`, que roda os programas de interrupção no núcleo ([documentação](../../../tests/python/README.md)) |
| `.github/workflows/` | `real.yml` (hardware real), `sim.yml` (simulação), `sim-fpga.yml` (simulação do topo de hardware), `tree.yml` (árvore do repositório, com `riscv-tools check-tree`), `lint.yml` (guias de Markdown e de Bash) e `version-bump.yml` (versão do projeto) |
| `docs/` | Referências de hardware e de testes em `docs/pt-br/bugs/` e `docs/pt-br/testing/`; a arquitetura de memória, o boot, o runtime e a programação da placa estão em `docs/` do repositório [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V) |

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
