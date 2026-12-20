/* Static checks only. No replacement implementation of N1 is compiled. */
#include "receiver.h"
_Static_assert(sizeof(n1_receiver) <= 8192, "increase opaque test buffer");
_Static_assert(_Alignof(n1_receiver) <= 8, "increase test alignment");
