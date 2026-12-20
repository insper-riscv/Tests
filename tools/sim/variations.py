"""Roda a suíte de programas numa arquitetura de memórias, numa base e em cada variação de extensões Z.

Cada variação monta o próprio perfil, o próprio mapa e o próprio ``config_pkg``, numa cópia do repositório
(``variations/<arq>-<base>-<variação>``), para que as execuções em paralelo não dividam arquivo nenhum. O
programa que não se aplica à variação fica de fora, com a regra em :func:`excluded_programs`.
"""

import argparse
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

TESTS_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Architecture:
    """Uma arquitetura de memórias e a plataforma que a simula.

    Attributes
    ----------
    memory : str
        O valor do ``--memory`` do ``riscv-tools``.
    platform : str
        A pasta da plataforma, dentro do Platform.
    include_dir : str
        A pasta dos cabeçalhos de teste.
    excluded : tuple of str
        Programas que a plataforma não roda.
    """

    memory: str
    platform: str
    include_dir: str
    excluded: tuple[str, ...]


ARCHITECTURES: dict[str, Architecture] = {
    # BOOT, instruções e dados dentro do chip, sem caches.
    "a": Architecture(
        "instr=int,data=int,icache=off,dcache=off",
        "src/test/internal-mem",
        "tools/riscv_build/include",
        (),
    ),
    # Instruções e dados atrás das caches. Os programas de UART precisam dos pinos do topo da placa.
    "d": Architecture(
        "instr=ext,data=ext,icache=on,dcache=on",
        "src/test/board/de0-cv",
        "tools/riscv_build/include-sdram",
        ("uart-echo", "uart-tx", "uart-errors", "uart-stdio"),
    ),
}

# As variações Z e as extensões que cada uma acrescenta ao perfil rv32<base>m.
VARIATIONS: dict[str, str] = {
    "none": "_zicntr_zihpm",
    "clsm": "_zicclsm_zicntr_zihpm",
    "fencei": "_zicntr_zihpm_zifencei",
    "clsm_fencei": "_zicclsm_zicntr_zihpm_zifencei",
}

# Extensões que os nomes de perfil acima não trazem.
_UNNAMED_EXTENSIONS = re.compile(r"^\s*//\s*RV32_EXT:.*(?:Zicond|Zimop)", re.MULTILINE)
# Registradores que a base E não tem.
_UPPER_REGISTERS = re.compile(r"\b(?:x(?:1[6-9]|2\d|3[01])|a[67]|s(?:[2-9]|1[01])|t[3-6])\b")
_COMMENT = re.compile(r"//.*$|[;#].*$", re.MULTILINE)
_VERDICT = re.compile(r"^\s+(PASS|FAIL)\s+(\S+)", re.MULTILINE)


def profile_name(base: str, variation: str) -> str:
    """Nome do perfil do núcleo de uma variação.

    Parameters
    ----------
    base : str
        ``i`` ou ``e``.
    variation : str
        Chave de :data:`VARIATIONS`.

    Returns
    -------
    str
        Por exemplo ``rv32im_zicntr_zihpm``.
    """
    return f"rv32{base}m{VARIATIONS[variation]}"


def excluded_programs(root: Path, arch: str, base: str, variation: str) -> set[str]:
    """Programas que não se aplicam a uma combinação.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    arch : str
        Chave de :data:`ARCHITECTURES`.
    base : str
        ``i`` ou ``e``.
    variation : str
        Chave de :data:`VARIATIONS`.

    Returns
    -------
    set of str
        Os nomes dos programas.
    """
    excluded = set(ARCHITECTURES[arch].excluded)
    if "clsm" in variation:
        # Com Zicclsm o acesso desalinhado roda em vez de gerar a exceção que o programa espera.
        excluded.add("trap-misaligned-ldst")
    else:
        excluded |= {"misaligned-crossing", "wb-hold-crossing"}
    for source in [*root.glob("c/*/src.*"), *root.glob("asm/*/src.*")]:
        text = source.read_text(encoding="utf-8", errors="replace")
        in_asm = source.parent.parent.name == "asm"
        upper = base == "e" and in_asm and _UPPER_REGISTERS.search(_COMMENT.sub("", text)) is not None
        if upper or _UNNAMED_EXTENSIONS.search(text):
            excluded.add(source.parent.name)
    return excluded


def selected_programs(root: Path, excluded: set[str]) -> list[str]:
    """Programas de ``c/`` e de ``asm/`` que a combinação roda.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    excluded : set of str
        Os que ficam de fora.

    Returns
    -------
    list of str
        Os nomes, em ordem.
    """
    names = {p.name for folder in ("c", "asm") for p in (root / folder).iterdir() if p.is_dir()}
    return sorted(n for n in names - excluded if ":" not in n)


