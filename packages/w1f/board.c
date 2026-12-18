/* W1F bench only. CMSIS device registers, HSI16, polling, no interrupts.
 * ADC1 IN13 and ADC2 IN16 from internal PGA1/PGA2. No attached actuators.
 * Do not enable the transmitter until rails, pin mapping and loads are checked. */
#include "stm32g431xx.h"
#include "wind.h"
#include <string.h>

#define PIN(n) (1u << (n))
#define CLEAR(mask) ((uint32_t)(mask) << 16)
#define RUN PIN(12)
#define TEN PIN(11)
#define MARK PIN(0)
#define LISTEN (PIN(5)|PIN(9))
#define ADDR (PIN(3)|PIN(4)|PIN(6)|PIN(7))
enum { CPU=80, SLOT=3000 };
static reference ref __attribute__((section(".calibration")));
static capture data;
static uint32_t dma[SAMPLES] __attribute__((section(".dma")));
static uint32_t serial;

static void quiet(void) {
    GPIOA->BSRR=CLEAR(RUN|TEN|MARK);
    GPIOB->BSRR=CLEAR(LISTEN);
    GPIOC->BSRR=CLEAR(PIN(13));
}

static void halt(void) {
    if (RCC->AHB2ENR & RCC_AHB2ENR_GPIOAEN) quiet();
    for (;;) __NOP();
}

static uint32_t now(void) { return TIM2->CNT; }
static void wait_us(uint32_t start, unsigned duration) {
    while (now()-start<duration) {}
}

static void mode(GPIO_TypeDef *p,unsigned bit,unsigned m) {
    p->MODER=(p->MODER & ~(3u<<(2*bit))) | m<<(2*bit);
}

static void alternate(unsigned bit,unsigned af) {
    unsigned shift=4*(bit%8);
    GPIOA->AFR[bit/8]=(GPIOA->AFR[bit/8]&~(15u<<shift))|(af<<shift);
    mode(GPIOA,bit,2);
}

static void configure(void) {
    SCB->CPACR |= 15u<<20;
    __DSB(); __ISB();
    RCC->APB1ENR1 |= RCC_APB1ENR1_PWREN | RCC_APB1ENR1_TIM2EN;
    RCC->AHB2ENR |= RCC_AHB2ENR_GPIOAEN|RCC_AHB2ENR_GPIOBEN|
        RCC_AHB2ENR_GPIOCEN|RCC_AHB2ENR_GPIOFEN|RCC_AHB2ENR_ADC12EN|RCC_AHB2ENR_DAC1EN;
    RCC->AHB1ENR |= RCC_AHB1ENR_DMA1EN|RCC_AHB1ENR_DMAMUX1EN;
    RCC->APB2ENR |= RCC_APB2ENR_TIM1EN|RCC_APB2ENR_TIM8EN|
        RCC_APB2ENR_USART1EN|RCC_APB2ENR_SYSCFGEN;
    PWR->CR3 |= PWR_CR3_UCPD_DBDIS;
    quiet();
    mode(GPIOA,12,1); mode(GPIOA,11,1); mode(GPIOA,0,1);
    mode(GPIOC,13,1); mode(GPIOF,0,1); mode(GPIOF,1,1);
    for (unsigned j=3;j<=9;++j) if (j!=8) mode(GPIOB,j,1);
    /* Leave SWD, BOOT and the absent compass untouched. */
    for (unsigned j=1;j<=6;++j) mode(GPIOA,j,3);
    mode(GPIOB,14,3);
    FLASH->ACR=FLASH_ACR_LATENCY_4WS|FLASH_ACR_ICEN|FLASH_ACR_DCEN;
    while ((FLASH->ACR & FLASH_ACR_LATENCY)!=FLASH_ACR_LATENCY_4WS) {}
    /* HSI16 / 2 * 20 / 2. Default voltage range 1. */
    RCC->PLLCFGR=RCC_PLLCFGR_PLLSRC_HSI|(1u<<RCC_PLLCFGR_PLLM_Pos)|
        (20u<<RCC_PLLCFGR_PLLN_Pos)|RCC_PLLCFGR_PLLREN;
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY)) {}
    RCC->CFGR=RCC_CFGR_SW_PLL;
    while ((RCC->CFGR & RCC_CFGR_SWS)!=RCC_CFGR_SWS_PLL) {}
    TIM2->PSC=CPU-1;
    TIM2->ARR=0xffffffffu;
    TIM2->EGR=TIM_EGR_UG;
    TIM2->CR1=TIM_CR1_CEN;
    alternate(9,7); alternate(10,7);
    USART1->BRR=694;
    USART1->CR1=USART_CR1_UE|USART_CR1_TE|USART_CR1_RE;
    alternate(7,6); alternate(8,6);
    /* Complementary TIM1 burst. TIM8 OC1REF produces one rising TRGO
     * per us. Hardware stops both trains even when servicing is late. */
    /* TIM1 enable TRGO -> TIM8 ITR0, trigger mode. Only TIM1 is
     * started by software. TIM8 keeps running after TIM1 stops. */
    TIM1->CR2=TIM_CR2_MMS_0;
    TIM8->SMCR=TIM_SMCR_SMS_2|TIM_SMCR_SMS_1;
    TIM1->ARR=1999; TIM1->CCR1=1000; TIM1->RCR=7;
    TIM1->CCMR1=6u<<TIM_CCMR1_OC1M_Pos;
    TIM1->CCER=TIM_CCER_CC1E|TIM_CCER_CC1NE;
    TIM1->BDTR=TIM_BDTR_MOE;
    TIM8->ARR=79; TIM8->CCR1=40; TIM8->RCR=SAMPLES-1;
    TIM8->CCMR1=7u<<TIM_CCMR1_OC1M_Pos;
    TIM8->CR2=4u<<TIM_CR2_MMS_Pos;
    TIM8->CCER=TIM_CCER_CC1E;
    TIM8->BDTR=TIM_BDTR_MOE;

}

