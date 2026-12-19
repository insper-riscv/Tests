// RV32_EXT: M, Zicsr
//
// Lê a primeira linha de um arquivo do computador por semihosting e a escreve
// como "file: ...". Só roda sob um depurador, que atende o semihosting.
#include <stddef.h>
#include <stdio.h>
#include <string.h>

// Escreve a linha lida.
static void show_line(const char* line, size_t length) {
    printf("file: %.*s\n", (int)length, line);
}

int main(void) {
    char line[64] = {0};
    FILE* file = fopen("host.txt", "r");
    if (file == nullptr) {
        return 1;
    }
    bool loaded = fgets(line, sizeof line, file) != nullptr;
    fclose(file);
    if (!loaded) {
        return 1;
    }
    show_line(line, strcspn(line, "\n"));
    return 0;
}
