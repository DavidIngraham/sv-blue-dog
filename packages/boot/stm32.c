/* Candidate maintenance builds only. Provision and protect the supervisor
 * separately. Never call with the flash cache enabled or a swapped bank. */
#include "service.h"
#include <string.h>
#if defined(STM32WL33)
#include "stm32wl3x_hal_flash.h"
#include "stm32wl3x_hal_flash_ex.h"
#include "stm32wl3x_hal_uart.h"
#include "stm32wl3x_hal_iwdg.h"
enum { UNIT=4, TOTAL=256*1024, SLOT=94*1024, OFFSET=64*1024 };
#elif defined(STM32U575xx)
#include "stm32u5xx_hal_flash.h"
#include "stm32u5xx_hal_dma.h"
#include "stm32u5xx_hal_uart.h"
#include "stm32u5xx_hal_iwdg.h"
enum { UNIT=16, TOTAL=2048*1024, SLOT=896*1024, OFFSET=128*1024 };
#else
#error Unsupported boot target
#endif

static const uint32_t offsets[4] = {
    OFFSET,
#if defined(STM32WL33)
    OFFSET+SLOT,
#else
    TOTAL/2,
#endif
    TOTAL-2*FLASH_PAGE_SIZE, TOTAL-FLASH_PAGE_SIZE
};
_Static_assert(OFFSET%FLASH_PAGE_SIZE==0 && SLOT%FLASH_PAGE_SIZE==0, "partition alignment");
_Static_assert(OFFSET+2*SLOT+2*FLASH_PAGE_SIZE<=TOTAL, "partition overlap");

static const uint8_t *map_region(unsigned region) {
    return (const uint8_t *)(FLASH_BASE+offsets[region]);
}

static bool erase_region(unsigned region) {
    if (region>=4) return false;
    uint32_t error;
    FLASH_EraseInitTypeDef config = {0};
    config.TypeErase = FLASH_TYPEERASE_PAGES;
    config.NbPages = region<2 ? SLOT/FLASH_PAGE_SIZE : 1;
    config.Page = offsets[region]/FLASH_PAGE_SIZE;
#if defined(STM32U575xx)
    config.Banks = offsets[region]>=TOTAL/2 ? FLASH_BANK_2 : FLASH_BANK_1;
    config.Page %= (TOTAL/2)/FLASH_PAGE_SIZE;
    if (HAL_FLASH_Unlock()!=HAL_OK) return false;
#endif
    bool ok = HAL_FLASHEx_Erase(&config,&error)==HAL_OK;
#if defined(STM32U575xx)
    if (HAL_FLASH_Lock()!=HAL_OK) return false;
#endif
    return ok;
}

static bool program_region(unsigned region,uint32_t offset,const void *src,uint32_t n) {
    uint32_t limit = region<2 ? SLOT : 64;
    if (region>=4 || !n || offset>limit || n>limit-offset || (offset|n)%UNIT) return false;
    const uint8_t *dest = map_region(region)+offset;
#if defined(STM32U575xx)
    if (HAL_FLASH_Unlock()!=HAL_OK) return false;
#endif
    bool ok = true;
    for (uint32_t i=0; ok && i<n; i+=UNIT) {
        uint32_t words[UNIT/4];
        memcpy(words,(const uint8_t *)src+i,UNIT);
#if defined(STM32WL33)
        ok = HAL_FLASH_Program(FLASH_TYPEPROGRAM_WORD,(uint32_t)(dest+i),words[0])==HAL_OK;
#else
        ok = HAL_FLASH_Program(FLASH_TYPEPROGRAM_QUADWORD,(uint32_t)(dest+i),(uint32_t)words)==HAL_OK;
#endif
    }
#if defined(STM32U575xx)
    if (HAL_FLASH_Lock()!=HAL_OK) return false;
#endif
    return ok && !memcmp(dest,src,n);
}

static bool ready;
int bd_stm32_open(const bd_supervisor *supervisor, bd_layout_check check) {
    ready = false;
    if (!check || !check(FLASH_BASE, OFFSET, offsets, SLOT)) return -1;
    if (FLASH_SIZE!=TOTAL) return -1;
#if defined(STM32U575xx)
    if ((FLASH->OPTR & FLASH_OPTR_SWAP_BANK) || (ICACHE->CR & ICACHE_CR_EN)) return -1;
#endif
    const bd_port port = { .map=map_region, .erase=erase_region, .program=program_region,
                           .capacity=SLOT, .unit=UNIT };
    int slot = bd_open(&port,supervisor);
    ready = slot>=0;
    return slot;
}

int bd_stm32_poll(void *uart, uint32_t timeout_ms) {
    uint8_t request[BD_REQUEST], reply[BD_REPLY];
    if (!ready || !uart || !timeout_ms || timeout_ms==UINT32_MAX ||
        HAL_UART_Receive(uart,request,sizeof request,timeout_ms)!=HAL_OK) return -1;
    int trial = bd_request(request,reply);
    /* An activation reply can be lost. The armed watchdog owns the deadline. */
    (void)HAL_UART_Transmit(uart,reply,sizeof reply,timeout_ms);
    return trial;
}

bool bd_stm32_watchdog(uint32_t reload) {
    static bool started;
    if (started || !ready || !reload || reload>4095) return false;
    started = true;
    IWDG_HandleTypeDef dog = {0};
    dog.Instance = IWDG;
    dog.Init.Prescaler = IWDG_PRESCALER_256;
    dog.Init.Reload = reload;
    dog.Init.Window = IWDG_WINDOW_DISABLE;
    return HAL_IWDG_Init(&dog)==HAL_OK;
}

/* Signed payload reserves 896 bytes so the vector is 1 KiB aligned.
 * Limit initial stack to WL33 SRAM or the first 192 KiB of U575 SRAM1.
 * The platform owns interrupt teardown, VTOR, stack and privilege transition. */
uintptr_t bd_stm32_vector(void) {
    if (!ready) return 0;
    int slot = bd_verified_slot();
    if (slot<0) return 0;
    const uint8_t *p = map_region((unsigned)slot);
    uint32_t length, sp, pc;
    memcpy(&length,p+12,4);
    if (length<904) return 0;
    memcpy(&sp,p+1024,4);
    memcpy(&pc,p+1028,4);
#if defined(STM32WL33)
    const uint32_t top = 0x20008000u;
#else
    const uint32_t top = 0x20030000u;
#endif
    if ((sp&7) || sp<=0x20000000u || sp>top || !(pc&1) ||
        pc<(uintptr_t)p+1032 || pc>=(uintptr_t)p+128+length) return 0;
    return (uintptr_t)p+1024;
}
