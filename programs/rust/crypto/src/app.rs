//! O programa, sem `unsafe`.

#![forbid(unsafe_code)]

use core::ffi::CStr;
use core::fmt::Write;
use core::hint::black_box;

use crate::entry::print;
use crate::ops::{brev8, clmul, clmulh, clmulr, pack, packh, unzip, xperm4, xperm8, zip};

/// Operandos testados.
const ROUNDS: usize = 32;
/// Resumo esperado, o mesmo do programa em C++.
const EXPECTED: u32 = 0xf5d4_894e;

/// Próximo operando (xorshift de 32 bits).
fn next(mut state: u32) -> u32 {
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    state
}

/// A linha do resumo, terminada em zero.
#[derive(Default)]
struct Line {
    bytes: [u8; 24],
    length: usize,
}

impl Write for Line {
    fn write_str(&mut self, text: &str) -> core::fmt::Result {
        let end = self.length + text.len();
        // O último byte fica para o zero que termina a string.
        let target = self
            .bytes
            .get_mut(self.length..end)
            .filter(|_| end < 24)
            .ok_or(core::fmt::Error)?;
        target.copy_from_slice(text.as_bytes());
        self.length = end;
        Ok(())
    }
}

/// Calcula o resumo das instruções e o confere.
pub(crate) fn run() -> bool {
    let mut state = black_box(0x1234_5678_u32);
    let mut hash = 2_166_136_261_u32;
    for _ in 0..ROUNDS {
        let a = next(state);
        let b = next(a);
        state = b;
        let results = [
            clmul(a, b),
            clmulh(a, b),
            clmulr(a, b),
            brev8(a),
            zip(a),
            unzip(a),
            xperm4(a, b),
            // Índices de 0 a 7: metade deles fora da palavra, que dá zero.
            xperm8(a, b & 0x0707_0707),
            pack(a, b),
            packh(a, b),
        ];
        for value in results {
            hash = (hash ^ value).wrapping_mul(16_777_619);
        }
    }
    let mut line = Line::default();
    if write!(line, "crypto 0x{hash:08x}").is_ok()
        && let Ok(text) = CStr::from_bytes_until_nul(&line.bytes)
    {
        print(text);
    }
    hash == EXPECTED
}
