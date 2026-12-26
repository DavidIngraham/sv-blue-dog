/* STM32G431CBT6 standalone bench image. DMA never addresses CCM. */
MEMORY
{
 FLASH : ORIGIN = 0x08000000, LENGTH = 128K
 RAM : ORIGIN = 0x20000000, LENGTH = 22K
 CCM : ORIGIN = 0x10000000, LENGTH = 10K
}
_stack_start = ORIGIN(CCM) + LENGTH(CCM);
_stack_end = ORIGIN(CCM);
