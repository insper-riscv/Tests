// Entropia e leitura, que a libstdc++ puxa pelo std::random_device e a
// plataforma simulada não tem: as duas falham. Só a simulação liga este
// arquivo; na depuração o semihosting as fornece.
#include <errno.h>
#include <stddef.h>
#include <unistd.h>

int getentropy(void*, size_t) {
    errno = ENOSYS;
    return -1;
}

ssize_t read(int, void*, size_t) {
    errno = ENOSYS;
    return -1;
}
