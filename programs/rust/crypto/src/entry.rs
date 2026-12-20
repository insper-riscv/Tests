//! O que o ligador enxerga: o `main`, o `puts` da picolibc e o tratador de `panic!`.

use core::ffi::{CStr, c_char, c_int};
use core::panic::PanicInfo;

unsafe extern "C" {
    fn puts(text: *const c_char) -> c_int;
    fn abort() -> !;
}

/// Escreve uma linha na saída da picolibc.
pub(crate) fn print(text: &CStr) {
    // SAFETY: `text` é uma string terminada em zero, que o `puts` só lê.
    unsafe {
        puts(text.as_ptr());
    }
}

/// O `main` do programa.
// SAFETY: é o único símbolo `main` do programa.
#[unsafe(no_mangle)]
extern "C" fn main() -> c_int {
    c_int::from(!crate::app::run())
}

#[panic_handler]
fn panic(_info: &PanicInfo<'_>) -> ! {
    // SAFETY: `abort` não tem pré-condição.
    unsafe { abort() }
}