static void analog_on(void) {
    DAC1->MCR=DAC_MCR_HFSEL_0;
    DAC1->CR=DAC_CR_EN1;
    DAC1->DHR12R1=2048;
    /* Internal output, PGA x8, VINM0 bias, VINP0 on PA1 and VINP1 on PB14. */
    unsigned pga=OPAMP_CSR_OPAMPINTEN|OPAMP_CSR_VMSEL_1|
        OPAMP_CSR_PGGAIN_3|OPAMP_CSR_PGGAIN_1|OPAMP_CSR_OPAMPxEN;
    OPAMP1->CSR=pga;
    OPAMP2->CSR=pga|OPAMP_CSR_VPSEL_0;
    ADC1->CR=ADC_CR_ADVREGEN;
    ADC2->CR=ADC_CR_ADVREGEN;
    ADC12_COMMON->CCR=ADC_CCR_CKMODE_1;
    wait_us(now(),50);
    ADC1->CR |= ADC_CR_ADCAL;
    ADC2->CR |= ADC_CR_ADCAL;
    while ((ADC1->CR|ADC2->CR)&ADC_CR_ADCAL) {}
    wait_us(now(),5);
    ADC12_COMMON->CCR=ADC_CCR_CKMODE_1|ADC_CCR_MDMA_1|ADC_CCR_DUAL_2|ADC_CCR_DUAL_1;
    ADC1->SMPR2=2u<<ADC_SMPR2_SMP13_Pos;
    ADC2->SMPR2=2u<<ADC_SMPR2_SMP16_Pos;
    ADC1->SQR1=13u<<ADC_SQR1_SQ1_Pos;
    ADC2->SQR1=16u<<ADC_SQR1_SQ1_Pos;
    ADC1->CFGR=(7u<<ADC_CFGR_EXTSEL_Pos)|ADC_CFGR_EXTEN_0;
    ADC2->CFGR=0;
    ADC2->CR |= ADC_CR_ADEN;
    ADC1->CR |= ADC_CR_ADEN;
    while (!(ADC1->ISR & ADC2->ISR & ADC_ISR_ADRDY)) {}
    DMAMUX1_Channel0->CCR=5;
    DMA1_Channel1->CPAR=(uintptr_t)&ADC12_COMMON->CDR;
}

