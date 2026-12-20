/* U575ZI link fixture. Restrict allocation to SRAM1. */
MEMORY {
 FLASH : ORIGIN = 0x08000000, LENGTH = 2048K
 RAM : ORIGIN = 0x20000000, LENGTH = 192K
}
_stack_start = ORIGIN(RAM) + LENGTH(RAM);
/* Both U575ZI bench images, never a map for another MCU. The 48 KiB
   minimum is a software regression budget, not measured worst-case stack. */
_bench_stack_bytes = 48K;
ASSERT(_stack_end + _bench_stack_bytes <= _stack_start, "48 KiB bench stack allowance exhausted")
