/* S1 D.3 STM32G431CBT6. TIM1 exclusively owned by the current loop.
 * Board startup supplies 80 MHz timer clock, GPIO clocks, PA8..10 AF6,
 * PA11/PB9 outputs and the independent interlock handshake. */
#include "stm32g431xx.h"
#include "s1.h"

static void inhibit(void) {
    GPIOB->BSRR = 1u << (9+16);   /* WAKE low asynchronously clears U5 */
    GPIOA->BSRR = 1u << (11+16);  /* ARM low */
    TIM1->BDTR &= ~TIM_BDTR_MOE;
    TIM1->CCR1 = TIM1->CCR2 = TIM1->CCR3 = 0;
    TIM1->EGR = TIM_EGR_UG;
}

void s1_tim1_configure(void) {
    RCC->APB2ENR |= RCC_APB2ENR_TIM1EN;
    (void)RCC->APB2ENR;
    inhibit();
    TIM1->CR1 = TIM_CR1_CMS_0 | TIM_CR1_ARPE;
    TIM1->PSC = 0;
    TIM1->RCR = 0;
    TIM1->ARR = S1_ARR;
    TIM1->CCMR1 = (6u<<4) | (6u<<12) | TIM_CCMR1_OC1PE | TIM_CCMR1_OC2PE;
    TIM1->CCMR2 = (6u<<4) | TIM_CCMR2_OC3PE;
    TIM1->CCER = TIM_CCER_CC1E | TIM_CCER_CC2E | TIM_CCER_CC3E;
    TIM1->BDTR = 0;
    TIM1->EGR = TIM_EGR_UG;
    TIM1->SR = 0;
    TIM1->CR1 |= TIM_CR1_CEN;
}

void s1_tim1_timeout(s1_state *s) {
    inhibit();
    s1_trip(s, S1_TIMER);
}

/* Call after the apex conversion, before the bottom update. Serialize with
 * timeout handling. The board layer owns the independent missing-IRQ timer. */
bool s1_tim1_cycle(s1_state *s, s1_frame frame) {
    s1_pwm result;
    uint32_t pf = GPIOF->IDR;
    frame.clear_n = (pf & 1u) != 0;
    frame.permit = (pf & 2u) != 0;
    frame.enabled = (GPIOA->IDR & (1u<<12)) != 0;
    if (!s1_step(s, &frame, &result)) {
        inhibit();
        return false;
    }
    if (!(TIM1->CR1 & TIM_CR1_DIR) || TIM1->ARR != S1_ARR ||
        TIM1->PSC != 0 || TIM1->CNT < 128u) {
        s1_tim1_timeout(s);
        return false;
    }
    TIM1->CR1 |= TIM_CR1_UDIS;
    TIM1->CCR1 = result.ticks[0];
    TIM1->CCR2 = result.ticks[1];
    TIM1->CCR3 = result.ticks[2];
    TIM1->CR1 &= ~TIM_CR1_UDIS;
    if (!(TIM1->CR1 & TIM_CR1_DIR) || !(GPIOA->IDR & (1u<<12)) ||
        (GPIOF->IDR & 3u) != 3u) {
        s1_tim1_timeout(s);
        return false;
    }
    TIM1->BDTR |= TIM_BDTR_MOE;
    return true;
}