static void analog_off(void) {
    ADC1->CR |= ADC_CR_ADDIS;
    ADC2->CR |= ADC_CR_ADDIS;
    uint32_t t=now();
    while ((ADC1->CR|ADC2->CR)&ADC_CR_ADEN) if (now()-t>100) halt();
    ADC1->CR=ADC_CR_DEEPPWD;
    ADC2->CR=ADC_CR_DEEPPWD;
    OPAMP1->CSR=0;
    OPAMP2->CSR=0;
    DAC1->CR=0;
}

static int fire(unsigned tx,unsigned swap,unsigned drive) {
    /* Disconnect all arms before changing addresses. */
    GPIOA->BSRR=CLEAR(RUN|TEN|MARK);
    GPIOB->BSRR=CLEAR(LISTEN);
    unsigned ab=(receiver(tx,0,swap)<<3)|(receiver(tx,1,swap)<<6);
    GPIOF->BSRR=tx|CLEAR(3u^tx);
    GPIOB->BSRR=ab|CLEAR(ADDR^ab);
    GPIOB->BSRR=LISTEN;
    GPIOA->BSRR=TEN;
    uint32_t start=now();
    TIM1->EGR=TIM_EGR_UG;
    TIM8->EGR=TIM_EGR_UG;
    DMA1_Channel1->CCR=0;
    DMA1->IFCR=DMA_IFCR_CGIF1;
    DMA1_Channel1->CMAR=(uintptr_t)dma;
    DMA1_Channel1->CNDTR=SAMPLES;
    DMA1_Channel1->CCR=DMA_CCR_MINC|DMA_CCR_MSIZE_1|DMA_CCR_PSIZE_1|
        DMA_CCR_PL_1|DMA_CCR_EN;
    ADC1->ISR=ADC_ISR_OVR|ADC_ISR_EOC|ADC_ISR_EOS;
    ADC2->ISR=ADC_ISR_OVR|ADC_ISR_EOC|ADC_ISR_EOS;
    ADC1->CR |= ADC_CR_ADSTART;
    wait_us(start,100);
    TIM8->CR1=TIM_CR1_OPM;
    TIM8->SR=0;
    TIM1->SR=0;
    GPIOA->BSRR=MARK|(drive ? RUN : 0);
    TIM1->CR1=TIM_CR1_OPM|TIM_CR1_CEN;
    while ((TIM1->CR1&TIM_CR1_CEN) && now()-start<330) {}
    GPIOA->BSRR=CLEAR(RUN|MARK|TEN);
    unsigned error=(TIM1->CR1&TIM_CR1_CEN)!=0;
    while ((TIM8->CR1&TIM_CR1_CEN) && now()-start<1300) {}
    wait_us(now(),3);
    error |= (TIM8->CR1&TIM_CR1_CEN)!=0;
    error |= !(TIM8->SR & TIM_SR_UIF) || !(TIM1->SR & TIM_SR_UIF);
    TIM8->CR1=0; TIM1->CR1=0;
    if (ADC1->CR & ADC_CR_ADSTART) ADC1->CR |= ADC_CR_ADSTP;
    while (ADC1->CR & ADC_CR_ADSTP) if (now()-start>1500) halt();
    DMA1_Channel1->CCR=0;
    GPIOB->BSRR=CLEAR(LISTEN);
    error |= DMA1_Channel1->CNDTR || !(DMA1->ISR&DMA_ISR_TCIF1) ||
        (DMA1->ISR&DMA_ISR_TEIF1) || ((ADC1->ISR|ADC2->ISR)&ADC_ISR_OVR);
    if (error) return 0;
    __DMB();
    memcpy(data.pair[tx],dma,sizeof data.pair[tx]);
    return 1;
}

static void send(const void *bytes,size_t n) {
    const uint8_t *p=bytes;
    while (n--) {
        while (!(USART1->ISR & USART_ISR_TXE)) {}
        USART1->TDR=*p++;
    }
}

