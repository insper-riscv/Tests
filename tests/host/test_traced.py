"""Testes da preparação e das conferências dos programas com trace."""

import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tools.programs import traced

ROOT = Path(__file__).resolve().parents[2]


class TracedTests(unittest.TestCase):
    """Programas, linhas marcadas e config do trace."""

    def test_the_closing_programs_are_traced(self):
        names = {program.name for program in traced.traced_programs()}
        self.assertEqual(
            names,
            {
                "matmul-c",
                "matmul-cxx",
                "matmul-rust",
                "threads-pthread",
                "threads-c11",
                "threads-cxx",
                "threads-rust",
            },
        )

    def test_every_program_marks_its_own_source_and_the_kernel(self):
        for program in traced.traced_programs():
            with self.subTest(program=program.name):
                files = {name for name, _ in traced.marked_lines(ROOT, program)}
                self.assertEqual(len(files), 2)

    def test_a_source_without_a_mark_is_refused(self):
        program = traced.traced_programs()[0]
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(ROOT / "programs", Path(folder) / "programs")
            (Path(folder) / "programs" / program.source).write_text("int main(void) {}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                traced.marked_lines(Path(folder), program)

    def test_the_decoded_path_must_be_a_run_of_the_retired_one(self):
        retired = [0, 4, 8, 4, 8, 12]
        self.assertTrue(traced.executed([4, 8, 12], retired))
        self.assertFalse(traced.executed([4, 12], retired))
        self.assertFalse(traced.executed([], retired))

    def test_the_config_takes_the_window_positions_from_the_platform(self):
        config: dict[str, Any] = {
            "toolchain": {"cflags": [], "cxx_options": []},
            "paths": {"sources": []},
            "sim": {"env": {}},
        }
        data: dict[str, Any] = {"peripherals": {"CLINT": {}, **{name: {} for name in traced.WINDOWS}}}
        traced.add_trace(ROOT, config, data)
        self.assertEqual(config["sim"]["parameters"]["trace_te_index"], 1)
        self.assertEqual(config["sim"]["parameters"]["trace_atb_index"], 3)
        self.assertIn("programs/runtime/trace.c", config["paths"]["sources"])
        self.assertIn("-DTRACE_ENCODER_BASE=0xe1000000U", config["toolchain"]["cxx_options"])


if __name__ == "__main__":
    unittest.main()
