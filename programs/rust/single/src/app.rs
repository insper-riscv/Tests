//! O programa, sem `unsafe`.

#![forbid(unsafe_code)]

use core::ffi::CStr;

use matmul_kernel::{EXPECTED, Line, Matrix, N, checksum, fill, multiply_rows};

use crate::entry::print;

/// Calcula o produto e confere o resumo.
pub(crate) fn run() -> bool {
    let mut a: Matrix = [[0; N]; N];
    let mut b: Matrix = [[0; N]; N];
    let mut c: Matrix = [[0; N]; N];
    fill(&mut a, &mut b);
    multiply_rows(&a, &b, 0, &mut c); // [traced]
    let hash = checksum(&c);
    if let Ok(text) = CStr::from_bytes_until_nul(Line::new(hash).as_bytes()) {
        print(text);
    }
    hash == EXPECTED
}
