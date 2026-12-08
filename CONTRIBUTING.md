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
| Bash | `tools/flash_update/make_images.sh` | [bash.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/bash.md) |
| Markdown | Todo `.md` | [markdown.md](https://github.com/insper-riscv/.github/blob/main/contributing/pt-br/markdown.md) |

O guia de Markdown exige `README`, `CONTRIBUTING` e `AUTHORS` espelhados em português (`*.md`) e em inglês (`*.en.md`), com seletor de idioma, seções numeradas e rodapé de licença.

## 2. Regras Específicas de C

Os programas rodam no ambiente hospedado da picolibc, e o `riscv-tools` passa as flags de compilação em toda compilação. Onde este repositório é mais estrito que o guia de C, vale a regra abaixo.

| Regra | Especificação |
| :--- | :--- |
| Norma da linguagem | C23 (`-std=c23`, nunca `-std=gnu23`) em todos os arquivos `.c` e `.h` |
| Avisos | `-Wall -Wextra -Wpedantic -Werror`; nenhum aviso é aceito |
| Cabeçalhos | A norma garante em ambiente freestanding só `<float.h>`, `<iso646.h>`, `<limits.h>`, `<stdalign.h>`, `<stdarg.h>`, `<stdbit.h>`, `<stdbool.h>`, `<stddef.h>`, `<stdint.h>` e `<stdnoreturn.h>` (cláusula 4); `<stdio.h>` e `<stdlib.h>` vêm da picolibc e só os programas que testam a biblioteca os incluem |
| Nomenclatura | Identificadores em inglês com `snake_case`, constantes e macros em `UPPER_SNAKE_CASE`, tipos com sufixo `_t` |
| Extensão do compilador | A única aceita é o `__asm__`, restrito a instruções que o C não expressa (leitura de CSR, `fence.i`, `lh`, `lhu`, `sh`, `lw` e `sw` que o teste mede) e à rotina de atualização da FLASH, sempre com um comentário; para o fim de caminho inalcançável, usar `unreachable()` de `<stddef.h>` |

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

Além dos comandos de cada guia, qualquer alteração em código, configuração ou documentação deve passar sem erros pelos comandos abaixo antes do envio:

```bash
uv run riscv-tools --config tools/riscv_build/config.yaml compile --emit hex  # Compila todos os programas de teste
uv run riscv-tools --config tools/riscv_build/config.yaml sim                 # Executa a suíte de simulação
uv run riscv-tools --root . check-tree --kind tests                           # Árvore do repositório
uv run python -m unittest discover -s tests/host                              # Testes do host (harness, runner, regressão e cabeçalhos)
make check-headers                                                            # Cada rv32_platform.h contra o platform.yaml
```

O job `Repository: Tree`, de um workflow à parte, confere a árvore do repositório com `riscv-tools check-tree`.

Ao adicionar, renomear ou remover qualquer arquivo versionado, atualize imediatamente:
- `tools/riscv_build/config.yaml`
- `docs/`
- `README.md`, `README.en.md` e a documentação afetada

---

Copyright 2026 Insper. Licenciado sob a [Apache License, Version 2.0](LICENSE).
