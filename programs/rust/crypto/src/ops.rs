//! As instruções de Zbc e Zbk*, uma função por instrução. As funções de `core::arch` para elas não são
//! estáveis, então cada uma é um `asm!`; o programa é compilado com as extensões em `-Ctarget-feature`.

use core::arch::asm;

/// Define a função de uma instrução de dois operandos.
macro_rules! binary {
    ($(#[$doc:meta])* $name:ident, $mnemonic:literal) => {
        $(#[$doc])*
        pub(crate) fn $name(first: u32, second: u32) -> u32 {
            let result: u32;
            // SAFETY: a instrução só lê os dois registradores e escreve o de destino.
            unsafe {
                asm!(
                    concat!($mnemonic, " {out}, {first}, {second}"),
                    out = lateout(reg) result,
                    first = in(reg) first,
                    second = in(reg) second,
                    options(pure, nomem, nostack),
                );
            }
            result
        }
    };
}

/// Define a função de uma instrução de um operando.
macro_rules! unary {
    ($(#[$doc:meta])* $name:ident, $mnemonic:literal) => {
        $(#[$doc])*
        pub(crate) fn $name(value: u32) -> u32 {
            let result: u32;
            // SAFETY: a instrução só lê um registrador e escreve o de destino.
            unsafe {
                asm!(
                    concat!($mnemonic, " {out}, {value}"),
                    out = lateout(reg) result,
                    value = in(reg) value,
                    options(pure, nomem, nostack),
                );
            }
            result
        }
    };
}

binary!(
    /// Parte baixa do produto sem transporte.
    clmul,
    "clmul"
);
binary!(
    /// Parte alta do produto sem transporte.
    clmulh,
    "clmulh"
);
binary!(
    /// Produto sem transporte, bits 62 a 31.
    clmulr,
    "clmulr"
);
binary!(
    /// Troca cada grupo de 4 bits de `second` pelo grupo de `first` que ele indica.
    xperm4,
    "xperm4"
);
binary!(
    /// Troca cada byte de `second` pelo byte de `first` que ele indica.
    xperm8,
    "xperm8"
);
binary!(
    /// Junta as metades baixas dos dois operandos.
    pack,
    "pack"
);
binary!(
    /// Junta os bytes baixos dos dois operandos.
    packh,
    "packh"
);
unary!(
    /// Inverte os bits de cada byte.
    brev8,
    "brev8"
);
unary!(
    /// Intercala as duas metades.
    zip,
    "zip"
);
unary!(
    /// Desfaz o `zip`.
    unzip,
    "unzip"
);
