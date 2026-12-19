// Ganchos que o kernel do FreeRTOS exige do programa: a falta de pilha ou de
// memória termina com um código próprio, em vez de travar.
#include <stdlib.h>

#include "FreeRTOS.h"
#include "task.h"

void vApplicationStackOverflowHook(TaskHandle_t, char*) { _Exit(5); }

void vApplicationMallocFailedHook(void) { _Exit(4); }