static void run(unsigned cmd) {
    unsigned swap=cmd>=128 ? cmd&1 : (cmd>>4)&1;
    unsigned op=cmd>=128 ? STILL : cmd&15;
    observation out={.status=BAD_FRAME};
    sequence s;
    begin(&s,swap,++serial);
    uint32_t stamp=now();
    GPIOC->BSRR=PIN(13);
    analog_on();
    for (unsigned tx=0;tx<SHOTS;++tx) {
        unsigned slot=2000+tx*SLOT;
        wait_us(stamp,slot);
        unsigned bad=now()-stamp>slot+5 || !fire(tx,swap,op!=5);
        if (!complete(&s,serial,tx,SAMPLES,bad)) break;
    }
    quiet();
    analog_off();
    uint32_t start=DWT->CYCCNT;
    if (op<=STEP) evaluate(&ref,&data,&s,cmd>=128 ? cmd : op,&out);
    else if (s.next==SHOTS) out.status=DIAGNOSTIC;
    uint32_t cycles=DWT->CYCCNT-start;
    if (s.next!=SHOTS) ref.stage=0;
    if (op==MEASURE && cycles>6000u*CPU) {
        out.status |= BAD_FRAME;
        out.x=out.y=0;
    }
    uint32_t h[8]={0x31463157,serial,stamp,out.status|(cmd<<8),0,0,cycles,0};
    memcpy(h+4,&out.x,4); memcpy(h+5,&out.y,4);
    h[7]=checksum(h,28);
    send(h,sizeof h);
    if (op>=STEP && out.status==DIAGNOSTIC) {
        const void *payload=op==STEP ? (const void *)out.delay : (const void *)&data;
        unsigned n=op==STEP ? sizeof out.delay : sizeof data;
        uint32_t crc=checksum(payload,n);
        send(payload,n); send(&crc,4);
    }
}

static int receive(uint8_t *v) {
    uint32_t flags=USART1->ISR;
    if (flags&(USART_ISR_ORE|USART_ISR_FE|USART_ISR_NE|USART_ISR_PE)) {
        USART1->ICR=USART_ICR_ORECF|USART_ICR_FECF|USART_ICR_NECF|USART_ICR_PECF;
        USART1->RQR=USART_RQR_RXFRQ;
        return -1;
    }
    if (!(flags&USART_ISR_RXNE)) return 0;
    *v=(uint8_t)USART1->RDR;
    return 1;
}

/* LSI is untrimmed. Measure a 1024-tick span against TIM2 at stream
 * entry. Periodic hardware reload keeps processing time out of cadence.
 * PRIMASK stays set. Pending wake sources release WFI without an ISR. */
static unsigned ticks;

static unsigned counter(void) {
    unsigned a;
    do { a=LPTIM1->CNT; } while (a!=LPTIM1->CNT);
    return a;
}

static void reload(unsigned period) {
    RCC->APB1RSTR1 |= RCC_APB1RSTR1_LPTIM1RST;
    RCC->APB1RSTR1 &= ~RCC_APB1RSTR1_LPTIM1RST;
    LPTIM1->IER=LPTIM_IER_ARRMIE;
    LPTIM1->CR=LPTIM_CR_ENABLE;
    wait_us(now(),2);
    LPTIM1->ARR=period-1;
    uint32_t t=now();
    while (!(LPTIM1->ISR & LPTIM_ISR_ARROK)) if (now()-t>1000) halt();
    LPTIM1->ICR=LPTIM_ICR_ARROKCF|LPTIM_ICR_ARRMCF;
    LPTIM1->CR |= LPTIM_CR_CNTSTRT;
}

static void cadence(void) {
    RCC->CSR |= RCC_CSR_LSION;
    uint32_t t=now();
    while (!(RCC->CSR&RCC_CSR_LSIRDY)) if (now()-t>5000) halt();
    RCC->CCIPR=(RCC->CCIPR & ~RCC_CCIPR_LPTIM1SEL)|RCC_CCIPR_LPTIM1SEL_0;
    RCC->APB1ENR1 |= RCC_APB1ENR1_LPTIM1EN;
    reload(65536);
    t=now();
    while (counter()<2) if (now()-t>1000) halt();
    t=now();
    while (counter()<1026) if (now()-t>50000) halt();
    uint32_t span=now()-t;
    if (span<20000 || span>50000) halt();
    ticks=(1024000000u+span/2)/span;
    reload(ticks);
}

/* Stop 1 retains calibration and RAM. A falling edge on PA10 aborts
 * streaming even if the UART cannot decode the first byte after sleep. */
