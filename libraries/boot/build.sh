#!/bin/sh
# Run from repository root after fetch.sh. Build relocatable objects for board integration.
set -eu
out=build/analysis/boot
dep=$out/deps
src=libraries/boot
mono=$dep/mono/src
tls=$dep/tls
for family in wl u5; do
    if [ "$family" = wl ]; then cpu=cortex-m0plus; device=STM32WL33
    else cpu=cortex-m33; device=STM32U575xx; fi
    dir=$out/$family
    mkdir -p "$dir"
    for c in "$src/boot.c" "$src/service.c" "$src/stm32.c" "$mono/monocypher.c" "$mono/optional/monocypher-ed25519.c" "$tls/library/sha256.c" "$tls/library/platform_util.c"; do
        flags=
        case "$c" in libraries/boot/*) flags="-Wall -Wextra -Werror";; esac
        arm-none-eabi-gcc -mcpu=$cpu -mthumb -std=c11 -Os -ffunction-sections -fdata-sections -fstack-usage $flags \
            -I"$src" '-DMBEDTLS_CONFIG_FILE="sha_config.h"' -D$device -I"$dep/$family/Inc" -I"$dep/${family}d/Include" -I"$dep/core/CMSIS/Core/Include" \
            -I"$mono" -I"$mono/optional" -I"$tls/include" -I"$tls/library" \
            -c "$c" -o "$dir/$(basename "$c").o"
    done
    arm-none-eabi-gcc -mcpu=$cpu -mthumb -nostdlib -r -Wl,--gc-sections,-u,bd_stm32_open,-u,bd_stm32_poll,-u,bd_local_confirm,-u,bd_stm32_watchdog,-u,bd_stm32_vector "$dir"/*.c.o -o "$dir/boot-port.o"
    arm-none-eabi-size "$dir/boot-port.o"
    arm-none-eabi-nm -u "$dir/boot-port.o"
done
