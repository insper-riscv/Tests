// RV32_EXT: M, Zicsr
//
// Lê a primeira linha de um arquivo do computador por semihosting e a escreve
// como "file: ...". Só roda sob um depurador, que atende o semihosting.
#include <array>
#include <cstddef>
#include <cstdio>
#include <cstring>

namespace {

// Escreve a linha lida.
void show_line(const char* line, std::size_t length) {
    std::printf("file: %.*s\n", static_cast<int>(length), line);
}

}  // namespace

int main() {
    std::array<char, 64> line{};
    std::FILE* file = std::fopen("host.txt", "r");
    if (file == nullptr) {
        return 1;
    }
    const bool loaded = std::fgets(line.data(), line.size(), file) != nullptr;
    std::fclose(file);
    if (!loaded) {
        return 1;
    }
    show_line(line.data(), std::strcspn(line.data(), "\n"));
    return 0;
}
