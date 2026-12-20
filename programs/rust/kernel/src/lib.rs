//! Produto de matrizes que os programas base calculam, o mesmo de `programs/include/matmul.h`.

#![no_std]
#![forbid(unsafe_code)]

use core::fmt::Write;

/// Lado das matrizes.
pub const N: usize = 16;
/// Resumo FNV-1a (palavra a palavra) do produto.
pub const EXPECTED: u32 = 0xbcc7_75c5;

/// Uma matriz N por N.
pub type Matrix = [[i32; N]; N];

/// Preenche os dois operandos no lugar, sem cópias na pilha.
pub fn fill(a: &mut Matrix, b: &mut Matrix) {
    for (row, (left, right)) in a.iter_mut().zip(b.iter_mut()).enumerate() {
        for (col, (first, second)) in left.iter_mut().zip(right.iter_mut()).enumerate() {
            *first = index(row) + index(col) + 1;
            *second = index(row) * 3 - index(col) * 2;
        }
    }
}

/// Calcula em `rows` as linhas do produto a partir da linha `first`.
pub fn multiply_rows(a: &Matrix, b: &Matrix, first: usize, rows: &mut [[i32; N]]) {
    for (offset, out) in rows.iter_mut().enumerate() {
        let row = first + offset;
        for (col, cell) in out.iter_mut().enumerate() {
            let mut sum = 0_i32;
            for k in 0..N {
                sum = sum.wrapping_add(a[row][k].wrapping_mul(b[k][col])); // [traced]
            }
            *cell = sum; // [traced]
        }
    }
}

/// Resume o produto numa palavra.
#[must_use]
pub fn checksum(c: &Matrix) -> u32 {
    let mut hash = 2_166_136_261_u32;
    for row in c {
        for &cell in row {
            hash = (hash ^ cell.cast_unsigned()).wrapping_mul(16_777_619);
        }
    }
    hash
}

/// A linha `matmul 0x........` terminada em zero, como a que o C imprime.
#[derive(Debug, Default)]
pub struct Line {
    bytes: [u8; 24],
    length: usize,
}

impl Line {
    /// Monta a linha de um resumo.
    #[must_use]
    pub fn new(hash: u32) -> Self {
        let mut line = Self::default();
        if write!(line, "matmul 0x{hash:08x}").is_err() {
            line.length = 0;
            line.bytes[0] = 0;
        }
        line
    }

    /// Os bytes da linha, com o zero final.
    #[must_use]
    pub fn as_bytes(&self) -> &[u8] {
        &self.bytes
    }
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

/// Índice de uma matriz como valor.
fn index(value: usize) -> i32 {
    i32::try_from(value).unwrap_or_default()
}
