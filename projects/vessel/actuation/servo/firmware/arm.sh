#!/bin/sh
# Build the S1 control archive for the G431. No unqualified startup or flash image.
set -eu
s=projects/vessel/actuation/servo/firmware
o=build/analysis/s1
mkdir -p "$o"
vendor=${CMSIS_DIR:-build/analysis/w1f/vendor}
flags="-std=c11 -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard -O2 -ffreestanding -fno-math-errno -fstack-usage -Wall -Wextra -Werror"
for unit in s1 tim1; do
    arm-none-eabi-gcc $flags -I"$vendor" -c "$s/$unit.c" -o "$o/$unit.o"
done
arm-none-eabi-ar rcs "$o/libs1.a" "$o/s1.o" "$o/tim1.o"
arm-none-eabi-gcc --version | head -1
arm-none-eabi-size "$o/libs1.a"
sha256sum "$s"/*.[ch] "$s/arm.sh" "$vendor"/*.h "$o/libs1.a" > "$o/arm.sha256"
