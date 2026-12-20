/* Emulator ABI only. No vector table, initialized static data or board map. */
ENTRY(n1_queue_reset)
EXTERN(n1_half n1_pop n1_heartbeat)
SECTIONS {
    .text 0x08000000 : { *(.text .text.*) *(.rodata .rodata.*) }
    .data : { *(.data .data.*) *(.bss .bss.*) }
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) }
}
ASSERT(SIZEOF(.data) == 0, "N1 probe expects all state in supplied SRAM")
