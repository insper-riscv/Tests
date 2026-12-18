# Comandos por grupo de programas

🌐 [Português](program-groups.md) · [English](../../en/testing/program-groups.md)

Como rodar cada grupo de programas, a partir da raiz do repositório e com os submódulos inicializados. As pastas estão no [mapa do repositório](repository-layout.md).

## 1. Suíte comum

Os testes do host e o harness da UART importam o `riscv-tools`, que o ambiente `uv` deste repositório não instala. No host eles rodam com o ambiente de um clone do [Tools](https://github.com/insper-riscv/Tools) ao lado (`--project ../Tools`), e nas imagens `ci-*` e `dev_tools`, com `/opt/riscv-tools/riscv-tools/bin/python`.

```bash
riscv-tools --config tools/riscv_build/config.yaml generate-header
riscv-tools --config tools/riscv_build/config.yaml compile --emit mif   # hardware real
riscv-tools --config tools/riscv_build/config.yaml compile --emit hex   # simulação
uv run --project ../Tools python -m unittest discover -s tests/host -v   # harness UART, sem placa
riscv-tools --config tools/riscv_build/config.yaml sim --exclude trap-misaligned-ldst   # inclui os quatro testes UART

# hardware real: uma síntese, UART física dedicada, depois tohost/JTAG
riscv-tools --config tools/riscv_build/config.yaml program build/real/uart-echo.mif
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --skip-program
riscv-tools --config tools/riscv_build/config.yaml run \
  --exclude uart-echo,uart-tx,uart-errors,uart-stdio --skip-reconfigure
riscv-tools --root Insper-RISC-V check-memory-map --platform src/simulation/internal-mem/platform.yaml   # mapa de memória (na plataforma)
```

## 2. UART

Os programas `uart-tx`, `uart-echo`, `uart-errors` e `uart-stdio` rodam na simulação da plataforma `internal-mem` e na placa, porque usam os pinos seriais do topo de hardware. `uart-stdio` integra o `printf` e o `scanf` da picolibc com as filas TX/RX. Na simulação da plataforma `de0-cv`, cujo topo só tem a UART sobre JTAG, eles ficam de fora com `--exclude uart-echo,uart-tx,uart-errors,uart-stdio`.

## 3. Motor de passo

Os programas `stepper-motor` e `stepper-uart` usam o driver C `rv32_gpio` sobre o GPIO de quatro bits da plataforma `internal-mem` e rodam com `config.stepper-motor.yaml`. O primeiro executa automaticamente 1024 meios passos em cada sentido. O segundo espera `d` ou `e` com `scanf`, executa 1024 meios passos no sentido escolhido e responde pela UART com `printf`. A simulação injeta um comando no RX e confere a resposta no TX e a sequência nos pinos. A ligação do JP2 ao ULN2003 está em [stepper-motor.md](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/stepper-motor.md).

## 4. Contadores de eventos

Os programas `hpm-*` cobrem os 29 índices do Zihpm. Em `asm/`, `hpm-full` espera o perfil completo (29 contadores de 64 bits), e `hpm-sweep`, `hpm-fused-high` e `hpm-inhibit-select` se ajustam ao perfil do núcleo. O `hpm-reduced` espera 4 contadores de 40 bits e roda em outra configuração:

```bash
riscv-tools --config tools/riscv_build/config.hpm-reduced.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.hpm-reduced.yaml sim
riscv-tools --config tools/riscv_build/config.hpm-reduced-asm.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.hpm-reduced-asm.yaml sim --only hpm-sweep,hpm-fused-high,hpm-inhibit-select
```

## 5. SDRAM e memória de instruções na simulação

A simulação da `de0-cv` (`config.sdram-flash.yaml`) roda todos os programas de `c-sdram/` e `asm-sdram/`, inclusive `flash-const` e `cpi-kernels`, que precisam da memória de instruções atrás das caches. Só o `hex-id` fica de fora, porque as pausas dele são feitas para uma pessoa olhar o display na placa; o programa `display` cobre a escrita e a leitura do registrador na simulação.

## 6. Plataforma modular

A plataforma `modular` do submódulo roda os programas de `c/` e `asm/` em qualquer combinação de memória de instruções e de dados, internas ou externas, com e sem cache de instruções e de dados, escolhida na linha de comando, sem alterar arquivo versionado. O `include-modular/` guarda o cabeçalho com o mapa dela. O exemplo roda a arquitetura C (memória de instruções externa atrás da cache, memória de dados interna). As plataformas `fpga-*` das dez plataformas do submódulo usam o cabeçalho de `include-fpga-integrated/`, `include-fpga-external-instruction/` ou `include-fpga-sdram/`, conforme o mapa da memória de dados, e as `test-*` usam o de `include-modular/`.

```bash
ulimit -s unlimited
riscv-tools --profile rv32im_zicclsm_zicntr_zihpm_zifencei --memory instr=ext,data=int,icache=on,dcache=off \
  platform sync --prefix Insper-RISC-V --source Insper-RISC-V/src/simulation/modular/config.yaml \
  --output tools/riscv_build/config.generated.yaml
printf 'extends: config.generated.yaml\npaths: {include_dir: tools/riscv_build/include-modular, build_dir: build, c_dir: c, asm_dir: asm}\n' \
  > tools/riscv_build/config.variation.yaml
riscv-tools --config tools/riscv_build/config.variation.yaml generate-header
riscv-tools --config tools/riscv_build/config.variation.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.variation.yaml sim --exclude uart-echo,uart-tx,uart-errors,uart-stdio
```

## 7. Interrupções externas pelo PLIC

Os programas de `asm-plic/` provam as interrupções externas de ponta a ponta na plataforma `modular`, que tem o temporizador, as duas GPIO, as duas UART e o PLIC. Para cada fonte, o programa habilita a causa no periférico e no PLIC, provoca o evento, entra no handler, faz claim, trata, completa e confere o identificador e o status registrados: `plic-timer` (estouro), `plic-switches` e `plic-keys` (borda de subida, de descida, nível alto e nível baixo, e um pino fora da máscara), `plic-uart` (transmissor vazio, byte recebido com o TX ligado ao RX pelo testbench, erro) e `plic-uart-jtag` (os mesmos três, com o hospedeiro JTAG simulado pelo testbench e comandado pelo programa por `fromhost`). `plic-priority` confere com duas fontes a prioridade, o desempate pelo menor identificador, o limiar e a prioridade zero. A plataforma `de0-cv` simulada tem o chip de memória de instruções, e `asm-plic-de0-cv/plic-flash` confere a conclusão e a recusa de um comando e a causa de transmissor vazio da UART sobre JTAG.

```bash
ulimit -s unlimited
riscv-tools --profile rv32im_zicclsm_zicsr --memory instr=ext,data=int,icache=on,dcache=off \
  platform sync --prefix Insper-RISC-V --source Insper-RISC-V/src/simulation/modular/config.yaml \
  --output tools/riscv_build/config.generated-plic.yaml
riscv-tools --config tools/riscv_build/config.plic.yaml generate-header
riscv-tools --config tools/riscv_build/config.plic.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.plic.yaml sim
riscv-tools --config tools/riscv_build/config.plic-de0-cv.yaml compile --emit hex
riscv-tools --config tools/riscv_build/config.plic-de0-cv.yaml sim
```

O mapa dos programas está em `include-plic/` (modular) e `include-plic-de0-cv/`, e as macros comuns em `include-plic/rv32_plic_macros.h`. Com `SIM_TRACE_IRQ=1` na frente do comando de simulação, o testbench registra cada mudança das linhas do PLIC e do `MEIP`. Os mesmos programas rodam na placa com o `fpga-*` que tiver as fontes, depois de `generate-header` e `compile`.

## 8. FreeRTOS

Os programas de `FreeRTOS/tests/` rodam na plataforma `modular`, que tem o CLINT, o bloco que conta o tempo e gera a interrupção periódica do escalonador. Cada um é ligado ao núcleo do FreeRTOS, ao porte RV32 e ao `FreeRTOSConfig.h` do submódulo `FreeRTOS`, e encerra com código 0 quando passa. O comando roda na imagem, a partir da raiz do repositório.

```bash
make freertos
```

A preparação regrava, para o perfil `rv32im_zicsr`, arquivos do mapa de memória no submódulo `Insper-RISC-V`. O comando `git -C Insper-RISC-V checkout .` os restaura.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../../LICENSE).
