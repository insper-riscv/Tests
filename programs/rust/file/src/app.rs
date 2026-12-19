//! O programa, sem `unsafe`.

#![forbid(unsafe_code)]

use crate::semihosting::{File, write_str};

/// Escreve a linha lida.
fn show_line(line: &str, length: usize) {
    write_str("file: ");
    write_str(&line[..length]);
    write_str("\n");
}

/// Lê o arquivo e escreve a primeira linha dele.
pub(crate) fn run() -> bool {
    let mut buffer = [0_u8; 64];
    let Some(mut file) = File::open(c"host.txt") else {
        return false;
    };
    let count = file.read(&mut buffer);
    let Ok(text) = core::str::from_utf8(&buffer[..count]) else {
        return false;
    };
    let Some(line) = text.lines().next() else {
        return false;
    };
    show_line(line, line.len());
    true
}
