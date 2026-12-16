# Pipeline de testes RISC-V

🌐 [Português](README.md) · [English](README.en.md)

Compila programas de teste bare-metal (C em `c/` e `c-sdram/`, assembly em `asm/`, `asm-sdram/` e `asm-hpm-reduced/`), roda de duas formas e reporta PASS ou FAIL.

- **real**: todos os testes, numa FPGA de verdade por JTAG.
- **sim**: todos os testes, numa simulação GHDL/cocotb, sem hardware; a memória de dados de um teste do tipo `memory` é reconstruída a partir das escritas no barramento que a simulação observa e comparada com o `golden.json`, a mesma conferência que a suíte real faz a partir de um dump por JTAG.

As duas são dirigidas pelo [`riscv-tools`](https://github.com/insper-riscv/Tools), que as imagens `ci-*` e `dev_tools` da [Infra](https://github.com/insper-riscv/Infra) trazem; este repositório não guarda cópia dele. Esta pasta guarda só o que é específico dos testes: os arquivos `config*.yaml`, que estendem a configuração de plataforma que o `riscv-tools platform sync` gera a partir do submódulo [Insper-RISC-V](https://github.com/insper-riscv/Insper-RISC-V) (toolchain, mapa de memória, runtime, projeto do Quartus e topo de simulação), e o `uart_hardware_test.py`, o harness de host da UART física. O restante (compilar, programar e ler por JTAG, comparar a memória de dados com o golden, rodar a simulação) é código do `riscv-tools`, corrigido e estendido num lugar só.

## 1. Configurações

| Arquivo | Plataforma e programas |
| :--- | :--- |
| `config.yaml` | Plataforma `internal-mem` (memória de instruções e memória de dados dentro da FPGA, topo `core_fpga_test`): os programas de `asm/` e `c/` |
| `config.fpga-sim.yaml` | A mesma plataforma simulada com os modelos de memória do Quartus (`sim-fpga.yml`) |
| `config.stepper-motor.yaml`, `config.stepper-motor-fpga-sim.yaml` | Os programas `stepper-motor` e `stepper-uart` de `c-stepper/`, no topo de simulação genérico e no topo de hardware, respectivamente |
| `config.sdram-flash-regression.yaml` | Plataforma `de0-cv` (BOOT_MEMORY no núcleo, memória de instruções e SDRAM atrás das caches): os programas de `asm/` e `c/`, com os mesmos resultados da `internal-mem` |
| `config.sdram-flash.yaml` | Plataforma `de0-cv`: os programas de `asm-sdram/` e `c-sdram/`, que usam a SDRAM e a memória de instruções |
| `config.sdram-flash-lat*.yaml`, `config.sdram-flash-regression-lat*.yaml`, `config.sdram-flash-slow.yaml` | As duas anteriores com outras latências de memória de instruções, para a simulação |
| `config.hpm-reduced.yaml`, `config.hpm-reduced-asm.yaml` | Simulação da `internal-mem` com 4 contadores de eventos de 40 bits, para `asm-hpm-reduced/` |
| `config.boot-de0-cv.yaml`, `config.boot-de2-115.yaml` | Os programas de boot (`c-boot/`) nas plataformas `de0-cv` e `de2-115` |
| `config.boot-seq-de0-cv.yaml`, `config.boot-seq-de2-115.yaml` | Os programas que passam, falham e travam de propósito (`c-boot-seq/`), rodados um de cada vez pelos estágios `boot-seq` do `tools/board/board_run.py` |
| `config.sdram-flash-irq.yaml` | Plataforma `de0-cv`: os programas de `asm-irq/` |
| `config.sdram-flash-update.yaml`, `config.sdram-flash-update-slow.yaml`, `config.sdram-flash-bank-b.yaml` | Os programas de atualização da memória de instruções (`c-sdram-update/`), com o chip rápido e o lento, e o programa da banca B (`c-sdram-bank-b/`) |
| `config.sdram-flash-hpm-reduced.yaml` | O `hpm-reduced` na placa, com o bitstream de 4 contadores |
| `config.freertos.yaml` | Plataforma `modular`: os programas de `FreeRTOS/tests/`, ligados ao núcleo do FreeRTOS e ao porte (`make freertos`) |
| `config.plic.yaml`, `config.plic-de0-cv.yaml` | Os programas de `asm-plic/` (plataforma `modular`) e de `asm-plic-de0-cv/` (simulação da `de0-cv`) |
| `config.nano-*.yaml`, `config.lite-*.yaml`, `config.de2-115*.yaml` | Os programas de cada etapa das placas DE0-Nano, DE10-Lite e DE2-115 ([board-runner.md](../../docs/pt-br/testing/board-runner.md)) |
| `config.platform-*.yaml` | Gerados pelo `riscv-tools platform sync`; nunca editados à mão |

## 2. Escrever um Teste

Criar uma pasta com o nome do que o teste faz, em `c/` (fonte `.c`) ou `asm/` (fonte `.S`), contendo um `src.c` ou `src.S`:

```text
c/
└── my-test/
    └── src.c
```

Dois comentários de cabeçalho opcionais o configuram:

```c
// RV32_EXT: M          // extensões ACRESCENTADAS à base rv32i implícita.
// RV32_EXT: M,A        // a ordem não importa: esta e "A,M" viram rv32ima.
// RV32_TEST_KIND: unit          // padrão. Conferido só por `tohost` (PASS ou FAIL).
                                  // Compila para hardware real e para sim.
// RV32_TEST_KIND: memory        // tohost mais um dump completo da memória de dados comparado com
                                  // c/my-test/golden.json. Verificado em hardware real
                                  // (dump por JTAG) e em sim (escritas vistas no barramento).
#include "rv32_test.h"

int main(void) {
    // ... RV32_PASS() ou RV32_FAIL() ao terminar ...
}
```

O `rv32_test.h` é **gerado** e não versionado (veja o `.gitignore`); o `riscv-tools generate-header` o escreve a partir do `memory.tohost_addr` do `config.yaml` (seção 3). Ele é regenerado depois de mudar esse endereço e nunca editado à mão.

Um teste `memory` precisa de um `golden.json` ao lado do `src.c` ou `src.S`, com endereço em bytes (texto hexadecimal) e valor esperado (0 a 255). O `riscv-tools compile` falha logo se ele faltar. A referência completa está em [`docs/pt-br/creating-a-c-test.md`](https://github.com/insper-riscv/Tools/blob/main/docs/pt-br/creating-a-c-test.md) do repositório Tools.

## 3. Execução Local

Tudo roda na imagem `dev_tools` da Infra, que traz o GCC RISC-V com picolibc, o Spike, o GHDL, o `uv` e o `riscv-tools`; só os passos de placa precisam do Quartus no host. A partir da raiz do repositório, com os submódulos inicializados (`git submodule update --init --recursive`):

```bash
docker run --rm -v "$PWD:/w" -w /w ghcr.io/insper-riscv/dev_tools:latest bash -c '
  uv sync
  riscv-tools --config tools/riscv_build/config.yaml generate-header   # uma vez, ou ao mudar tohost_addr
  riscv-tools --config tools/riscv_build/config.yaml compile --emit hex
  riscv-tools --config tools/riscv_build/config.yaml sim'
```

No host, com o Quartus e uma placa no JTAG (a compilação continua na imagem):

```bash
riscv-tools --config tools/riscv_build/config.sdram-flash-regression.yaml generate-header
riscv-tools --config tools/riscv_build/config.sdram-flash-regression.yaml compile --emit mif
riscv-tools --config tools/riscv_build/config.sdram-flash-regression.yaml run \
  --exclude uart-echo,uart-tx,uart-errors,uart-stdio --skip-reconfigure   # a placa já tem o bitstream
```

O `compile` percorre toda pasta `<name>/src.c` ou `<name>/src.S` das pastas de programa da configuração e escreve `build*/{real,sim}/manifest.json`; `--emit mif` e `--emit hex` compilam todos os testes, qualquer que seja o tipo, e anexam o `golden.json` de um teste `memory` à entrada do manifesto, que `run` e `sim` consomem. Os testes unitários de VHDL por entidade estão em [tests/python/README.md](../../tests/python/README.md).

A execução na placa parte do que a SDRAM tiver, porque o host zera entre os programas só as palavras do protocolo `tohost` e `fromhost`. Um programa que lê uma palavra da memória de dados antes de escrevê-la zera essa palavra primeiro.

## 4. Verificação Integrada da UART no Hardware

O harness importa o `riscv-tools`, e os comandos abaixo, a partir da raiz do repositório, usam o ambiente de um clone do [Tools](https://github.com/insper-riscv/Tools) ao lado. O fluxo normal do `riscv-tools run`, só com JTAG e tohost, não valida os testes de UART sozinho: `uart-echo`, `uart-errors` e `uart-stdio` precisam de tráfego serial externo, e `uart-tx` pode reportar PASS no tohost sem provar que os bytes esperados chegaram ao pino físico. Depois de compilar o Quartus com `build/real/uart-echo.mif`, fechar o `picocom`, ligar a UART da Pico ou do Debug Probe e rodar:

```bash
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --port /dev/ttyACM0
```

Por padrão o harness valida os quatro programas. Como guarda de consistência, confere que `quartus/init.mif` é idêntico byte a byte ao `uart-echo.mif` compilado e que o `.sof` é mais novo. Em seguida:

1. abre a porta serial em 115200 8N1 bruto e reprograma o `.sof` existente;
2. envia `RX test\r\n`, exige o eco exato de nove bytes e `TOHOST=1`;
3. troca as duas cópias da memória de instruções por `uart-tx.mif` por JTAG, reinicia pela boot memory e exige a saída exata `Hello, world!\r\n` e `TOHOST=1`;
4. carrega `uart-errors.mif`, enche o caminho de TX com os 17 bytes aceitos `A` a `Q` (um no transmissor físico e 16 na FIFO), rejeita um `X` a mais e exige o fluxo aceito exato seguido do prompt `R`; o firmware confere `TX_LEVEL`, `TX_DROPPED` e a limpeza por W1C;
5. envia 17 bytes (`00` a `10`) sem deixar o firmware consumir o RX e exige `O`; o firmware prova que a FIFO de RX de 16 bytes manteve `00` a `0f` em ordem, descartou só `10`, reportou `RX_OVERRUN` e o limpou por W1C;
6. envia uma rajada bruta de 32 bytes (`00` a `1f`) e exige o eco exato, o marcador final `P`, nenhuma flag de erro nova e `TOHOST=1`;
7. carrega `uart-stdio.mif`, espera o `READY` do `printf`, envia a linha `UART 42` lida pelo `scanf` e exige `Hello, UART! value=42` e `TOHOST=1`.

O eco gravado no bitstream roda primeiro porque deixa a CPU parada na boot memory, onde trocar a memória de instruções para os testes seguintes é seguro; reprogramar antes torna a sequência repetível a cada chamada. A seleção individual serve para diagnóstico:

```bash
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --test uart-echo
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --test uart-tx
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --test uart-errors
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py --test uart-stdio
```

Toda seleção ainda faz o bootstrap do eco antes de trocar a memória de instruções, e `all` é o padrão e reporta cada conferência explicitamente.

Para exercitar dados de eco arbitrários mantendo o comprimento fixo do firmware:

```bash
uv run --project ../Tools python tools/riscv_build/uart_hardware_test.py \
  --payload-hex "00 55 aa 0d 0a 7f 80 fe ff"
```

O `--skip-program` serve só para depurar logo depois de programar a FPGA à mão, antes de qualquer byte chegar ao `uart-echo`; não serve depois de o firmware já ter escrito PASS. O workflow de hardware real o usa só porque o passo imediatamente anterior acabou de compilar e programar a base `uart-echo`.

O enquadramento serial, a conferência de bytes exatos, o tratamento de timeout, as guardas de artefato e a ordem do reinício por JTAG têm testes só de host, sem placa:

```bash
uv run --project ../Tools python -m unittest discover -s tests/host -v
```

## 5. Verificação do Motor de Passo no Hardware

Os programas `stepper-motor` e `stepper-uart` acionam um 28BYJ-48 por um ULN2003 a partir do GPIO de quatro bits em `RV32_MOTOR_BASE`. O `stepper-motor` confere primeiro os oito estados de meio passo, executa 1024 meios passos temporizados em cada sentido e zera a saída. O `stepper-uart` imprime `READY`, bloqueia no `scanf` até receber `d` ou `e`, executa 1024 meios passos temporizados nesse sentido, zera a saída e imprime `CONCLUIDO`. A simulação envia `e`, exige `READY\nESQUERDA\n` no TX e observa a sequência de meios passos inversa nos mesmos quatro pinos do topo.

Para compilar e programar só esta imagem:

```bash
riscv-tools --config tools/riscv_build/config.stepper-motor.yaml generate-header
riscv-tools --config tools/riscv_build/config.stepper-motor.yaml compile --emit mif
riscv-tools --config tools/riscv_build/config.stepper-motor.yaml program build-stepper/real/stepper-motor.mif
# Ou programar a imagem interativa controlada pela UART:
riscv-tools --config tools/riscv_build/config.stepper-motor.yaml program build-stepper/real/stepper-uart.mif
```

A pinagem do JP2, a alimentação do ULN2003, o mapa de registradores e as notas de diagnóstico estão no [`stepper-motor.md`](https://github.com/insper-riscv/Insper-RISC-V/blob/main/docs/pt-br/platform/stepper-motor.md) da plataforma.

## 6. CI

Cada suíte tem o próprio arquivo de workflow.

- [`.github/workflows/sim.yml`](../../.github/workflows/sim.yml): roda em todo PR e no push na `main`, dentro da imagem `ci-elf`, sem licença; os runners de cada job estão em [runners.md](../../docs/pt-br/testing/runners.md). Também dispara à mão em **Actions → sim tests → Run workflow**. O topo genérico instancia a UART, então `uart-tx`, `uart-echo`, `uart-errors` e `uart-stdio` rodam na suíte normal ao lado dos outros programas. O cocotb decodifica a saída serial 8N1, exige exatamente `Hello, world!\r\n` do `uart-tx`, injeta `RX test\r\n` no `uart-echo` e exige os mesmos bytes de volta, e valida com o `uart-errors` as flags de erro, o comportamento do W1C e o protocolo da rajada de 32 bytes. O workflow roda também os testes unitários de host do harness da UART física.
- [`.github/workflows/real.yml`](../../.github/workflows/real.yml): só na `main`, ou sob demanda em **Actions → real tests (FPGA) → Run workflow**. Tem um job por tipo de placa, cada um num runner self-hosted com Quartus e aquela placa ligada: o job da DE0-CV roda os estágios `regression`, `sdram`, `irq`, `boot` e `boot-seq`, e o da DE2-115 os estágios `de2-115`, `boot-de2-115` e `boot-seq-de2-115`. Cada um compila os programas e o bitstream, e depois o runner de placa (`tools/board/board_run.py`) segura o lock da placa enquanto a programa e roda os estágios. Na DE0-CV os testes de UART física rodam em seguida quando o runner tem um adaptador serial; sem ele a execução mostra um aviso de que a UART não foi testada.
- [`.github/workflows/sim-fpga.yml`](../../.github/workflows/sim-fpga.yml): roda o manifesto completo, com os programas de UART, contra o topo de hardware real e os modelos de memória do Quartus no runner self-hosted.

As formas manuais de `real` e `sim-fpga` testam a versão do Insper-RISC-V (e dos repositórios dentro dele) que este repositório fixa como submódulo. Todas baixam os submódulos recursivamente e configuram o `uv` como o desenvolvimento local da seção 3. A certificação ACT4 está em [`insper-riscv/Certification`](https://github.com/insper-riscv/Certification).

## 7. Runner de Hardware Real

O `real.yml` roda em runners self-hosted com os rótulos `quartus` e `DE0-CV` ou `DE2-115`, e o `sim-fpga.yml` em um com o rótulo `quartus`. O runner fornece o Quartus em `/opt/altera_lite`, a placa no JTAG, o `uv` e o Docker. O GCC RISC-V é o da imagem `ci-elf`, e o `real.yml` pega o `riscv-tools` da `main` do [Tools](https://github.com/insper-riscv/Tools). A configuração genérica (conta de serviço, registro, unit do systemd, o segredo do disparo manual e a armadilha do autosuspend de USB do cabo JTAG) está no [RUNNER_SETUP.md](https://github.com/insper-riscv/Infra/blob/main/docs/pt-br/RUNNER_SETUP.md) da Infra. O que é específico dos testes:

- o dispositivo JTAG é `@1: 5CE(BA4|FA4) (0x02B050DD)`, e o nome do cabo muda com a porta USB, então o `riscv-tools board select` acha a placa por esse IDCODE e pela porta USB do cabo;
- o projeto do Quartus da plataforma `de0-cv` está em `Insper-RISC-V/src/cyclone-v/de0-cv`, com a porta de debug da SDRAM sobre Virtual JTAG, por onde o `riscv-tools` lê o veredito e a memória de dados e grava a memória de instruções;
- o mapa de memória (BOOT_MEMORY, memória de instruções, SDRAM e as palavras `tohost` e `fromhost`) é o `platform.yaml` da plataforma, e o `riscv-tools check-memory-map` confere toda cópia dele.

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](../../LICENSE).
