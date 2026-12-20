"""Testbench cocotb dos programas com trace.

Roda o teste da plataforma modular (``testbench.test_c_program``) e grava em ``TRACE_CAPTURE_DIR``, um arquivo por
programa, os bytes que a ponte ATB entrega e o endereço de cada instrução que o hart retira, pela RHTI que o
codificador recebe. É o caminho executado com que o trace decodificado é comparado.
"""

import os
from pathlib import Path
from typing import Any

import cocotb
from cocotb.triggers import ReadOnly, RisingEdge
from testbench import test_c_program

CAPTURE_DIR = Path(os.environ["TRACE_CAPTURE_DIR"])


async def capture(dut: Any, stream: bytearray) -> None:
    """Guarda os bytes aceitos pela ponte ATB."""
    while True:
        await RisingEdge(dut.pll_clk_idexmem)
        await ReadOnly()
        if dut.o_atvalid.value != 1:
            continue
        count = int(dut.o_atbytes.value) + 1
        data = dut.o_atdata.value
        # Os bytes acima de ATBYTES não têm valor definido.
        stream += bytes(int(data[8 * byte + 7 : 8 * byte]) for byte in range(count))


async def record(dut: Any, retired: list[int]) -> None:
    """Anota os endereços que o hart retira."""
    rhti = dut.inst_soc.rhti
    while True:
        await RisingEdge(dut.pll_clk_idexmem)
        await ReadOnly()
        if rhti.iretire.value == 1:
            retired.append(int(rhti.iaddr.value))


@cocotb.test()
async def traced_program(dut: Any) -> None:
    """Roda o programa e grava o trace e o executado, também quando ele falha."""
    stream = bytearray()
    retired: list[int] = []
    cocotb.start_soon(capture(dut, stream))
    cocotb.start_soon(record(dut, retired))
    try:
        await test_c_program.test_program.func(dut)
    finally:
        (CAPTURE_DIR / f"{test_c_program.TEST_NAME}.bin").write_bytes(stream)
        (CAPTURE_DIR / f"{test_c_program.TEST_NAME}.retired").write_text(" ".join(map(str, retired)))
