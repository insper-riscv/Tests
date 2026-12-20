// Liga o trace antes do main e o desliga no exit, pelo próprio hart, pelos
// registradores da Trace Control Interface. O trace sai pela ponte ATB, que o
// testbench grava. Só os programas do `traced.py` levam este arquivo, e as
// bases dos componentes vêm dele, por -D.
#include <stdint.h>

// Registrador de controle, o primeiro da janela de cada componente, e o de
// opções do codificador.
static constexpr uint32_t kControl = 0x000;
static constexpr uint32_t kFeatures = 0x008;

// Bits comuns de controle.
static constexpr uint32_t kActive = 1U << 0;
static constexpr uint32_t kEnable = 1U << 1;
static constexpr uint32_t kTracing = 1U << 2;
static constexpr uint32_t kEmpty = 1U << 3;

// trTeInstMode 6 (histórico de desvios), trTeInstStallEna, para nenhum pacote
// se perder, e uma sincronização a cada 2^8 pacotes.
static constexpr uint32_t kEncoderModes =
    (6U << 4) | (1U << 13) | (1U << 16) | (4U << 20);

// Uma leitura ou escrita de registrador MMIO.
static inline volatile uint32_t* Register(uint32_t base, uint32_t offset) {
    return (volatile uint32_t*)(uintptr_t)(base + offset);
}

// Espera um bit do registrador de controle ficar em 1.
static void WaitFor(uint32_t base, uint32_t bit) {
    while ((*Register(base, kControl) & bit) == 0) {
    }
}

// Liga um componente. A primeira escrita só o tira do reset, e as demais
// valem com ele ativo.
static void Enable(uint32_t base) {
    *Register(base, kControl) = kActive;
    WaitFor(base, kActive);
    *Register(base, kControl) = kActive | kEnable;
}

__attribute__((constructor)) static void StartTrace(void) {
    Enable(TRACE_FUNNEL_BASE);
    Enable(TRACE_ATB_BASE);
    *Register(TRACE_ENCODER_BASE, kControl) = kActive;
    WaitFor(TRACE_ENCODER_BASE, kActive);
    *Register(TRACE_ENCODER_BASE, kControl) = kActive | kEncoderModes;
    *Register(TRACE_ENCODER_BASE, kFeatures) = 0;
    *Register(TRACE_ENCODER_BASE, kControl) = kActive | kEncoderModes | kEnable;
    *Register(TRACE_ENCODER_BASE, kControl) =
        kActive | kEncoderModes | kEnable | kTracing;
}

__attribute__((destructor)) static void StopTrace(void) {
    *Register(TRACE_ENCODER_BASE, kControl) = kActive | kEncoderModes | kEnable;
    *Register(TRACE_ENCODER_BASE, kControl) = kActive | kEncoderModes;
    WaitFor(TRACE_ENCODER_BASE, kEmpty);
    *Register(TRACE_FUNNEL_BASE, kControl) = kActive;
    WaitFor(TRACE_FUNNEL_BASE, kEmpty);
    *Register(TRACE_ATB_BASE, kControl) = kActive;
    WaitFor(TRACE_ATB_BASE, kEmpty);
}
