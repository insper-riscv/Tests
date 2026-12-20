"""Testes da escolha de programas e dos comandos de cada variação da simulação."""

import tempfile
import unittest
from pathlib import Path

from tools.sim import variations


class VariationTests(unittest.TestCase):
    """A matriz de arquitetura, base e variação Z."""

    def tree(self, root: Path) -> None:
        sources = {
            "c/hello/src.c": "// RV32_EXT: M\n",
            "c/cond/src.c": "// RV32_EXT: M, Zicond\n",
            "c/trap-misaligned-ldst/src.c": "",
            "c/misaligned-crossing/src.c": "",
            "asm/low/src.S": "  addi x15, x0, 1  # a7 em comentario\n",
            "asm/high/src.S": "  addi x16, x0, 1\n",
            "asm/uart-tx/src.S": "",
        }
        for name, text in sources.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")

    def selected(self, arch: str, base: str, variation: str) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.tree(root)
            return variations.selected_programs(root, variations.excluded_programs(root, arch, base, variation))

    def test_misaligned_programs_follow_zicclsm(self) -> None:
        self.assertIn("trap-misaligned-ldst", self.selected("a", "i", "none"))
        self.assertNotIn("misaligned-crossing", self.selected("a", "i", "none"))
        self.assertIn("misaligned-crossing", self.selected("a", "i", "clsm"))
        self.assertNotIn("trap-misaligned-ldst", self.selected("a", "i", "clsm"))

    def test_base_e_and_caches_leave_programs_out(self) -> None:
        self.assertIn("high", self.selected("a", "i", "none"))
        self.assertEqual({"high", "cond"} & set(self.selected("a", "e", "none")), set())
        self.assertIn("low", self.selected("a", "e", "none"))
        self.assertNotIn("uart-tx", self.selected("d", "i", "fencei"))

    def test_commands_use_the_platform_of_the_architecture(self) -> None:
        for arch, folder in (("a", "src/test/internal-mem"), ("d", "src/test/board/de0-cv")):
            flat = [" ".join(c) for c in variations.commands(arch, "e", "fencei", "hello")]
            self.assertIn(f"--source Platform/{folder}/config.yaml", flat[0])
            self.assertIn(f"--platform {folder}/platform.yaml", flat[1])
            self.assertIn("rv32em_zicntr_zihpm_zifencei", flat[1])
            self.assertTrue(flat[-1].endswith("sim --only hello"))

    def test_summary_counts_the_verdicts(self) -> None:
        row = variations.summary_row("none", 1, "  PASS  a\n  FAIL  b\n  PASS  c\n")
        self.assertEqual(row, "| none | FAILED (exit 1) | 2 | 1 |")
