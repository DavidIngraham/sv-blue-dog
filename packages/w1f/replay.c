/* Host replay: little-endian packed frames prefixed by operation and swap bytes.
 * Write a fixed 52-byte observation for each frame, including failures. */
#include "wind.h"
#include <stdio.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

int main(void) {
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
#endif
    _Static_assert(sizeof(observation)==52,"host observation layout");
    reference ref={0};
    capture data;
    unsigned epoch=0;
    int op;
    while ((op=getchar())!=EOF) {
        int swap=getchar();
        if (swap==EOF || fread(&data,1,sizeof data,stdin)!=sizeof data) return 2;
        sequence s;
        begin(&s,(unsigned)swap,++epoch);
        for (unsigned j=0;j<SHOTS;++j) complete(&s,epoch,j,SAMPLES,0);
        observation out;
        evaluate(&ref,&data,&s,(unsigned)op,&out);
        if (fwrite(&out,sizeof out,1,stdout)!=1) return 3;
    }
    return ferror(stdin) || fflush(stdout)!=0;
}
