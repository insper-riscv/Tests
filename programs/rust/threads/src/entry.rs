//! O que o ligador enxerga: o `main` e o tratador de `panic!`.

use core::ffi::c_int;
use core::panic::PanicInfo;

/// Roda como a primeira thread, por `-Wl,--wrap=main`.
// SAFETY: é o único símbolo `main` do programa.
#[unsafe(no_mangle)]
extern "C" fn main() -> c_int {
    c_int::from(!crate::app::run())
}

#[panic_handler]
fn panic(_info: &PanicInfo<'_>) -> ! {
    freertos_threads::abort()
}
