//! Lê a primeira linha de um arquivo do computador por semihosting e a escreve como `file: ...`. Só roda sob um
//! depurador, que atende o semihosting. O módulo `semihosting` é o do `riscv-tools debug-semihosting`.

#![no_std]

mod app;
mod entry;
pub mod semihosting;
