# Guia de Contribuição

🌐 [Português](CONTRIBUTING.md) · [English](CONTRIBUTING.en.md)

Este documento define as regras de contribuição ao repositório `Testes`. As regras de código por linguagem e as regras comuns estão nos guias da organização; aqui ficam só as regras que são deste repositório.

## 1. Guias da Organização

As regras comuns (idioma, supressões, segredos e verificação) estão no [README dos guias](https://github.com/insper-riscv/.github/blob/main/contributing/README.md). Os guias das linguagens que este repositório usa são:

| Linguagem | Onde é usada | Guia |
| :--- | :--- | :--- |
| C | Programas de teste, runtime e fixtures (`c*/`) | [c.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/c.md) |
| C++ | Programas de `cxx-boot/` | [cpp.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/cpp.md) |
| Python | `tools/` e `tests/` | [python.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/python.md) |
| Rust | Programas base de `programs/rust/` | [rust.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/rust.md) |
| Bash | `tools/flash_update/make_images.sh` | [bash.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/bash.md) |
| Markdown | Todo `.md` | [markdown.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/markdown.md) |

O guia de Markdown exige `README`, `CONTRIBUTING` e `AUTHORS` espelhados em português (`*.md`) e em inglês (`*.en.md`), com seletor de idioma, seções numeradas e rodapé de licença.

## 2. Regras Específicas de C

Os programas rodam no ambiente hospedado da picolibc, e o `riscv-tools` passa as flags de compilação em toda compilação. Onde este repositório é mais estrito que o guia de C, vale a regra abaixo.

| Regra | Especificação |
| :--- | :--- |
| Norma da linguagem | C23 com extensões do GCC (`-std=gnu23`) em todos os arquivos `.c` e `.h` |
| Avisos | `-Wall -Wextra -Werror`, sem `-Wpedantic`; nenhum aviso é aceito |
| Cabeçalhos | A norma garante em ambiente freestanding só `<float.h>`, `<iso646.h>`, `<limits.h>`, `<stdalign.h>`, `<stdarg.h>`, `<stdbit.h>`, `<stdbool.h>`, `<stddef.h>`, `<stdint.h>` e `<stdnoreturn.h>` (cláusula 4); `<stdio.h>` e `<stdlib.h>` vêm da picolibc e só os programas que testam a biblioteca os incluem |
| Nomenclatura | Identificadores em inglês com `snake_case`, constantes e macros em `UPPER_SNAKE_CASE`, tipos com sufixo `_t` |
| Extensão do compilador | A única aceita é o `__asm__`, restrito a instruções que o C não expressa (leitura de CSR, `fence.i`, `lh`, `lhu`, `sh`, `lw` e `sw` que o teste mede) e à rotina de atualização da memória de instruções, sempre com um comentário; para o fim de caminho inalcançável, usar `unreachable()` de `<stddef.h>` |

A norma de referência é a [ISO/IEC 9899:2024](https://www.iso.org/standard/82075.html). Em trabalhos acadêmicos, cite-a com a entrada BibTeX abaixo:

```bibtex
@misc{iso9899,
  title        = {Information technology, Programming languages, C},
  author       = {{ISO/IEC}},
  year         = {2024},
  note         = {ISO/IEC 9899:2024 (C23)},
  howpublished = {\url{https://www.iso.org/standard/82075.html}}
}
```

## 3. Verificação Obrigatória Antes de Abrir Pull Request

Além dos comandos de cada guia, qualquer alteração em código, configuração ou documentação deve passar sem erros pelos comandos abaixo antes do envio, na imagem `ghcr.io/insper-riscv/dev_tools`, a partir da raiz do repositório e com os submódulos inicializados:

```bash
riscv-tools --config tools/riscv_build/config.yaml generate-header          # Gera o rv32_test.h
riscv-tools --config tools/riscv_build/config.yaml compile --emit hex       # Compila todos os programas de teste
riscv-tools --config tools/riscv_build/config.yaml sim                      # Executa a suíte de simulação
riscv-tools --root . check-tree --kind tests                                # Árvore do repositório
/opt/riscv-tools/riscv-tools/bin/python -m unittest discover -s tests/host  # Testes do host (harness, runner, regressão e cabeçalhos)
make check-headers                                                          # Cada rv32_platform.h contra o platform.yaml
```

O CI roda os jobs abaixo em todo Pull Request.

| Job | O que confere |
| :--- | :--- |
| `Repository: Tree` | A árvore do repositório, por `riscv-tools check-tree` |
| `Repository: Guides` | Os guias de Markdown e de Bash, por `riscv-tools --root . check-guides --lang markdown,bash` na imagem `ci-elf`, e os nomes antigos, por `riscv-tools --root . check-names` |
| `Repository: Version-Bump` | A versão do `pyproject.toml` e do `uv.lock` acima da `main` quando o PR muda algo além de documentação, submódulos e CI |
| `Python: Unit-Test (host)` e `VHDL: Unit-Test` | Os testes do host e os testes por entidade |
| `Rust: Lint` | `rustfmt` e `clippy -D warnings` de `programs/rust/` |
| `VHDL: Simulation (<variante>)` | Cada combinação de arquitetura, base e extensões Z, cada etapa da regressão (só fora de Pull Request) e cada variante dos programas base; a do motor de passo, num runner hospedado pelo GitHub |
| `Programs: Trace (<protocolo>, <variante>)` | Os programas base reconstruídos até a linha pelo trace, com `tools/programs/traced.py`, em E-Trace e N-Trace |
| `Programs: Debug (Spike)` | Os programas base depurados no Spike com GDB e `rust-gdb` |
| `VHDL: Simulation (all)` | Passa quando nenhum dos jobs de que depende falhou ou foi cancelado; o `VHDL: Simulation (stepper-motor)` não está entre eles |
| `CI: Reuse` | Calcula, para cada simulação e para cada perfil da matriz, a chave das entradas e tira do CI as que já passaram com a mesma chave |

Cada job de teste da simulação tem limite de 2 horas.

A chave de uma simulação é o resumo da árvore versionada sem a documentação e sem os workflows alheios, com o commit do submódulo `Platform`, e do digest da imagem `ci-elf`. Uma execução manual nunca reaproveita um passe. O teste na placa (`FPGA: Real-Test`) depende do estado da placa e nunca é reaproveitado.

Ao adicionar, renomear ou remover qualquer arquivo versionado, atualize imediatamente:
- `tools/riscv_build/config.yaml`
- `docs/`
- `README.md`, `README.en.md` e a documentação afetada

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
