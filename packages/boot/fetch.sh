#!/bin/sh
# Optional cross-build dependencies. Run from the checkout root under Linux.
set -eu
base=build/analysis/boot/deps
mkdir -p "$base"
fetch() {
    dir="$base/$1"
    if [ -f "$dir/.revision" ] && [ "$(cat "$dir/.revision")" = "$3" ]; then return; fi
    test ! -e "$dir"
    curl -fsSL --retry 2 "https://codeload.github.com/$2/tar.gz/$3" -o "$base/$1.tar.gz"
    echo "$5  $base/$1.tar.gz" | sha256sum -c -
    mkdir -p "$dir"
    tar -xzf "$base/$1.tar.gz" -C "$dir" --strip-components=1 --wildcards "$4"
    echo "$3" > "$dir/.revision"
}
fetch wl STMicroelectronics/stm32wl3x-hal-driver 1807f9845c5b9bf391fb7a7a1f528bae8b45d0b0 '*/Inc/*' ecc3e83540dd13a95dcd9971c4c8d08c7dbe4de408059fbbccf74db6f130865d
fetch wld STMicroelectronics/cmsis-device-wl3 a6004c92d76c3ac3e2dc1ceed641a3fa8400ee52 '*/Include/*' 5d920bbb12003293ecbfe31f26ac0b6e2515c6e1c69545db0696be190b4c666e
fetch u5 STMicroelectronics/stm32u5xx-hal-driver 03fd3cd02bbe20db8a798af14d1818a9beb464bd '*/Inc/*' 9b676656e07889ef574a8c62b34617c06b4ecc943f7b2c7744f3ae921252a570
fetch u5d STMicroelectronics/cmsis-device-u5 624374fa1e21ca195d6f2102ac0caaa50d0ea4c8 '*/Include/*' 2acf79a2ae6a6773a2213ca61117febda7054c19682bf26b0b98ba5bd87b6354
fetch mono LoupVaillant/Monocypher 0d85f98c9d9b0227e42cf795cb527dff372b40a4 '*/src/*' 7339f8a4729d5339ad6df61ba11937f8d5d163ba5a49edf5fdf3d8717b73d1a9
fetch core ARM-software/CMSIS_5 2b7495b8535bdcb306dac29b9ded4cfb679d7e5c '*/CMSIS/Core/Include/*' 9f7f0080795b1635b82d9f7b084d37011866cd78365749997391ba0f9602f9fe
fetch tls Mbed-TLS/mbedtls e185d7fd85499c8ce5ca2a54f5cf8fe7dbe3f8df '*/[il]*/*' 052dccf3a404dce25a467c6fe044b0c858d609ace8e883b59e9dfd479fdd4528
