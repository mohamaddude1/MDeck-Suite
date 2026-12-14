/* Phase 12 fix2 R4/FLM native edge probe: NULL guards, cast
 * truncation, FLM map refusals, pacer timeout hand-back.
 * Compile: cc -I../include test_edge_probe.c ../src/mdeck_workers.c
 * (also under -fsanitize=address,undefined).  PC only. */
#include "mdeck_workers.h"
#include <stdio.h>

int main(void) {
    mdeck_plan plan;
    mw_clear clear;
    int64_t delay = 7, wait = -1;
    mw_flm_pacer p;
    mw_clear_init(&clear);
    /* R4: NULL clear / plan / delay_ms never dereferenced. */
    if (mw_clear_start(NULL, 0x12, 1, 1, 0, 0, 1, 1, 1, 1, 0,
                       &plan, &delay) != MW_INVALID) return 1;
    if (mw_clear_start(&clear, 0x12, 1, 1, 0, 0, 1, 1, 1, 1, 0,
                       NULL, &delay) != MW_INVALID) return 2;
    if (mw_clear_start(&clear, 0x12, 1, 1, 0, 0, 1, 1, 1, 1, 0,
                       &plan, NULL) != MW_INVALID) return 3;
    if (mw_clear_reply(NULL, 0, &plan, &delay) != MW_INVALID)
        return 4;
    /* FLM pacer NULLs; hand-back always allowed. */
    mw_flm_pacer_init(NULL, 250, 1000);
    mw_flm_pacer_init(&p, 250, 1000);
    if (mw_flm_pace_check(NULL, 0x43, 0, 0, &wait) != 0) return 5;
    if (mw_flm_pace_check(&p, 0x43, 0, 1, NULL) != 1) return 6;
    /* Car-proven map refusals: indicator/low/none on. */
    if (mw_flm_element_plan(0x43, 5, 100, &plan) != MW_INVALID)
        return 7;
    if (mw_flm_element_plan(0x43, 1, 100, &plan) != MW_INVALID)
        return 8;
    if (mw_flm_element_plan(0x43, 0, 100, NULL) != MW_INVALID)
        return 9;
    if (mw_flm_channel_plan(0x44, 8, 100, &plan) != MW_INVALID)
        return 10;
    if (mw_flm_channel_plan(0x44, 2, 100, &plan) != MW_INVALID)
        return 11;
    /* Timeout: stop hand-back + cooldown until 1300. */
    if (mw_flm_pace_timeout(&p, 0x43, 300, &plan) != 1300)
        return 12;
    if (plan.n != 1 || plan.actions[0].handback != 1) return 13;
    if (mw_flm_pace_check(&p, 0x43, 1000, 0, &wait) != 0 ||
        wait != 300) return 14;
    if (mw_flm_pace_check(&p, 0x43, 1300, 0, &wait) != 1)
        return 15;
    /* Phase 14: abandon NULLs + idle abandon invalid. */
    if (mw_clear_abandon(NULL, &plan, &delay) != MW_INVALID)
        return 16;
    if (mw_clear_abandon(&clear, NULL, &delay) != MW_INVALID)
        return 17;
    if (mw_clear_abandon(&clear, &plan, NULL) != MW_INVALID)
        return 18;
    if (mw_clear_abandon(&clear, &plan, &delay) != MW_INVALID)
        return 19;
    /* Phase 14: pacer config clamp + timeout saturation. */
    mw_flm_pacer_init(&p, 999999999, -5);
    if (p.min_toggle_ms != 250 || p.cooldown_ms != 1000)
        return 20;
    mw_flm_pacer_init(&p, 250, 1000);
    { int i; for (i = 0; i < 1005; i++)
        mw_flm_pace_timeout(&p, 0x44, i * 10000, &plan); }
    if (p.timeouts[1] != 1000) return 21;
    /* Phase 14: implausible twin bank is silent, named. */
    { int64_t out[5];
      mw_twin_boost(-500000, 100000, 0, 0, 0, 0, 3000, out);
      if (out[0] != 1 || out[3] != 0x12) return 22;
      mw_twin_boost(100000, 100000, 0, 0, 0, 0, 60001, out);
      if (out[0] != 2) return 23; }
    printf("native edge probe OK\n");
    return 0;
}
