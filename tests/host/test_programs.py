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


class ProgramTests(unittest.TestCase):
    """Os programas base."""

    def test_the_expected_value_is_the_one_of_the_three_languages(self) -> None:
        line = f"matmul 0x{matmul_checksum():08x}"
        self.assertEqual(programs.expected_line(ROOT), line)
        rust = (ROOT / "programs/rust/kernel/src/lib.rs").read_text(encoding="utf-8")
        digits = f"{matmul_checksum():08x}"
        self.assertIn(f"0x{digits[:4]}_{digits[4:]}", rust)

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
        names = [[p.name for p in group] for group in programs.groups(list(programs.PROGRAMS))]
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
