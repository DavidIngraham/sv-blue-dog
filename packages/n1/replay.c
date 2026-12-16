/* Host-only adapter. Read little-endian signed I,Q pairs and emit received
 * channel, detection sample and hex payload for the software regression. */
#include "receiver.h"
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

static void report(void *unused, unsigned channel, uint32_t index,
                   const uint8_t *data, size_t size) {
    (void)unused;
    printf("%u %lu ", channel, (unsigned long)index);
    for (size_t i = 0; i < size; ++i) printf("%02x", data[i]);
    putchar('\n');
}

int main(int argc, char **argv) {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
#endif
    n1_receiver rx;
    n1_reset(&rx);
    int16_t data[1024];
    size_t block = argc > 1 ? strtoul(argv[1], NULL, 10) : 512;
    size_t reset = argc > 2 ? strtoul(argv[2], NULL, 10) : 0;
    unsigned cut = argc > 3 ? (unsigned)strtoul(argv[3], NULL, 10) : 2;
    if (!block || block > 512) return 2;
    size_t n;
    while ((n = fread(data, 1, 4 * block, stdin))) {
        if (reset && rx.samples == reset) {
            n1_reset(&rx);
            reset = 0;
        }
        if (!n1_radio_buffer(&rx,cut,(const uint8_t *)data,n,report,NULL)) return 3;
    }
    return ferror(stdin) || reset ? 1 : 0;
}