static int sleep_frame(void) {
    while (!(USART1->ISR & USART_ISR_TC)) {}
    EXTI->PR1=EXTI_PR1_PIF10;
    EXTI->FTSR1 |= EXTI_FTSR1_FT10;
    EXTI->IMR1 |= EXTI_IMR1_IM10;
    EXTI->IMR2 |= EXTI_IMR2_IM37;
    NVIC_ClearPendingIRQ(EXTI15_10_IRQn);
    NVIC_ClearPendingIRQ(LPTIM1_IRQn);
    NVIC_EnableIRQ(EXTI15_10_IRQn);
    NVIC_EnableIRQ(LPTIM1_IRQn);
    PWR->CR1=(PWR->CR1 & ~PWR_CR1_LPMS)|PWR_CR1_LPMS_STOP1;
    SCB->SCR |= SCB_SCR_SLEEPDEEP_Msk;
    unsigned before=counter();
    uint32_t start=now();
    unsigned late=(LPTIM1->ISR & LPTIM_ISR_ARRM) || before>ticks/2;
    if (!late && !(USART1->ISR & (USART_ISR_RXNE|USART_ISR_ORE|USART_ISR_FE|USART_ISR_NE)) &&
        !(EXTI->PR1 & EXTI_PR1_PIF10) && (GPIOA->IDR & PIN(10))) {
        __DSB(); __WFI(); __ISB();
    } else late=1;
    SCB->SCR &= ~SCB_SCR_SLEEPDEEP_Msk;
    NVIC_DisableIRQ(EXTI15_10_IRQn);
    NVIC_DisableIRQ(LPTIM1_IRQn);
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY)) {}
    RCC->CFGR=RCC_CFGR_SW_PLL;
    while ((RCC->CFGR & RCC_CFGR_SWS)!=RCC_CFGR_SWS_PLL) {}
    unsigned after=counter();
    unsigned elapsed=(after+ticks-before)%ticks;
    /* Estimate elapsed sleep from actual asynchronous counter reads. */
    TIM2->CNT=start+(uint32_t)(((uint64_t)elapsed*1000000u)/ticks);
    unsigned ok=!late && (LPTIM1->ISR & LPTIM_ISR_ARRM) &&
        !(EXTI->PR1 & EXTI_PR1_PIF10);
    LPTIM1->ICR=LPTIM_ICR_ARRMCF;
    EXTI->FTSR1 &= ~EXTI_FTSR1_FT10;
    EXTI->IMR1 &= ~EXTI_IMR1_IM10;
    return ok;
}

extern uint32_t _bss,_endbss,_ramtop,_data,_edata,_load;
void reset(void) {
    for (uint32_t *p=&_bss;p<&_endbss;) *p++=0;
    uint32_t *from=&_load;
    for (uint32_t *p=&_data;p<&_edata;) *p++=*from++;
    memset(&ref,0,sizeof ref);
    __disable_irq();
    configure();
    CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT=0;
    DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk;
    wait_us(now(),5);
    if (!DWT->CYCCNT) halt();
    unsigned state=0, cmd=0, stream=0;
    uint32_t last=0;
    for (;;) {
        uint8_t b;
        int got=receive(&b);
        if (got<0 || (state && now()-last>10000)) state=stream=0;
        if (got>0) {
            last=now();
            if (!state) { stream=0; state=b==0xa5; }
            else if (state==1) { cmd=b; state=2; }
            else {
                state=0;
                if ((cmd^b)!=255) continue;
                if (cmd>=128) { run(cmd); continue; }
                if ((cmd&~31u) || (cmd&15)>6) continue;
                if ((cmd&15)==6) {
                    if (ref.stage==2 && ref.swapped==(cmd>>4)) {
                        stream=(cmd&16)|MEASURE;
                        cadence();
                    }
                } else run(cmd);
            }
        }
        if (stream) {
            run(stream);
            if (!ref.stage || !sleep_frame()) {
                stream=0;
                USART1->RQR=USART_RQR_RXFRQ;
            }
        }
    }
}

/* Polling only. Route exceptions to the drive-off trap. */
__attribute__((section(".vectors"),used))
const uintptr_t vectors[16]={(uintptr_t)&_ramtop,(uintptr_t)reset,
    [2 ... 15]=(uintptr_t)halt};
