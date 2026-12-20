"""Os programas base em C, C++ e Rust, na simulação e depurados no Spike.

A maior parte calcula o mesmo produto de matrizes. Os de criptografia usam as instruções de Zbc e Zbk*, só na
simulação, e os de arquivo leem um arquivo do computador por semihosting, só na depuração.

``sim`` compila e simula os programas na plataforma modular, numa cópia do repositório, com e sem instruções
comprimidas. ``debug`` compila sem otimização e depura cada um no Spike com o GDB (``rust-gdb`` no Rust): para
numa função, lê um argumento e a pilha, continua até o fim e confere a linha que o programa escreveu.

Roda onde estão o ``riscv-tools``, o GHDL, o GCC RISC-V, o ``cargo``, o OpenOCD e o ``spike-debug``, isto é,
na imagem ``ci-elf`` ou ``dev_tools``.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

TESTS_ROOT = Path(__file__).resolve().parents[2]
BUILD = "build-programs"
MODULAR = "src/test/modular"
CONFIG = "tools/riscv_build/config.programs.generated.yaml"
RUST_TARGET = "riscv32i-unknown-none-elf"
# Uma sessão presa não segura o CI: nenhuma depuração passa deste tempo, em segundos.
DEBUG_TIMEOUT_SECONDS = 600
# O Spike do riscv-tools debug sobe com --disable-dtb, que tira o CLINT, e o FreeRTOS precisa dele. Os
# programas com threads usam um Spike próprio, que traz a ROM de partida em 0x1000: eles começam depois dela.
SPIKE_THREADS_BASE = 0x2000
SPIKE_THREADS_LIMIT = 0x200000
SPIKE_JTAG_PORT = 9825
# O CLINT do Spike tem endereço fixo.
SPIKE_CLINT = ("-DconfigPLATFORM_CLINT_BASE=0x02000000UL", "-DconfigCPU_CLOCK_HZ=1000000UL")
# As pilhas são as do porte (2048 palavras por thread, 4096 no main), que o Rust sem otimização usa quase
# inteiras; o heap cabe as cinco.
RTOS_DEFINES = (
    "-DconfigUSE_RECURSIVE_MUTEXES=1",
    "-DconfigTOTAL_HEAP_SIZE=(96*1024)",
    "-D_GLIBCXX_GTHREAD_USE_WEAK=0",
)
KERNEL = "FreeRTOS/extern/FreeRTOS-Kernel"
PORT = f"{KERNEL}/portable/GCC/RISC-V"
PTHREAD = "FreeRTOS/port/pthread"
RTOS_INCLUDES = (
    f"{PTHREAD}/include",
    "FreeRTOS/port/rv32",
    f"{KERNEL}/include",
    PORT,
    f"{PORT}/chip_specific_extensions/RV32I_CLINT_no_extensions",
)
# O porte de threads, o kernel e as travas da picolibc; o atomics.c sai do generate-memory-map do FreeRTOS.
RTOS_SOURCES = (
    f"{KERNEL}/tasks.c",
    f"{KERNEL}/queue.c",
    f"{KERNEL}/list.c",
    f"{KERNEL}/timers.c",
    f"{KERNEL}/portable/MemMang/heap_4.c",
    f"{PORT}/port.c",
    f"{PORT}/portASM.S",
    f"{PTHREAD}/pthread.c",
    f"{PTHREAD}/sync.c",
    f"{PTHREAD}/clock.c",
    f"{PTHREAD}/threads.c",
    f"{PTHREAD}/main.c",
    "FreeRTOS/port/libs/locks.c",
    "FreeRTOS/build/generated/freertos_atomics.c",
    "programs/runtime/hooks.c",
)


@dataclass(frozen=True)
class Variant:
    """Um conjunto de extensões com que os programas são compilados e simulados.

    Attributes
    ----------
    header : str
        O ``RV32_EXT`` dos testes, que dá o ``-march``.
    profile : str
        O perfil da matriz do Core, que liga o hardware.
    rust_features : str
        O que o ``-Ctarget-feature`` do Rust acrescenta ao ``+m``.
    proof : str
        Uma instrução que o disassembly tem de ter, para a extensão não ficar só no nome.
    """

    header: str
    profile: str
    rust_features: str
    proof: str

    def march(self, name: str) -> str:
        """O ``-march`` da variante.

        Parameters
        ----------
        name : str
            O nome dela em :data:`VARIANTS`.

        Returns
        -------
        str
            O nome com ``Zicsr``, na ordem canônica.
        """
        return name.replace("rv32im_", "rv32im_zicsr_") if "_" in name else f"{name}_zicsr"


# A letra C liga as instruções comprimidas; o Zca do perfil liga o hardware delas.
VARIANTS = {
    "rv32im": Variant("M, Zicsr", "rv32im_zicsr", "", r"\tmul\t"),
    "rv32imc": Variant("M, C, Zicsr", "rv32im_zicsr_zca", ",+c", r":\t[0-9a-f]{4}\s+\t"),
    # Também liga Zbc e Zbk*, que os programas de CRYPTO_PROOFS usam.
    "rv32imb": Variant(
        "M, B, Zicsr, Zbc, Zbkc, Zbkb, Zbkx",
        "rv32imb_zicsr_zbc_zbkb_zbkx",
        ",+zba,+zbb,+zbs,+zbc,+zbkb,+zbkc,+zbkx",
        r"\tsh[123]add\t",
    ),
    "rv32im_zce": Variant("M, Zce, Zicsr", "rv32im_zce", ",+zca,+zcb", r"\tcm\.(push|popret)"),
}
# A depuração roda sem e com compressão; a simulação roda as quatro.
DEBUG_VARIANTS = ("rv32im", "rv32imc")
_EXTENSIONS = re.compile(r"^// RV32_EXT:.*$", re.MULTILINE)
_DEFSYM = re.compile(r"--defsym=(__\w+=0x[0-9A-Fa-f]+)")
_RESULT = re.compile(r"matmul 0x[0-9a-f]{8}|^file: [\w ]+$", re.MULTILINE)
# A pasta dos arquivos do computador que os programas leem por semihosting.
HOST_FILES = "programs/file"
# As instruções de Zbc e Zbk* que cada programa de criptografia tem de ter no ELF.
CRYPTO_PROOFS = tuple(
    rf"\t{mnemonic}\t"
    for mnemonic in ("clmul", "clmulh", "clmulr", "brev8", "zip", "unzip", "xperm4", "xperm8", "pack", "packh")
)


@dataclass(frozen=True)
class Program:
    """Um programa base.

    Attributes
    ----------
    name : str
        O nome, que é o do teste na simulação.
    source : str
        O fonte em ``programs/``, ou o crate em ``programs/rust/``.
    threads : bool
        Se roda sobre o FreeRTOS.
    crate : str
        O pacote do crate, só em Rust.
    stop : str
        A função em que a depuração para; vazia no programa que não é depurado.
    argument : str
        O argumento dela que a depuração lê.
    variants : tuple of str
        As únicas variantes em que ele roda; vazia, todas.
    host_file : bool
        Se lê um arquivo do computador: só roda sob um depurador, e não na simulação.
    proofs : tuple of str
        Instruções que o disassembly tem de ter, no lugar da prova da variante.
    """

    name: str
    source: str
    threads: bool
    crate: str = ""
    stop: str = "multiply_rows"
    argument: str = "first"
    variants: tuple[str, ...] = ()
    host_file: bool = False
    proofs: tuple[str, ...] = ()

    def simulated(self, variant: str) -> bool:
        """Se o programa é simulado na variante.

        Parameters
        ----------
        variant : str
            Chave de :data:`VARIANTS`.

        Returns
        -------
        bool
            Falso no que lê arquivo do computador e nas variantes que não são as dele.
        """
        return not self.host_file and (not self.variants or variant in self.variants)

    def debugged(self, variant: str) -> bool:
        """Se o programa é depurado na variante.

        Parameters
        ----------
        variant : str
            Chave de :data:`VARIANTS`.

        Returns
        -------
        bool
            Falso no que não tem onde parar e nas variantes que não são as dele.
        """
        return bool(self.stop) and (not self.variants or variant in self.variants)

    @property
    def language(self) -> str:
        """A linguagem, pelo fonte.

        Returns
        -------
        str
            ``c``, ``cxx`` ou ``rust``.
        """
        if self.source.startswith("rust/"):
            return "rust"
        return "cxx" if self.source.endswith(".cpp") else "c"


PROGRAMS = (
    Program("matmul-c", "single/matmul-c/src.c", False),
    Program("matmul-cxx", "single/matmul-cxx/src.cpp", False),
    Program("matmul-rust", "rust/single", False, "matmul-single", "matmul_kernel::multiply_rows"),
    Program("threads-pthread", "threads/pthread/src.c", True),
    Program("threads-c11", "threads/c11/src.c", True),
    Program("threads-cxx", "threads/cxx/src.cpp", True),
    Program("threads-rust", "rust/threads", True, "matmul-threads", "matmul_kernel::multiply_rows"),
    Program("crypto-cxx", "single/crypto-cxx/src.cpp", False, stop="", variants=("rv32imb",), proofs=CRYPTO_PROOFS),
    Program(
        "crypto-rust",
        "rust/crypto",
        False,
        "crypto-single",
        stop="",
        variants=("rv32imb",),
        proofs=CRYPTO_PROOFS,
    ),
    Program("file-c", "file/c/src.c", False, stop="show_line", argument="length", host_file=True),
    Program("file-cxx", "file/cxx/src.cpp", False, stop="show_line", argument="length", host_file=True),
    Program("file-rust", "rust/file", False, "host-file", "host_file::app::show_line", "length", host_file=True),
)


def run(
    command: list[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    only_stdout: bool = False,
    timeout: float | None = None,
) -> str:
    """Roda um comando e devolve a saída.

    Parameters
    ----------
    command : list of str
        O comando e os argumentos.
    cwd : Path
        A pasta onde roda.
    env : dict of {str: str}, optional
        Variáveis a mais.
    only_stdout : bool, optional
        Devolve só a saída padrão, sem os avisos da saída de erro.
    timeout : float, optional
        Segundos; sem ele, o comando não tem limite.

    Returns
    -------
    str
        A saída padrão e a de erro.

    Raises
    ------
    RuntimeError
        O comando falhou.
    """
    print("+", " ".join(command), flush=True)
    try:
        done = subprocess.run(
            command,
            cwd=cwd,
            env={**os.environ, **(env or {})},
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"{command[0]} passou de {timeout} s:\n{str(error.stdout)[-4000:]}") from error
    if done.returncode != 0:
        raise RuntimeError(f"{command[0]} saiu com {done.returncode}:\n{(done.stdout + done.stderr)[-4000:]}")
    return done.stdout if only_stdout else done.stdout + done.stderr


def rust_library(root: Path, program: Program, variant: str, profile: str) -> Path:
    """Compila a biblioteca estática de um programa em Rust.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    program : Program
        O programa.
    variant : str
        Chave de :data:`VARIANTS`.
    profile : str
        ``release`` para a simulação, ``dev`` para a depuração.

    Returns
    -------
    Path
        O arquivo ``.a``.
    """
    crate = program.crate
    target = root / BUILD / "cargo" / variant
    toolchain = run(["rustup", "default"], root).split()[0]
    features = f"-Ctarget-feature=+m{VARIANTS[variant].rust_features}"
    env = {"RUSTFLAGS": features, "RUSTUP_TOOLCHAIN": toolchain}
    command = ["cargo", "build", "-p", crate, "--profile", profile, "--locked", "--target", RUST_TARGET]
    run([*command, "--target-dir", str(target)], root / "programs/rust", env)
    folder = "debug" if profile == "dev" else profile
    return target / RUST_TARGET / folder / f"lib{crate.replace('-', '_')}.a"


def stage_sources(work: Path, group: list[Program], variant: str, folder: str) -> None:
    """Copia os fontes de um grupo, com as extensões da variante no cabeçalho.

    Parameters
    ----------
    work : Path
        A cópia do repositório.
    group : list of Program
        Os programas.
    variant : str
        Chave de :data:`VARIANTS`.
    folder : str
        A pasta dos testes do grupo, relativa à cópia.
    """
    header = f"// RV32_EXT: {VARIANTS[variant].header}"
    for program in group:
        target = work / folder / program.name
        target.mkdir(parents=True, exist_ok=True)
        if program.language == "rust":
            (target / "src.c").write_text(f"{header}\n// O main vem da biblioteca em Rust.\n", encoding="utf-8")
            continue
        source = work / "programs" / program.source
        text = _EXTENSIONS.sub(header, source.read_text(encoding="utf-8"), count=1)
        (target / source.name).write_text(text, encoding="utf-8")


def sim_config(group: list[Program], folder: str, library: Path | None) -> dict[str, Any]:
    """O config de um grupo, que estende o gerado da plataforma modular.

    Parameters
    ----------
    group : list of Program
        Programas com o mesmo conjunto de fontes e opções: todos com FreeRTOS ou nenhum, e a biblioteca em
        Rust só quando o grupo é dela.
    folder : str
        A pasta dos testes.
    library : Path or None
        A biblioteca estática do grupo em Rust.

    Returns
    -------
    dict of {str: Any}
        O config.
    """
    threads = group[0].threads
    flags = ["-std=gnu23", "-g"]
    cxx_flags = ["-std=gnu++23", "-fno-exceptions", "-fno-rtti"]
    sources = [f"Platform/{MODULAR}/runtime/_exit.c", f"Platform/{MODULAR}/runtime/stdio.c"]
    includes = ["programs/include"]
    toolchain: dict[str, Any] = {"cxx": True, "libs_cache": f"{BUILD}/libs"}
    if threads:
        link = ["-Wl,--wrap=main", *RTOS_DEFINES]
        # O freertos_atomics.c gerado declara as funções embutidas com uint32_t, e o GCC avisa.
        flags += ["-Wno-error=builtin-declaration-mismatch"]
        flags += link
        cxx_flags += link
        sources += [*RTOS_SOURCES, "programs/runtime/nosys.c"]
        includes += RTOS_INCLUDES
        toolchain["threads"] = "posix"
    if library is not None:
        flags.append("-Wl,-u,main")
        sources.append(str(library))
    return {
        "extends": "config.generated.yaml",
        "toolchain": {**toolchain, "cflags": flags, "cxx_options": cxx_flags},
        "paths": {
            "include_dir": "tools/riscv_build/include-modular",
            "include_dirs": includes,
            "sources": sources,
            "build_dir": f"{BUILD}/out/{group[0].name}",
            "c_dir": folder,
            "asm_dir": f"{folder}-asm",
        },
        "sim": {"env": {"SIM_TIMEOUT_CYCLES": "20000000"}},
    }


def prepare_copy(variant: str, tag: str = "", profile: str = "", change: Callable[[Path], None] | None = None) -> Path:
    """Copia o repositório e gera o mapa e o config da plataforma modular para a variante.

    O ``generate-memory-map`` reescreve arquivos da plataforma, e a cópia deixa o submódulo como está.

    Parameters
    ----------
    variant : str
        Chave de :data:`VARIANTS`.
    tag : str, optional
        Nome da cópia; sem ele, a variante.
    profile : str, optional
        Perfil do hardware; sem ele, o da variante.
    change : callable, optional
        Altera a cópia antes de o mapa ser gerado.

    Returns
    -------
    Path
        A cópia.
    """
    work = TESTS_ROOT / BUILD / f"work-{tag or variant}"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(
        TESTS_ROOT,
        work,
        ignore=shutil.ignore_patterns(".git", "build*", "variations", ".venv", "target"),
        symlinks=True,
    )
    platform_file = work / "Platform" / MODULAR / "platform.yaml"
    platform: dict[str, Any] = yaml.safe_load(platform_file.read_text(encoding="utf-8"))
    platform["generate"]["specs"]["cxx"] = True
    platform_file.write_text(yaml.safe_dump(platform, sort_keys=False), encoding="utf-8")
    if change is not None:
        change(work)
    memory = "instr=int,data=int,icache=off,dcache=off"
    selection = ["riscv-tools", "--profile", profile or VARIANTS[variant].profile, "--memory", memory]
    run([*selection, "--root", "Platform", "generate-memory-map", "--platform", f"{MODULAR}/platform.yaml"], work)
    sync = ["platform", "sync", "--prefix", "Platform", "--source", f"Platform/{MODULAR}/config.yaml"]
    run([*selection, *sync, "--output", "tools/riscv_build/config.generated.yaml"], work)
    return work


def freertos_atomics(root: Path) -> None:
    """Gera o ``freertos_atomics.c``, que dá as operações atômicas sem a extensão A.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    """
    run(["riscv-tools", "--root", "FreeRTOS", "generate-memory-map", "--platform", "spike/platform.yaml"], root)


def groups(programs: list[Program]) -> list[list[Program]]:
    """Separa os programas pelos fontes que dividem.

    Parameters
    ----------
    programs : list of Program
        Os programas escolhidos.

    Returns
    -------
    list of list of Program
        Os de C e C++ com e sem FreeRTOS, e cada um dos de Rust.
    """
    keyed: dict[str, list[Program]] = {}
    for program in programs:
        key = program.name if program.language == "rust" else f"c-{program.threads}"
        keyed.setdefault(key, []).append(program)
    return list(keyed.values())


def missing_instructions(work: Path, group: list[Program], variant: str) -> list[str]:
    """Os ELFs de um grupo em que a extensão da variante não aparece.

    Parameters
    ----------
    work : Path
        A cópia do repositório.
    group : list of Program
        Os programas.
    variant : str
        Chave de :data:`VARIANTS`.

    Returns
    -------
    list of str
        Uma falha por programa.
    """
    failures: list[str] = []
    for program in group:
        elf = work / BUILD / "out" / group[0].name / "sim" / f"{program.name}.elf"
        listing = run(["riscv32-unknown-elf-objdump", "-d", str(elf)], work, only_stdout=True)
        proofs = program.proofs or (VARIANTS[variant].proof,)
        missing = [proof for proof in proofs if re.search(proof, listing) is None]
        if missing:
            failures.append(f"{variant} {program.name}: instruções ausentes no ELF: {missing}")
    return failures


def simulate(programs: list[Program], variant: str) -> list[str]:
    """Compila e simula os programas numa variante.

    Parameters
    ----------
    programs : list of Program
        Os programas.
    variant : str
        Chave de :data:`VARIANTS`.

    Returns
    -------
    list of str
        As falhas.
    """
    work = prepare_copy(variant)
    freertos_atomics(work)
    failures: list[str] = []
    for group in groups([p for p in programs if p.simulated(variant)]):
        folder = f"{BUILD}/src/{group[0].name}"
        stage_sources(work, group, variant, folder)
        (work / f"{folder}-asm").mkdir(parents=True, exist_ok=True)
        rust = group[0].language == "rust"
        library = rust_library(work, group[0], variant, "release") if rust else None
        config = sim_config(group, folder, library)
        (work / CONFIG).write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
        base = ["riscv-tools", "--config", CONFIG]
        try:
            run([*base, "generate-header"], work)
            run([*base, "compile", "--emit", "hex"], work)
            failures += missing_instructions(work, group, variant)
            print(run([*base, "sim"], work)[-1500:])
        except RuntimeError as error:
            failures.append(f"{variant} {','.join(p.name for p in group)}: {error}")
    return failures


def spike_flags(root: Path, threads: bool) -> list[str]:
    """As opções de ligação para o Spike, com o mapa do specs da plataforma modular.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    threads : bool
        Se o programa começa em :data:`SPIKE_THREADS_BASE`.

    Returns
    -------
    list of str
        Semihosting e os ``--defsym`` das memórias.
    """
    specs = (root / "Platform" / MODULAR / "runtime/rv32im-fpga.specs").read_text(encoding="utf-8")
    symbols = dict(symbol.split("=") for symbol in _DEFSYM.findall(specs))
    if threads:
        moved = SPIKE_THREADS_BASE - int(symbols["__flash"], 16)
        symbols["__flash"] = hex(SPIKE_THREADS_BASE)
        symbols["__flash_size"] = hex(int(symbols["__flash_size"], 16) - moved)
    return ["--oslib=semihost", "--crt0=semihost", *(f"-Wl,--defsym={n}={v}" for n, v in symbols.items())]


def library_flags(root: Path, march: str, threads: bool) -> list[str]:
    """As opções das bibliotecas C e C++ da variante, geradas sob demanda.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    march : str
        O ``-march``.
    threads : bool
        Se a ``libstdc++`` é a de threads ``posix``.

    Returns
    -------
    list of str
        As opções do compilador.
    """
    command = ["riscv-tools", "build-libs", "--march", march, "--mabi", "ilp32"]
    if threads:
        command += ["--threads", "posix", "--pthread-include", str(root / PTHREAD / "include")]
    command += ["--cache", f"{BUILD}/libs", "--print-flags"]
    return run(command, root, only_stdout=True).splitlines()[-1].split()


def debug_build(root: Path, program: Program, variant: str) -> Path:
    """Compila um programa sem otimização, para o Spike.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    program : Program
        O programa.
    variant : str
        Chave de :data:`VARIANTS`.

    Returns
    -------
    Path
        O ELF.
    """
    march = VARIANTS[variant].march(variant)
    out = root / BUILD / "spike" / variant / program.name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cxx = program.language == "cxx"
    spec = "picolibcpp.specs" if cxx else "picolibc.specs"
    flags = [f"-march={march}", "-mabi=ilp32", "-g", "-O0", f"--specs={spec}"]
    flags += [f"-I{root / 'programs/include'}"]
    sources = [] if program.language == "rust" else [root / "programs" / program.source]
    link = spike_flags(root, program.threads)
    if program.threads or cxx:
        libraries = library_flags(root, march, program.threads)
        flags += libraries
        if cxx:
            # O script padrão descarta o .eh_frame, que o crtbegin das bibliotecas geradas referencia.
            folder = next(f.removeprefix("-L") for f in libraries if f.startswith("-L"))
            link.append(f"-T{folder}/picolibcpp.ld")
    if program.threads:
        flags += [*RTOS_DEFINES, *SPIKE_CLINT]
        flags += [f"-I{root / folder}" for folder in RTOS_INCLUDES]
        sources += [root / source for source in RTOS_SOURCES]
        link.append("-Wl,--wrap=main")
    objects: list[str] = []
    for index, source in enumerate(sources):
        cpp = source.suffix == ".cpp"
        standard = ["-std=gnu++23", "-fno-exceptions", "-fno-rtti"] if cpp else ["-std=gnu23"]
        # Os cabeçalhos de C++ gerados não entram numa fonte C.
        options = flags if cpp else [f for f in flags if not (f.startswith("-isystem") and "c++" in f)]
        obj = out / f"{index}-{source.stem}.o"
        compiler = "riscv32-unknown-elf-g++" if cpp else "riscv32-unknown-elf-gcc"
        run([compiler, *options, *standard, "-c", str(source), "-o", str(obj)], root)
        objects.append(str(obj))
    if program.language == "rust":
        link += ["-Wl,-u,main"]
        objects.append(str(rust_library(root, program, variant, "dev")))
    elf = out / f"{program.name}.elf"
    driver = "riscv32-unknown-elf-g++" if cxx else "riscv32-unknown-elf-gcc"
    run([driver, *flags, *link, *objects, "-o", str(elf)], root)
    return elf


def debug_commands(program: Program) -> list[str]:
    """Os comandos do GDB de um programa: parar numa função, ler um argumento e a pilha e ir até o fim.

    Parameters
    ----------
    program : Program
        O programa.

    Returns
    -------
    list of str
        Os comandos, um por ``-ex``.
    """
    stops = [f"break {program.stop}"]
    if program.threads:
        # Uma exceção fica num laço do porte; parando nela, a sessão falha na hora.
        stops.append("break freertos_risc_v_application_exception_handler")
    return [*stops, "continue", f"print {program.argument}", "backtrace", "delete", "break _exit", "continue"]


def check_session(program: Program, output: str, expected: str) -> list[str]:
    """Confere a saída de uma sessão de depuração.

    Parameters
    ----------
    program : Program
        O programa.
    output : str
        O que o ``riscv-tools debug`` escreveu.
    expected : str
        A linha que o programa tem de escrever.

    Returns
    -------
    list of str
        O que faltou.
    """
    needed = {"o ponto de parada": "Breakpoint 1,", "o argumento": "$1 = ", "a pilha": "#1 ", "o resultado": expected}
    return [f"{program.name}: a sessão não mostrou {what}" for what, text in needed.items() if text not in output]


def expected_line(root: Path, program: Program | None = None) -> str:
    """A linha que o programa escreve: a do arquivo do computador, ou a do produto, lida de ``matmul.h``.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    program : Program, optional
        O programa; sem ele, um dos que calculam o produto.

    Returns
    -------
    str
        ``matmul 0x........``, ou ``file:`` seguido da primeira linha do arquivo.

    Raises
    ------
    ValueError
        O cabeçalho não tem o valor esperado.
    """
    if program is not None and program.host_file:
        line = (root / HOST_FILES / "host.txt").read_text(encoding="utf-8").splitlines()[0]
        return f"file: {line}"
    text = (root / "programs/include/matmul.h").read_text(encoding="utf-8")
    match = re.search(r"#define MATMUL_EXPECTED UINT32_C\(0x([0-9a-f]{8})\)", text)
    if match is None:
        raise ValueError("matmul.h sem MATMUL_EXPECTED")
    return f"matmul 0x{match.group(1)}"


@contextmanager
def threads_spike(root: Path, elf: Path, variant: str) -> Generator[None]:
    """Mantém um Spike com CLINT e servidor JTAG no ar, parado, enquanto o GDB depura.

    Parameters
    ----------
    root : Path
        A raiz do repositório.
    elf : Path
        O programa.
    variant : str
        Chave de :data:`VARIANTS`.

    Yields
    ------
    None
        Com o servidor JTAG em :data:`SPIKE_JTAG_PORT`.

    Raises
    ------
    RuntimeError
        O Spike terminou antes de abrir a porta.
    """
    memory = f"-m{SPIKE_THREADS_BASE:#x}:{SPIKE_THREADS_LIMIT - SPIKE_THREADS_BASE:#x}"
    command = ["spike-debug", f"--isa={VARIANTS[variant].march(variant)}", "--priv=m", memory, "--halted"]
    command += [f"--rbb-port={SPIKE_JTAG_PORT}", str(elf)]
    log = elf.with_suffix(".spike.log")
    with log.open("wb") as out, subprocess.Popen(command, cwd=root, stdout=out, stderr=out) as spike:
        try:
            deadline = time.monotonic() + 30
            while "Listening for remote bitbang" not in log.read_text(encoding="utf-8", errors="replace"):
                if spike.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(f"o Spike não abriu o JTAG:\n{log.read_text(encoding='utf-8')}")
                time.sleep(0.1)
            yield
        finally:
            spike.kill()


def debug(programs: list[Program], variant: str) -> list[str]:
    """Depura os programas no Spike.

    Parameters
    ----------
    programs : list of Program
        Os programas.
    variant : str
        Chave de :data:`VARIANTS`.

    Returns
    -------
    list of str
        As falhas.
    """
    root = TESTS_ROOT
    freertos_atomics(root)
    platform = root / "Platform" / MODULAR / "platform.yaml"
    failures: list[str] = []
    for program in [p for p in programs if p.debugged(variant)]:
        expected = expected_line(root, program)
        try:
            elf = debug_build(root, program, variant)
            command = [
                "riscv-tools",
                "debug",
                str(elf),
                "--platform",
                str(platform),
                "--march",
                VARIANTS[variant].march(variant),
            ]
            command += ["--rust"] if program.language == "rust" else []
            command += ["--semihosting-dir", str(root / HOST_FILES)] if program.host_file else []
            command += [arg for line in debug_commands(program) for arg in ("-ex", line)]
            if program.threads:
                command += ["--target", "remote-bitbang", "--jtag-port", str(SPIKE_JTAG_PORT)]
            with threads_spike(root, elf, variant) if program.threads else nullcontext():
                output = run(command, root, timeout=DEBUG_TIMEOUT_SECONDS)
        except RuntimeError as error:
            failures.append(f"{variant} {program.name}: {error}")
            continue
        found = sorted(set(_RESULT.findall(output)))
        print(f"{variant} {program.name}: {found}")
        failures += check_session(program, output, expected)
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("sim", "debug"))
    parser.add_argument("--variant", action="append", choices=VARIANTS, help="repetível; sem ela, todas")
    parser.add_argument("--only", action="append", choices=[p.name for p in PROGRAMS], help="repetível")
    args = parser.parse_args(argv)
    chosen = [p for p in PROGRAMS if not args.only or p.name in args.only]
    action = simulate if args.action == "sim" else debug
    variants = args.variant or (VARIANTS if args.action == "sim" else DEBUG_VARIANTS)
    failures = [f for variant in variants for f in action(chosen, variant)]
    for failure in failures:
        print(f"FALHA {failure}")
    print(f"{args.action}: {len(failures)} falhas")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
