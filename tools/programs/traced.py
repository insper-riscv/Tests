"""Os programas base reconstruídos pelo trace, até a linha do código, na simulação.

Cada programa de matrizes, em C, C++ e Rust, com e sem FreeRTOS, roda na plataforma modular com o codificador de
trace, sem e com compressão, em E-Trace e em N-Trace. O próprio programa liga o trace (``programs/runtime/trace.c``) e
o testbench grava o que sai da ponte ATB. O ``riscv-tools trace decode`` reconstrói o caminho, que tem de passar por
cada linha marcada com ``// [traced]`` nos fontes do programa, ser um trecho do que o hart retirou e ser o mesmo que
um decodificador independente lê (``nexrv`` na N-Trace e, na E-Trace sem threads, ``etrace-decode``).

Roda na imagem ``ci-elf`` ou ``dev_tools``.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

# O -I do CI tira a pasta do roteiro do caminho de busca, e a raiz do repositório dá o pacote tools.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.programs import programs as base

PROTOCOLS = ("ETRACE", "NTRACE")
# Sem e com compressão, como os programas de fechamento da fase.
TRACE_VARIANTS = ("rv32im", "rv32imc")
# O hardware tem a Zca nas duas: a compressão que varia é a do programa, e o decodificador independente lê endereços
# de 16 bits.
HARDWARE = base.VARIANTS["rv32imc"].profile
# Janelas dos componentes de trace, acrescentadas ao mapa da plataforma modular.
WINDOWS = {"TRACE_ENCODER": 0xE1000000, "TRACE_FUNNEL": 0xE1001000, "TRACE_ATB": 0xE1004000}
# O genérico do topo que recebe a posição de cada janela em `peripherals`.
INDEXES = {"TRACE_ENCODER": "trace_te_index", "TRACE_FUNNEL": "trace_funnel_index", "TRACE_ATB": "trace_atb_index"}
MARK = "// [traced]"
CAPTURES = f"{base.BUILD}/trace"
# Os fontes marcados de cada linguagem, além do fonte do programa.
KERNELS = {"c": "include/matmul.h", "cxx": "include/matmul.h", "rust": "rust/kernel/src/lib.rs"}


def traced_programs() -> list[base.Program]:
    """Os programas de fechamento: os que calculam o produto de matrizes.

    Returns
    -------
    list of base.Program
        Os de matrizes, com e sem threads.
    """
    return [p for p in base.PROGRAMS if not p.host_file and not p.variants]


def platform_data(work: Path, protocol: str) -> dict[str, Any]:
    """O ``platform.yaml`` modular da cópia, com o trace ligado.

    Parameters
    ----------
    work : Path
        A cópia do repositório.
    protocol : str
        ``ETRACE`` ou ``NTRACE``.

    Returns
    -------
    dict of {str: Any}
        A plataforma.
    """
    path = work / "Platform" / base.MODULAR / "platform.yaml"
    data: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["core"]["extensions"] += ["Zca"]
    data["core"]["parameters"] = {"DBG_TRACE": True, "DBG_TRACE_FORMAT": protocol, "DBG_TRACE_SINK": "ATB"}
    for name, address in WINDOWS.items():
        data["peripherals"][name] = {"base": address, "size": "4K"}
    return data


def add_trace(work: Path, config: dict[str, Any], data: dict[str, Any]) -> None:
    """Acrescenta ao config de um grupo o trace do programa, do topo e do testbench.

    Parameters
    ----------
    work : Path
        A cópia do repositório.
    config : dict of {str: Any}
        O config de :func:`programs.sim_config`, alterado no lugar.
    data : dict of {str: Any}
        A plataforma com o trace.
    """
    defines = [f"-D{name}_BASE={address:#x}U" for name, address in WINDOWS.items()]
    config["toolchain"]["cflags"] += defines
    config["toolchain"]["cxx_options"] += defines
    config["paths"]["sources"].append("programs/runtime/trace.c")
    order = list(data["peripherals"])
    config["sim"]["test_module"] = "trace_bench"
    config["sim"]["python_path"] = ["Platform", "tools/programs"]
    config["sim"]["env"]["TRACE_CAPTURE_DIR"] = str(work / CAPTURES)
    config["sim"]["parameters"] = {"soc_trace_funnel": True, **{g: order.index(n) for n, g in INDEXES.items()}}


def marked_lines(work: Path, program: base.Program) -> set[tuple[str, int]]:
    """As linhas que o trace de um programa tem de alcançar.

    Parameters
    ----------
    work : Path
        A cópia do repositório.
    program : base.Program
        O programa.

    Returns
    -------
    set of tuple of (str, int)
        Nome do arquivo e número da linha.

    Raises
    ------
    ValueError
        Um fonte do programa não tem linha marcada.
    """
    own = f"{program.source}/src/app.rs" if program.language == "rust" else program.source
    found: set[tuple[str, int]] = set()
    for source in (own, KERNELS[program.language]):
        # O fonte em C ou C++ compilado é a cópia com o cabeçalho da variante, com as mesmas linhas.
        path = work / "programs" / source
        lines = path.read_text(encoding="utf-8").splitlines()
        marked = {(path.name, number) for number, line in enumerate(lines, 1) if MARK in line}
        if not marked:
            raise ValueError(f"{source} sem linha {MARK}")
        found |= marked
    return found


def executed(decoded: list[int], retired: list[int]) -> bool:
    """Se o caminho decodificado é um trecho do que o hart retirou.

    Parameters
    ----------
    decoded : list of int
        Os endereços reconstruídos.
    retired : list of int
        Os endereços retirados, na ordem.

    Returns
    -------
    bool
        Falso também no caminho vazio.
    """
    size = len(decoded)
    starts = range(len(retired) - size + 1)
    return size > 0 and any(retired[i] == decoded[0] and retired[i : i + size] == decoded for i in starts)


def reference_path(protocol: str, elf: Path, stream: Path, work: Path) -> list[int]:
    """O caminho que o decodificador independente reconstrói.

    Parameters
    ----------
    protocol : str
        ``ETRACE`` ou ``NTRACE``.
    elf : Path
        O programa.
    stream : Path
        O trace.
    work : Path
        Pasta dos arquivos intermediários.

    Returns
    -------
    list of int
        Os endereços.
    """
    # Os dois invólucros são os da depuração do Platform, lidos da cópia.
    from testbench.debug_reference import etrace_path, ntrace_path

    if protocol == "NTRACE":
        return ntrace_path(elf, stream, work)
    return etrace_path(elf, stream.read_bytes(), work)


def check_capture(work: Path, program: base.Program, protocol: str, elf: Path, platform: Path) -> str:
    """Decodifica o trace de um programa e confere as linhas, o executado e o segundo decodificador.

    Parameters
    ----------
    work : Path
        A cópia do repositório.
    program : base.Program
        O programa.
    protocol : str
        ``ETRACE`` ou ``NTRACE``.
    elf : Path
        O programa compilado.
    platform : Path
        O ``platform.yaml`` com o trace.

    Returns
    -------
    str
        O que falhou, ou vazio.
    """
    stream = work / CAPTURES / f"{program.name}.bin"
    command = ["riscv-tools", "trace", "decode", "--platform", str(platform), "--elf", str(elf)]
    output = base.run([*command, "--input", str(stream), "--format", "json"], work, only_stdout=True)
    rows = [row for row in map(json.loads, output.splitlines()) if "pc" in row]
    found = {(Path(row["file"]).name, row["line"]) for row in rows}
    missing = sorted(marked_lines(work, program) - found)
    if missing:
        return f"linhas não reconstruídas: {missing}"
    decoded = [row["pc"] for row in rows]
    if not executed(decoded, [int(word) for word in stream.with_suffix(".retired").read_text().split()]):
        return f"as {len(decoded)} instruções reconstruídas não são o que o hart retirou"
    # O etrace-decode (riscv-etrace 0.11) para com UnprocessedBranches numa interrupção logo depois de um desvio, o que
    # o tick do FreeRTOS provoca: na E-Trace com threads vale só a comparação com o executado.
    if protocol == "NTRACE" or not program.threads:
        scratch = work / CAPTURES / program.name
        scratch.mkdir(exist_ok=True)
        reference = reference_path(protocol, elf, stream, scratch)
        if reference != decoded:
            return f"o decodificador independente lê {len(reference)} instruções e o riscv-tools {len(decoded)}"
    print(f"{protocol} {program.name}: {len(decoded)} instruções, {stream.stat().st_size} bytes, linhas OK")
    return ""


def trace(programs: list[base.Program], variant: str, protocol: str) -> list[str]:
    """Simula os programas com o trace e confere o que ele reconstrói.

    Parameters
    ----------
    programs : list of base.Program
        Os programas.
    variant : str
        Chave de :data:`programs.VARIANTS`.
    protocol : str
        ``ETRACE`` ou ``NTRACE``.

    Returns
    -------
    list of str
        As falhas.
    """
    changed: dict[str, Any] = {}

    def change(work: Path) -> None:
        changed.update(platform_data(work, protocol))
        path = work / "Platform" / base.MODULAR / "platform.yaml"
        path.write_text(yaml.safe_dump(changed, sort_keys=False), encoding="utf-8")

    work = base.prepare_copy(variant, f"{variant}-{protocol.lower()}", HARDWARE, change)
    base.freertos_atomics(work)
    (work / CAPTURES).mkdir(parents=True)
    sys.path.insert(0, str(work / "Platform"))
    platform = work / "Platform" / base.MODULAR / "platform.yaml"
    failures: list[str] = []
    for group in base.groups(programs):
        folder = f"{base.BUILD}/src/{group[0].name}"
        base.stage_sources(work, group, variant, folder)
        (work / f"{folder}-asm").mkdir(parents=True, exist_ok=True)
        rust = group[0].language == "rust"
        library = base.rust_library(work, group[0], variant, "release") if rust else None
        config = base.sim_config(group, folder, library)
        add_trace(work, config, changed)
        (work / base.CONFIG).write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        command = ["riscv-tools", "--config", base.CONFIG]
        try:
            base.run([*command, "generate-header"], work)
            base.run([*command, "compile", "--emit", "hex"], work)
            failures += base.missing_instructions(work, group, variant)
            print(base.run([*command, "sim"], work)[-1500:])
        except RuntimeError as error:
            failures.append(f"{protocol} {variant} {','.join(p.name for p in group)}: {error}")
            continue
        for program in group:
            elf = work / base.BUILD / "out" / group[0].name / "sim" / f"{program.name}.elf"
            try:
                problem = check_capture(work, program, protocol, elf, platform)
            except (RuntimeError, ValueError) as error:
                problem = str(error)
            if problem:
                failures.append(f"{protocol} {variant} {program.name}: {problem}")
    return failures


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada.

    Parameters
    ----------
    argv : list of str, optional
        Argumentos; padrão ``sys.argv``.

    Returns
    -------
    int
        0 quando tudo passa.
    """
    chosen = traced_programs()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", action="append", choices=TRACE_VARIANTS, help="repetível; sem ela, as duas")
    parser.add_argument("--protocol", action="append", choices=PROTOCOLS, help="repetível; sem ela, os dois")
    parser.add_argument("--only", action="append", choices=[p.name for p in chosen], help="repetível")
    args = parser.parse_args(argv)
    programs = [p for p in chosen if not args.only or p.name in args.only]
    failures = [
        failure
        for protocol in args.protocol or PROTOCOLS
        for variant in args.variant or TRACE_VARIANTS
        for failure in trace(programs, variant, protocol)
    ]
    for failure in failures:
        print(f"FALHA {failure}")
    print(f"trace: {len(failures)} falhas")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
