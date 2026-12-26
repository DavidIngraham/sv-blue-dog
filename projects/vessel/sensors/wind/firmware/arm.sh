#!/bin/sh
# Run from repository root. See README for pinned CMSIS header preparation.
set -eu
o=build/analysis/w1f
s=projects/vessel/sensors/wind/firmware
arm-none-eabi-gcc --version | head -1
arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard \
    -std=gnu11 -O2 -fno-math-errno -ffreestanding -fstack-usage -ffunction-sections \
    -Wall -Wextra -Werror -I"$o/vendor" -nostartfiles -Wl,--gc-sections,-Map="$o/w1f.map" \
    -T "$s/w1f.ld" "$s/board.c" "$s/wind.c" -lm -lc -lgcc -o "$o/w1f.elf"
arm-none-eabi-objcopy -O binary "$o/w1f.elf" "$o/w1f.bin"
arm-none-eabi-size "$o/w1f.elf"
arm-none-eabi-nm "$o/w1f.elf" > "$o/w1f.sym"
sha256sum "$s"/wind.[ch] "$s/board.c" "$s/w1f.ld" "$s/arm.sh" "$o/w1f.bin" "$o"/vendor/cmsis*.h "$o"/vendor/core_cm4.h "$o"/vendor/mpu_armv7.h "$o"/vendor/stm32g431xx.h "$o"/vendor/system_stm32g4xx.h > "$o/arm.sha256"
