ENTRY(reset)
MEMORY {
    FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 128K
    RAM (rwx) : ORIGIN = 0x20000000, LENGTH = 22K
    CCM (rw) : ORIGIN = 0x10000000, LENGTH = 10K
}
_ramtop = ORIGIN(CCM) + LENGTH(CCM);
SECTIONS {
    .text : { KEEP(*(.vectors)) *(.text*) *(.rodata*) } > FLASH
    .ARM.exidx : { *(.ARM.exidx*) } > FLASH
    .dma (NOLOAD) : { *(.dma) } > RAM
    .data : { . = ALIGN(4); _data = .; *(.data*) . = ALIGN(4); _edata = .; } > RAM AT>FLASH
    _load = LOADADDR(.data);
    .bss (NOLOAD) : { . = ALIGN(4); _bss = .; *(.bss*) *(COMMON) . = ALIGN(4); _endbss = .; } > RAM
    .calibration (NOLOAD) : { *(.calibration) _endcal = .; } > CCM
    ASSERT(_endcal + 4096 <= _ramtop, "less than 4K stack")
}
