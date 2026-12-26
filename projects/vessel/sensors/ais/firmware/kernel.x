/* Unicorn harness only, same emulated addresses as the C reference. */
ENTRY(n1_reset)
EXTERN(n1_radio_buffer)
SECTIONS {
    .text 0x08000000 : { *(.text .text.*) *(.rodata .rodata.*) }
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) }
}
