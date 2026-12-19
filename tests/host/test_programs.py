"""Testes da preparação e das conferências dos programas base."""

import tempfile
import unittest
from pathlib import Path

from tools.programs import programs

ROOT = Path(__file__).resolve().parents[2]


def matmul_checksum() -> int:
    """O resumo do produto, calculado sem o processador."""
    size = 16
    a = [[row + col + 1 for col in range(size)] for row in range(size)]
    b = [[row * 3 - col * 2 for col in range(size)] for row in range(size)]
    value = 2166136261
    for row in range(size):
        for col in range(size):
            cell = sum(a[row][k] * b[k][col] for k in range(size))
            value = ((value ^ (cell & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return value


def carryless_product(a: int, b: int) -> int:
    """O produto sem transporte de 64 bits."""
    result = 0
    for bit in range(32):
        if b >> bit & 1:
            result ^= a << bit
    return result


def reverse_byte_bits(a: int) -> int:
    """O ``brev8``."""
    return int.from_bytes(bytes(int(f"{x:08b}"[::-1], 2) for x in a.to_bytes(4, "little")), "little")


def interleave(a: int) -> int:
    """O ``zip``."""
    return sum((a >> i & 1) << 2 * i | (a >> (i + 16) & 1) << (2 * i + 1) for i in range(16))


def deinterleave(a: int) -> int:
    """O ``unzip``."""
    return sum((a >> 2 * i & 1) << i | (a >> (2 * i + 1) & 1) << (i + 16) for i in range(16))


def permute(a: int, b: int, width: int) -> int:
    """O ``xperm4`` e o ``xperm8``."""
    mask = (1 << width) - 1
    result = 0
    for lane in range(32 // width):
        index = b >> lane * width & mask
        if index * width < 32:
            result |= (a >> index * width & mask) << lane * width
    return result


def crypto_checksum() -> int:
    """O resumo das instruções de Zbc e Zbk*, calculado sem o processador."""
    state = 0x12345678
    value = 2166136261

    def step(word: int) -> int:
        word ^= word << 13 & 0xFFFFFFFF
        word ^= word >> 17
        return word ^ (word << 5 & 0xFFFFFFFF)

    for _ in range(32):
        a = step(state)
        b = step(a)
        state = b
        product = carryless_product(a, b)
        results = (
            product & 0xFFFFFFFF,
            product >> 32,
            product >> 31 & 0xFFFFFFFF,
            reverse_byte_bits(a),
            interleave(a),
            deinterleave(a),
            permute(a, b, 4),
            permute(a, b & 0x07070707, 8),
            (a & 0xFFFF) | (b & 0xFFFF) << 16,
            (a & 0xFF) | (b & 0xFF) << 8,
        )
        for result in results:
            value = ((value ^ result) * 16777619) & 0xFFFFFFFF
    return value


class ProgramTests(unittest.TestCase):
    """Os programas base."""

    def test_the_expected_value_is_the_one_of_the_three_languages(self) -> None:
        line = f"matmul 0x{matmul_checksum():08x}"
        self.assertEqual(programs.expected_line(ROOT), line)
        rust = (ROOT / "programs/rust/kernel/src/lib.rs").read_text(encoding="utf-8")
        digits = f"{matmul_checksum():08x}"
        self.assertIn(f"0x{digits[:4]}_{digits[4:]}", rust)

    def test_the_crypto_programs_expect_the_reference_value(self) -> None:
        digits = f"{crypto_checksum():08x}"
        cxx = (ROOT / "programs/single/crypto-cxx/src.cpp").read_text(encoding="utf-8")
        rust = (ROOT / "programs/rust/crypto/src/app.rs").read_text(encoding="utf-8")
        self.assertIn(f"0x{digits}", cxx)
        self.assertIn(f"0x{digits[:4]}_{digits[4:]}", rust)

    def test_the_crypto_programs_run_only_where_the_hardware_has_the_extensions(self) -> None:
        crypto = [p for p in programs.PROGRAMS if p.name.startswith("crypto-")]
        self.assertEqual([p.simulated("rv32imb") for p in crypto], [True, True])
        self.assertEqual([p.simulated("rv32im") or p.debugged("rv32im") for p in crypto], [False, False])
        for extension in ("zbc", "zbkb", "zbkx"):
            self.assertIn(extension, programs.VARIANTS["rv32imb"].profile)

    def test_the_file_programs_only_run_under_the_debugger(self) -> None:
        files = [p for p in programs.PROGRAMS if p.host_file]
        self.assertEqual([p.language for p in files], ["c", "cxx", "rust"])
        self.assertEqual([p.simulated("rv32im") for p in files], [False] * 3)
        self.assertEqual([p.debugged("rv32im") for p in files], [True] * 3)
        line = programs.expected_line(ROOT, files[0])
        self.assertEqual(line, "file: read from the host computer")
        self.assertEqual(programs.debug_commands(files[0])[:3], ["break show_line", "continue", "print length"])

    def test_every_program_has_its_source(self) -> None:
        for program in programs.PROGRAMS:
            self.assertTrue((ROOT / "programs" / program.source).exists(), program.name)

    def test_the_variant_rewrites_the_extensions_of_the_header(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            source = work / "programs/single/matmul-c/src.c"
            source.parent.mkdir(parents=True)
            source.write_text("// RV32_EXT: M, Zicsr\nint x;\n", encoding="utf-8")
            programs.stage_sources(work, [programs.PROGRAMS[0], programs.PROGRAMS[2]], "rv32imc", "out")
            copy = (work / "out/matmul-c/src.c").read_text(encoding="utf-8")
            stub = (work / "out/matmul-rust/src.c").read_text(encoding="utf-8")
        self.assertEqual(copy, "// RV32_EXT: M, C, Zicsr\nint x;\n")
        self.assertTrue(stub.startswith("// RV32_EXT: M, C, Zicsr\n"))

    def test_groups_do_not_mix_the_rust_libraries(self) -> None:
        simulated = [p for p in programs.PROGRAMS if p.simulated("rv32im")]
        names = [[p.name for p in group] for group in programs.groups(simulated)]
        self.assertIn(["matmul-rust"], names)
        self.assertIn(["threads-rust"], names)
        self.assertIn(["matmul-c", "matmul-cxx"], names)
        self.assertIn(["threads-pthread", "threads-c11", "threads-cxx"], names)

    def test_only_the_threaded_config_links_the_kernel(self) -> None:
        single = programs.sim_config([programs.PROGRAMS[0]], "out", None)
        threads = programs.sim_config([programs.PROGRAMS[3]], "out", None)
        self.assertNotIn("-Wl,--wrap=main", single["toolchain"]["cflags"])
        self.assertIn("-Wl,--wrap=main", threads["toolchain"]["cxx_options"])
        self.assertIn(f"{programs.KERNEL}/tasks.c", threads["paths"]["sources"])
        self.assertEqual(threads["toolchain"]["threads"], "posix")

    def test_a_session_without_the_breakpoint_fails(self) -> None:
        program = programs.PROGRAMS[0]
        good = "Breakpoint 1, multiply_rows\n$1 = 0\n#1 main ()\nmatmul 0xbcc775c5\n"
        self.assertEqual(programs.check_session(program, good, "matmul 0xbcc775c5"), [])
        self.assertEqual(len(programs.check_session(program, "", "matmul 0xbcc775c5")), 4)

    def test_the_march_of_each_variant_carries_zicsr(self) -> None:
        marches = [variant.march(name) for name, variant in programs.VARIANTS.items()]
        self.assertEqual(marches, ["rv32im_zicsr", "rv32imc_zicsr", "rv32imb_zicsr", "rv32im_zicsr_zce"])

    def test_the_threaded_session_also_stops_on_an_exception(self) -> None:
        threaded = programs.debug_commands(programs.PROGRAMS[3])
        self.assertIn("break freertos_risc_v_application_exception_handler", threaded)
        self.assertEqual(threaded[-2:], ["break _exit", "continue"])
