//! O que o ligador enxerga: o `main` e o tratador de `panic!`.

use core::ffi::c_int;
use core::panic::PanicInfo;

unsafe extern "C" {
    fn abort() -> !;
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
