#!/bin/sh
# Run from the checkout root. Object and per-function sizes exclude final linkage.
set -eu
out=build/analysis/n1/arm
mkdir -p "$out"
arm-none-eabi-gcc --version | head -1
build() {
    name=$1 cpu=$2 opt=$3 src=$4
    shift 4
    arm-none-eabi-gcc -std=c11 -mcpu="$cpu" -mthumb "$opt" -ffreestanding \
        -fstack-usage -Wall -Wextra -Werror "$@" -c "$src" -o "$out/$name.o"
    arm-none-eabi-size "$out/$name.o"
    arm-none-eabi-nm -u "$out/$name.o"
    cat "$out/$name.su"
}
build fixed cortex-m0plus -O3 projects/vessel/sensors/ais/firmware/receiver.c -DN1_FIXED_ONLY
build adaptive cortex-m0plus -O3 projects/vessel/sensors/ais/firmware/receiver.c
build lean_c cortex-m0plus -Os projects/vessel/sensors/ais/firmware/receiver.c -DN1_LEAN -fno-inline
build lean cortex-m0plus -Os projects/vessel/sensors/ais/firmware/receiver.c -DN1_LEAN -fno-inline -DN1_THUMB
build link cortex-m0plus -O3 projects/vessel/sensors/ais/firmware/link.c
build selector cortex-m0plus -Os libraries/boot/boot.c
build selector33 cortex-m33 -Os libraries/boot/boot.c
for mode in fixed adaptive lean_c lean; do
    arm-none-eabi-gcc -mcpu=cortex-m0plus -mthumb -nostartfiles -Wl,-Ttext=0x08000000,-e,n1_reset "$out/$mode.o" -o "$out/$mode.elf"
    arm-none-eabi-objcopy -O binary "$out/$mode.elf" "$out/$mode.bin"
    arm-none-eabi-nm "$out/$mode.elf" > "$out/$mode.sym"
    arm-none-eabi-size "$out/$mode.elf"
    flag=
    if [ "$mode" = fixed ]; then flag=-DN1_FIXED_ONLY; fi
    if [ "$mode" = lean ] || [ "$mode" = lean_c ]; then flag=-DN1_LEAN; fi
    echo '#include "projects/vessel/sensors/ais/firmware/receiver.h"
#include "libraries/boot/boot.h"
n1_receiver receiver_ram;
bd_boot selector_ram;' | arm-none-eabi-gcc -mcpu=cortex-m0plus -mthumb $flag -x c -c - -o "$out/$mode-state.o"
    arm-none-eabi-nm -S --radix=d "$out/$mode-state.o"
done
sha256sum projects/vessel/sensors/ais/firmware/receiver.[ch] projects/vessel/sensors/ais/firmware/link.[ch] libraries/boot/boot.[ch] "$0"