def commands(arch: str, base: str, variation: str, only: str) -> list[list[str]]:
    """Os comandos de uma combinação, a partir da raiz da cópia dela.

    Parameters
    ----------
    arch : str
        Chave de :data:`ARCHITECTURES`.
    base : str
        ``i`` ou ``e``.
    variation : str
        Chave de :data:`VARIATIONS`.
    only : str
        Os programas, separados por vírgula.

    Returns
    -------
    list of list of str
        O mapa e o config do perfil, o cabeçalho, a compilação e a simulação.
    """
    chosen = ARCHITECTURES[arch]
    selection = ["riscv-tools", "--profile", profile_name(base, variation), "--memory", chosen.memory]
    config = ["riscv-tools", "--config", "tools/riscv_build/config.variation.yaml"]
    return [
        [
            *selection,
            "platform",
            "sync",
            "--prefix",
            "Platform",
            "--source",
            f"Platform/{chosen.platform}/config.yaml",
            "--output",
            "tools/riscv_build/config.generated.yaml",
        ],
        # Os cabeçalhos da BOOT (boot_config.h) e o mapa versionados são do perfil completo, e a base E não
        # monta o boot_core.S dele.
        [
            *selection,
            "--root",
            "Platform",
            "generate-memory-map",
            "--platform",
            f"{chosen.platform}/platform.yaml",
        ],
        [*config, "generate-header"],
        [*config, "compile", "--emit", "hex", "--only", only],
        [*config, "sim", "--only", only],
    ]


def config_text(arch: str) -> str:
    """O config da variação, que estende o gerado da plataforma.

    Parameters
    ----------
    arch : str
        Chave de :data:`ARCHITECTURES`.

    Returns
    -------
    str
        O texto do YAML.
    """
    return (
        "extends: config.generated.yaml\n"
        "paths:\n"
        f"  include_dir: {ARCHITECTURES[arch].include_dir}\n"
        "  build_dir: build\n"
        "  c_dir: c\n"
        "  asm_dir: asm\n"
    )


def run_variation(root: Path, arch: str, base: str, variation: str, log: Path) -> int:
    """Copia o repositório e roda uma variação na cópia.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    arch : str
        Chave de :data:`ARCHITECTURES`.
    base : str
        ``i`` ou ``e``.
    variation : str
        Chave de :data:`VARIATIONS`.
    log : Path
        O log, que recebe a saída dos comandos.

    Returns
    -------
    int
        O status do primeiro comando que falhar, ou 0.
    """
    work = root / "variations" / f"{arch}-{base}-{variation}"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(
        root,
        work,
        ignore=shutil.ignore_patterns(".git", "variations", "logs", "build*", ".venv", "__pycache__"),
        symlinks=True,
    )
    (work / "tools/riscv_build/config.variation.yaml").write_text(config_text(arch), encoding="utf-8")
    only = ",".join(selected_programs(work, excluded_programs(work, arch, base, variation)))
    with log.open("w", encoding="utf-8") as handle:
        for command in commands(arch, base, variation, only):
            handle.write(f"$ {' '.join(command)}\n")
            handle.flush()
            code = subprocess.run(command, cwd=work, stdout=handle, stderr=subprocess.STDOUT, check=False).returncode
            if code != 0:
                return code
    return 0


def summary_row(variation: str, code: int, output: str) -> str:
    """Linha do resumo de uma variação.

    Parameters
    ----------
    variation : str
        A variação.
    code : int
        O status dela.
    output : str
        O log.

    Returns
    -------
    str
        A linha da tabela em Markdown.
    """
    verdicts = [v for v, _ in _VERDICT.findall(output)]
    result = "passed" if code == 0 else f"FAILED (exit {code})"
    return f"| {variation} | {result} | {verdicts.count('PASS')} | {verdicts.count('FAIL')} |"


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada.

    Parameters
    ----------
    argv : list of str, optional
        Argumentos; padrão ``sys.argv``.

    Returns
    -------
    int
        0 quando todas as variações passam.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arch", choices=ARCHITECTURES)
    parser.add_argument("base", choices=("i", "e"))
    parser.add_argument("variations", nargs="+", choices=VARIATIONS)
    parser.add_argument("--jobs", type=int, default=4, help="variações em paralelo")
    parser.add_argument("--summary", type=Path, help="arquivo que recebe a tabela do resumo")
    args = parser.parse_args(argv)
    logs = TESTS_ROOT / "logs"
    logs.mkdir(exist_ok=True)

    def run(variation: str) -> tuple[str, int, str]:
        log = logs / f"{variation}.log"
        code = run_variation(TESTS_ROOT, args.arch, args.base, variation, log)
        return variation, code, log.read_text(encoding="utf-8", errors="replace")

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(run, args.variations))
    lines = [f"### sim-{args.arch}-{args.base}", "", "| Z variation | result | passed | failed |"]
    lines += ["| :--- | :--- | ---: | ---: |"]
    lines += [summary_row(*result) for result in results]
    print("\n".join(lines))
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
    for variation, code, output in results:
        if code != 0:
            failed = [name for verdict, name in _VERDICT.findall(output) if verdict == "FAIL"]
            print(f"--- {variation}: {', '.join(failed) or 'falha de preparo'}")
            print("\n".join(output.splitlines()[-25:]))
    return 1 if any(code != 0 for _, code, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
