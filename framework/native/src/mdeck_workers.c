/* Phase 9 workers implementation. Mirror of mdeck/workers.py.
 * Integer arithmetic only (milli-units) so C/Python parity is exact. */
#include "mdeck_workers.h"
#include <string.h>
#include <limits.h>

enum { DME_R = 0x12, DME_L = 0x13, DSC = 0x29, BDC = 0x40, KOMBI = 0x60,
       HU = 0x63, /* service-history SH_ECU */
       FLM_L = 0x43, FLM_R = 0x44 };

static void plan_init(mdeck_plan *p, int status) {
    if (p == NULL) return;
    memset(p, 0, sizeof *p);
    p->status = status;
}
static void plan_addf(mdeck_plan *p, int ecu, int kind,
                      const unsigned char *data, int len,
                      int handback, int unverified, int conditional) {
    mdeck_action *a;
    if (p == NULL) return;
    if (len < 0 || len > MW_MAX_DATA || (len > 0 && data == NULL) ||
        p->n >= MW_MAX_ACTIONS) {
        /* Truncation is a failure, never silent OK (D-M10). */
        p->status = MW_INVALID;
        return;
    }
    a = &p->actions[p->n++];
    a->ecu = ecu; a->kind = kind; a->len = len;
    a->handback = handback; a->unverified = unverified;
    a->conditional = conditional;
    if (len > 0) memcpy(a->data, data, (size_t)len);
}
static void plan_add(mdeck_plan *p, int ecu, int kind,
                     const unsigned char *data, int len) {
    plan_addf(p, ecu, kind, data, len, 0, 0, 0);
}
static int gate3(int park, int64_t speed, int64_t age) {
    return mw_gate_ok(park, speed, age, 2000);
}
static int confirm_ok(int confirm) { return confirm == 1; }

int mw_gate_ok(int park, int64_t speed_mkph, int64_t age_ms, int64_t max_age_ms) {
    return park == 1 && speed_mkph == 0 && age_ms >= 0 &&
           age_ms <= max_age_ms;
}

int mw_da2e_park(int b3, int b4, int calibrated, int park_b3, int park_b4,
                 int witness, int need_witness) {
    if ((calibrated != 0 && calibrated != 1) ||
        (need_witness != 0 && need_witness != 1) ||
        b3 < 0 || b3 > 0xFF || b4 < 0 || b4 > 0xFF ||
        park_b3 < 0 || park_b3 > 0xFF ||
        park_b4 < 0 || park_b4 > 0xFF ||
        witness < -1 || witness > 0xFF) return -1;
    if (!calibrated) return -1;
    if (b3 != park_b3 || b4 != park_b4) return 0;
    if (((park_b3 == 0 && park_b4 == 0) || need_witness) &&
        witness != 0x04) return -1;
    return 1;
}

int mw_witness_read_plan(mdeck_plan *plan) {
    if (plan == NULL) return MW_INVALID;
    static const unsigned char da2e[] = {0x22, 0xDA, 0x2E};
    static const unsigned char sel[] = {0x22, 0x55, 0x42};
    plan_init(plan, MW_OK);
    plan_add(plan, 0x18, MW_DIAG, da2e, 3);
    plan_add(plan, DME_R, MW_DIAG, sel, 3);
    return MW_OK;
}
int mw_da2e_calibration(const int samples[12], int out[4]) {
    int i, distinct = 1;
    if (samples == NULL || out == NULL) return 0;
    for (i = 0; i < 12; i++)
        if (samples[i] < 0 || samples[i] > 0xFF) return 0;
    for (i = 1; i < 4; i++)
        if (samples[3 * i] == samples[0] &&
            samples[3 * i + 1] == samples[1]) distinct = 0;
    if (distinct) {
        out[0] = 1; out[1] = samples[0]; out[2] = samples[1];
        out[3] = (samples[0] == 0 && samples[1] == 0) ? 1 : 0;
        return 1;
    }
    if (samples[0] == 0 && samples[1] == 0 && samples[2] == 0x04) {
        for (i = 1; i < 4; i++)
            if (samples[3 * i] == 0 && samples[3 * i + 1] == 0 &&
                samples[3 * i + 2] == 0x04) return 0;
        out[0] = 1; out[1] = 0; out[2] = 0; out[3] = 1;
        return 1;
    }
    return 0;
}

int64_t mw_decode_4205_milli_kpa(int64_t raw) {
    /* Upstream plausibility 20..450 kPa (D-M2). */
    if (raw < 2560 || raw > 57600) return MW_UNKNOWN;
    return raw * 1000 / 128;
}
int64_t mw_decode_586f_milli_bar(int64_t raw) {
    /* Upstream unsigned raw/1000 bar, 0..20, 0xFFFF invalid. */
    if (raw < 0 || raw > 20000) return MW_UNKNOWN;
    return raw;
}

void mw_twin_boost(int64_t r, int64_t l, int64_t ra, int64_t la, int alert_enabled,
                   int64_t alert_delta, int64_t stale_ms, int64_t out[5]) {
    int rf, lf;
    if (out == NULL) return;
    if ((alert_enabled != 0 && alert_enabled != 1) ||
        stale_ms < 0 || alert_delta < 0) {
        out[0] = 2; out[1] = MW_UNKNOWN; out[2] = MW_UNKNOWN;
        out[3] = -1; out[4] = 0; return;
    }
    rf = r != MW_UNKNOWN && ra >= 0 && ra <= stale_ms;
    lf = l != MW_UNKNOWN && la >= 0 && la <= stale_ms;
    if (!rf && !lf) {
        out[0] = 2; out[1] = MW_UNKNOWN; out[2] = MW_UNKNOWN;
        out[3] = -1; out[4] = 0; return;
    }
    if (!rf || !lf) {
        out[0] = 1; out[1] = MW_UNKNOWN; out[2] = MW_UNKNOWN;
        /* weaker_ecu = silent/stale bank (Phase 11 M1) */
        out[3] = rf ? DME_L : DME_R; out[4] = 0; return;
    }
    out[0] = 0;
    out[1] = r < l ? r : l;
    {   /* unsigned difference: no signed overflow on extremes */
        uint64_t d = r >= l ? (uint64_t)r - (uint64_t)l
                            : (uint64_t)l - (uint64_t)r;
        out[2] = d > (uint64_t)INT64_MAX ? INT64_MAX : (int64_t)d;
    }
    out[3] = r <= l ? DME_R : DME_L;
    out[4] = (alert_enabled && alert_delta > 0 && out[2] >= alert_delta)
                 ? 1 : 0;
}

void mw_shift_lamp(int64_t rpm, int64_t target, int prev_on, int64_t out[2]) {
    int64_t approach;
    if (out == NULL) return;
    if ((prev_on != 0 && prev_on != 1) ||
        target < 6000 || target > 8000 || rpm < -1) {
        out[0] = 3; out[1] = 0; return;
    }
    if (rpm < 0) { out[0] = 0; out[1] = 0; return; }
    if (rpm >= target || (prev_on && rpm >= target - 150)) {
        out[0] = 2; out[1] = 13; return;
    }
    approach = rpm - (target - 2000);
    if (approach <= 0) { out[0] = 0; out[1] = 0; return; }
    out[0] = 1;
    out[1] = approach * 12 / 2000;
    if (out[1] > 12) out[1] = 12;
}

void mw_warmup_init(mw_warmup *w, int64_t coolant_mc, int64_t oil_mc, int need) {
    if (w == NULL) return;
    w->coolant_target_mc = coolant_mc; w->oil_target_mc = oil_mc;
    w->need = need; w->count = 0; w->ready = 0;
}
void mw_warmup_update(mw_warmup *w, int64_t coolant_mc, int64_t oil_mc,
                      int64_t out[3]) {
    int cok, ook;
    if (w == NULL || out == NULL) return;
    if (w->need < 1) {   /* can never be ready while cold (M6) */
        w->count = 0; w->ready = 0;
        out[0] = 0; out[1] = 0; out[2] = 3; return;
    }
    cok = coolant_mc != MW_UNKNOWN &&
              coolant_mc >= w->coolant_target_mc;
    ook = oil_mc != MW_UNKNOWN && oil_mc >= w->oil_target_mc;
    if (cok && ook) {
        if (w->count < w->need) w->count++;
    } else w->count = 0;
    w->ready = w->count >= w->need ? 1 : 0;
    out[0] = w->ready; out[1] = w->count;
    out[2] = (cok && ook) ? 0 : (!cok && !ook) ? 3 : (!cok ? 1 : 2);
}

/* start, finish, split (milli-km/h): upstream launch_timer values,
 * split 48280 every mode except 0-100 km/h 50000 (D-M7). */
static const int64_t LAUNCH_MODES[8][3] = {
    {0, 96561, 48280}, {96561, 209215, 48280}, {0, 100000, 50000},
    {100000, 200000, 48280}, {0, 160934, 48280}, {160934, 321869, 48280},
    {0, 60000, 48280}, {0, 200000, 48280}
};
void mw_launch_init(mw_launch *t, int mode) {
    if (t == NULL) return;
    memset(t, 0, sizeof *t);
    t->mode = (mode >= 0 && mode < 8) ? mode : -1;
    t->state = t->mode < 0 ? 4 : 0;
    t->last_ms = -1;
    t->last_kph = -1;
}
int mw_launch_set_mode(mw_launch *t, int mode) {
    if (t == NULL || mode < 0 || mode >= 8) return MW_INVALID;
    if (t->state == 2) return MW_UNRESOLVED;  /* mid-run retained */
    t->mode = mode; t->state = 0;
    t->split_ms = t->result_ms = 0;
    t->peak_mkph = t->peak_kph = 0;
    t->start_refined = 0;
    t->last_ms = -1; t->last_kph = -1;
    t->best_ms = t->best_by_mode[mode];
    return MW_OK;
}
static int64_t launch_crossing(int64_t t0, int64_t kph0, int64_t t1,
                               int64_t kph1, int64_t target_mkph) {
    int64_t lo = kph0 * 1000, hi = kph1 * 1000;
    if (!(lo < target_mkph && target_mkph <= hi)) return 0;
    return t0 + (target_mkph - lo) * (t1 - t0) / (hi - lo);
}
static int launch_abort(mw_launch *t) {
    t->state = 4; t->split_ms = t->result_ms = 0;
    return 4;
}
static int launch_start(mw_launch *t, int64_t now_ms, int64_t kph) {
    t->state = 2;
    t->split_ms = t->result_ms = 0;
    t->start_ms = now_ms;
    t->start_refined = 0;
    t->first_ms = t->change_ms = now_ms;
    t->first_kph = t->change_kph = t->peak_kph = kph;
    t->peak_mkph = kph * 1000;
    return 2;
}
static int launch_running(mw_launch *t, int64_t now_ms, int64_t kph) {
    int64_t start = LAUNCH_MODES[t->mode][0];
    int64_t finish = LAUNCH_MODES[t->mode][1];
    int64_t split = LAUNCH_MODES[t->mode][2];
    int64_t split_at, finish_at;
    if (kph == 0 || now_ms - t->start_ms > 60000 ||
        kph <= t->peak_kph - 4)
        return launch_abort(t);
    if (kph > t->peak_kph) {
        t->peak_kph = kph; t->peak_mkph = kph * 1000;
    }
    if (kph == t->change_kph) return 0;
    if (start == 0 && !t->start_refined && kph > t->first_kph) {
        int64_t span = now_ms - t->first_ms;
        int64_t back = t->first_kph * span / (kph - t->first_kph);
        int64_t estimate = back > t->first_ms ? 0 : t->first_ms - back;
        if (estimate < t->last_zero_ms) estimate = t->last_zero_ms;
        t->start_ms = estimate;
        t->start_refined = 1;
    }
    split_at = launch_crossing(t->change_ms, t->change_kph,
                               now_ms, kph, split);
    finish_at = launch_crossing(t->change_ms, t->change_kph,
                                now_ms, kph, finish);
    t->change_ms = now_ms; t->change_kph = kph;
    if (start == 0 && split_at && !t->split_ms)
        t->split_ms = split_at - t->start_ms;
    if (!finish_at) return 0;
    t->result_ms = finish_at - t->start_ms;
    t->state = 3;
    if (!t->best_by_mode[t->mode] ||
        t->result_ms < t->best_by_mode[t->mode])
        t->best_by_mode[t->mode] = t->result_ms;
    t->best_ms = t->best_by_mode[t->mode];
    return 3;
}
int mw_launch_update(mw_launch *t, int64_t now_ms, int64_t mkph) {
    int64_t start, finish, kph, prev_ms, prev_kph;
    int ev;
    if (t == NULL || t->mode < 0 || t->mode >= 8 || now_ms < 0 ||
        (t->last_ms >= 0 && now_ms <= t->last_ms)) return 0;
    kph = mkph >= 0 ? mkph / 1000 : -1;
    prev_ms = t->last_ms; prev_kph = t->last_kph;
    t->last_ms = now_ms; t->last_mkph = mkph; t->last_kph = kph;
    if (kph < 0) {
        if (t->state == 2) return launch_abort(t);
        if (t->state == 1) t->state = 0;
        return 0;
    }
    if (t->state == 2) return launch_running(t, now_ms, kph);
    start = LAUNCH_MODES[t->mode][0];
    finish = LAUNCH_MODES[t->mode][1];
    if ((start == 0 && kph == 0) || (start > 0 && kph * 1000 < start)) {
        if (start == 0) t->last_zero_ms = now_ms;
        if (t->state == 1) return 0;
        t->state = 1;
        t->split_ms = t->result_ms = 0;
        return 1;
    }
    if (t->state != 1 || prev_kph < 0) return 0;
    if (start == 0) {
        ev = launch_start(t, now_ms, kph);
        if (kph * 1000 < finish) return ev;
        return launch_abort(t);  /* one-step start+finish */
    }
    {
        int64_t start_at = launch_crossing(prev_ms, prev_kph,
                                           now_ms, kph, start);
        if (!start_at) return 0;
        launch_start(t, now_ms, kph);
        t->start_ms = start_at;
        t->change_ms = prev_ms; t->change_kph = prev_kph;
        ev = launch_running(t, now_ms, kph);
        return ev == 0 ? 2 : ev;
    }
}

/* addr, quick, group — KAFAS 0x5D, twin DME separate */
static const int REGISTRY[36][3] = {
    {0x12,1,0}, {0x13,1,0}, {0x18,1,0}, {0x19,1,0}, {0x0F,1,0}, {0x5E,0,0},
    {0x29,1,1}, {0x30,1,1}, {0x76,1,1}, {0x10,1,2}, {0x40,1,2}, {0x01,1,2},
    {0x60,1,3}, {0x63,1,3}, {0x61,1,3}, {0x67,0,3}, {0x37,0,3}, {0x3F,0,3},
    {0x5D,1,4}, {0x22,1,4}, {0x21,1,4}, {0x06,0,4}, {0x20,0,4}, {0x28,0,4},
    {0x08,0,4}, {0x2A,0,4}, {0x2C,0,4}, {0x43,0,2}, {0x44,0,2}, {0x78,0,5},
    {0x6D,0,5}, {0x6E,0,5}, {0x53,0,5}, {0x59,0,5}, {0x56,0,5}, {0x0D,0,5},
};
static int in_registry(int ecu) {
    int i;
    for (i = 0; i < 36; i++) if (REGISTRY[i][0] == ecu) return 1;
    return 0;
}
int mw_scan_plan(int mode, int group, int address, int *out, int *n) {
    int i;
    *n = 0;
    if (mode == 0 || mode == 1 || mode == 2) {
        for (i = 0; i < 36; i++) {
            if (mode == 1 && !REGISTRY[i][1]) continue;
            if (mode == 2 && REGISTRY[i][2] != group) continue;
            out[(*n)++] = REGISTRY[i][0];
        }
        return (mode == 2 && *n == 0) ? MW_INVALID : MW_OK;
    }
    if (mode == 3) {
        if (!in_registry(address)) return MW_INVALID;
        out[0] = address; *n = 1; return MW_OK;
    }
    return MW_INVALID;
}

void mw_clear_init(mw_clear *c) {
    c->ecu = -1; c->state = 0; c->extended = 0; c->reread_fails = 0;
    c->erase_ok = c->info_ok = c->session_ok = c->session_needed = 0;
}
static int clear_reread(mw_clear *c, mdeck_plan *plan, int64_t *delay_ms) {
    static const unsigned char reread[] = {0x19, 0x02, 0x0C};
    c->state = 6;
    plan_init(plan, MW_OK);
    plan_add(plan, c->ecu, MW_DIAG, reread, 3);
    *delay_ms = 500;
    return MW_OK;
}
int mw_clear_start(mw_clear *c, int ecu, int64_t fault_count, int park,
                   int64_t speed_mkph, int64_t age_ms, int confirm,
                   int64_t snapshot_count, int64_t confirm_named_count,
                   int ignition_on, int engine_on,
                   mdeck_plan *plan, int64_t *delay_ms) {
    static const unsigned char erase[] = {0x14, 0xFF, 0xFF, 0xFF};
    *delay_ms = 0;
    if ((ecu != DME_R && ecu != DME_L) || fault_count <= 0 ||
        snapshot_count != fault_count ||
        confirm_named_count != fault_count) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms) || ignition_on != 1 ||
        engine_on != 0) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    if (c->state != 0 && c->state != 7 && c->state != 9) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    c->ecu = ecu; c->extended = 0; c->state = 1; c->reread_fails = 0;
    c->erase_ok = c->info_ok = c->session_ok = c->session_needed = 0;
    plan_init(plan, MW_OK);
    plan_add(plan, ecu, MW_DIAG, erase, 4);
    return MW_OK;
}
int mw_clear_retry_reread(mw_clear *c, mdeck_plan *plan, int64_t *delay_ms) {
    *delay_ms = 0;
    if (c->state != 8) { plan_init(plan, MW_INVALID); return MW_INVALID; }
    c->reread_fails = 0;
    return clear_reread(c, plan, delay_ms);
}
static int clear_finish(mw_clear *c, int verified, mdeck_plan *plan) {
    static const unsigned char def[] = {0x10, 0x01};
    c->state = verified ? 7 : 9;
    plan_init(plan, verified ? MW_OK : MW_UNRESOLVED);
    if (c->extended) {
        c->extended = 0;
        plan_add(plan, c->ecu, MW_DIAG, def, 2);
    }
    return verified ? MW_OK : MW_UNRESOLVED;
}
int mw_clear_reply(mw_clear *c, int code, mdeck_plan *plan, int64_t *delay_ms) {
    static const unsigned char erase[] = {0x14, 0xFF, 0xFF, 0xFF};
    static const unsigned char info[] = {0x31, 0x01, 0x0F, 0x06};
    static const unsigned char ext[] = {0x10, 0x03};
    int e = c->ecu;
    *delay_ms = 0;
    if (c->state == 1 || c->state == 2 || c->state == 4) {
        if (code == 0) {
            c->erase_ok = 1;
            c->state = 5; plan_init(plan, MW_OK);
            plan_add(plan, e, MW_DIAG, info, 4); return MW_OK;
        }
        if (c->state == 1 && code == 1) {
            c->state = 2; plan_init(plan, MW_OK);
            plan_add(plan, e, MW_DIAG, erase, 4); *delay_ms = 350;
            return MW_OK;
        }
        if (c->state != 4 && code == 2) {
            c->session_needed = 1;
            c->state = 3; plan_init(plan, MW_OK);
            plan_add(plan, e, MW_DIAG, ext, 2); return MW_OK;
        }
        return clear_reread(c, plan, delay_ms);
    }
    if (c->state == 3) {
        if (code == 0) {
            c->session_ok = 1;
            c->extended = 1; c->state = 4; plan_init(plan, MW_OK);
            plan_add(plan, e, MW_DIAG, erase, 4); return MW_OK;
        }
        return clear_reread(c, plan, delay_ms);
    }
    if (c->state == 5) {
        if (code == 0) c->info_ok = 1;
        return clear_reread(c, plan, delay_ms);
    }
    if (c->state == 6) {
        /* Phase 11 H3: code 0 = positive re-read with ZERO DTCs;
         * verified (7) only with erase+info+session proven.
         * Code 5 = faults remain. Anything else is a failed
         * re-read -> bounded retries, then unresolved (8). */
        if (code == 5) return clear_finish(c, 0, plan);
        if (code != 0) {
            c->reread_fails++;
            if (c->reread_fails < 5)
                return clear_reread(c, plan, delay_ms);
            c->state = 8; plan_init(plan, MW_UNRESOLVED);
            return MW_UNRESOLVED;
        }
        return clear_finish(c, c->erase_ok && c->info_ok &&
            (!c->session_needed || c->session_ok), plan);
    }
    plan_init(plan, MW_INVALID);
    return MW_INVALID;
}

int mw_flap_actions(int mode, int variant, int owner, int park,
                    int64_t speed_mkph, int64_t age_ms, int confirm,
                    mdeck_plan *plan) {
    static const unsigned char force[5][2][8] = {
        {{0},{0}},
        {{0x2F,0x60,0xFD,0x03,0x03,0xE8},{0x2F,0x60,0xFD,0x03,0x23,0x28}},
        {{0x2F,0x60,0xFD,0x03,0x19,0x99,0xFF},
         {0x2F,0x60,0xFD,0x03,0xE6,0x66,0xFF}},
        {{0x2F,0x61,0x1E,0x03,0x03,0x33},{0x2F,0x61,0x1E,0x03,0x1C,0xCD}},
        {{0x2F,0x60,0xC1,0x03,0xFF,0x00,0xFE,0xFF},
         {0x2F,0x60,0xC1,0x03,0xFF,0x01,0xFE,0xFF}}
    };
    static const int force_len[5] = {0, 6, 7, 6, 8};
    int ecus[2] = {DME_R, DME_L};
    int i;
    if (mode < 0 || mode > 2 || variant < 0 || variant > 4 ||
        owner < 0 || owner > 2) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (mode == 0) {
        int ids[3][2] = {{0x60, 0xFD}, {0x61, 0x1E}, {0x60, 0xC1}};
        int nids = variant == 0 ? 3 : 1, j;
        if (variant == 3) { ids[0][0] = 0x61; ids[0][1] = 0x1E; }
        if (variant == 4) { ids[0][0] = 0x60; ids[0][1] = 0xC1; }
        plan_init(plan, MW_OK);
        for (j = 0; j < nids; j++)
            for (i = 0; i < 2; i++) {
                unsigned char d[4] = {0x2F, (unsigned char)ids[j][0],
                                      (unsigned char)ids[j][1], 0x00};
                plan_add(plan, ecus[i], MW_DIAG, d, 4);
            }
        return MW_OK;
    }
    if (owner == 2) { plan_init(plan, MW_OWNER); return MW_OWNER; }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    if (variant == 0) {
        static const unsigned char probe[] = {0x2F, 0x60, 0xFD, 0x00};
        plan_init(plan, MW_PROBE);
        for (i = 0; i < 2; i++) plan_add(plan, ecus[i], MW_DIAG, probe, 4);
        return MW_PROBE;
    }
    plan_init(plan, MW_OK);
    for (i = 0; i < 2; i++)
        plan_add(plan, ecus[i], MW_DIAG, force[variant][mode - 1],
                 force_len[variant]);
    return MW_OK;
}
int mw_flap_variant(int stage, int reply) {
    if (reply < 0 || reply > 3) return 0;
    if (stage == 0) return reply == 0 ? -2 : -1;
    if (stage == 1) return reply == 0 ? -4 : -5;
    if (stage == 5) return reply == 0 ? -6 : 0;
    if (stage == 2) {
        if (reply == 0) return 1;
        if (reply == 1) return -3;
        if (reply == 2) return -4;
        return 0;
    }
    if (stage == 3) {
        if (reply == 0) return 2;
        if (reply == 2) return -4;
        return 0;
    }
    if (stage == 4) return reply == 0 ? 3 : 0;
    if (stage == 6) return reply == 0 ? 4 : 0;
    return 0;
}
int mw_flap_probe_actions(int next_step, int mode, int owner, int park,
                          int64_t speed_mkph, int64_t age_ms, int confirm,
                          int *stage_sent, mdeck_plan *plan) {
    int ecus[2] = {DME_R, DME_L};
    int i, variant;
    *stage_sent = -1;
    if ((mode != 1 && mode != 2) || owner < 0 || owner > 2) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (owner == 2) { plan_init(plan, MW_OWNER); return MW_OWNER; }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    if (next_step == -1 || next_step == -5) {
        unsigned char d[4] = {0x2F, 0x60, 0xC1, 0x00};
        if (next_step == -1) { d[1] = 0x61; d[2] = 0x1E; }
        *stage_sent = next_step == -1 ? 1 : 5;
        plan_init(plan, MW_OK);
        for (i = 0; i < 2; i++) plan_add(plan, ecus[i], MW_DIAG, d, 4);
        return MW_OK;
    }
    variant = next_step == -2 ? 1 : next_step == -3 ? 2 :
              next_step == -4 ? 3 : next_step == -6 ? 4 : 0;
    if (!variant) { plan_init(plan, MW_INVALID); return MW_INVALID; }
    *stage_sent = variant == 1 ? 2 : variant == 2 ? 3 :
                  variant == 3 ? 4 : 6;
    return mw_flap_actions(mode, variant, owner, park, speed_mkph,
                           age_ms, confirm, plan);
}

int mw_lamp_allowed(int d542, unsigned code, unsigned on) {
    if (d542) return code != 0x03 || !on;
    return !on || (code != 0x01 && code != 0x02 && code != 0xFE);
}
static const int HELD_OUT[4] = {0x10, 0x11, 0x20, 0x21};
static const int TIMED_FN[2] = {0x03, 0x05};
int mw_strobe_step(int mask, int pwm, int ticks, int park,
                   int64_t speed_mkph, int64_t age_ms, int confirm,
                   int session_mask, mdeck_plan *plan) {
    int bit;
    if ((mask & ~0xFF) || (session_mask & ~0xFF) || pwm < 0 ||
        pwm > 100 || ticks < 1 || ticks > 0xFFFF ||
        (mask & (1 << 6))) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    /* FIX2 D-M2: strict confirm + sessions opened first
     * (session_mask = mask passed to mw_strobe_sessions). */
    if (!confirm_ok(confirm)) {
        plan_init(plan, MW_CONFIRM); return MW_CONFIRM;
    }
    if (mask & ~session_mask) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    plan_init(plan, MW_OK);
    for (bit = 0; bit < 8; bit++) {
        if (!(mask & (1 << bit))) continue;
        if (bit < 4) {
            unsigned char d[6] = {0x2F, 0x45, 0x01, 0x03,
                                  (unsigned char)HELD_OUT[bit], 100};
            plan_add(plan, BDC, MW_DIAG, d, 6);
        } else if (bit < 6) {
            unsigned char d[28];
            int i;
            d[0] = 0x31; d[1] = 0x01; d[2] = 0x30; d[3] = 0x00;
            for (i = 0; i < 12; i++) {
                d[4 + 2 * i] = 0x32;
                d[5 + 2 * i] = (unsigned char)pwm;
            }
            plan_add(plan, bit == 4 ? FLM_L : FLM_R, MW_DIAG, d, 28);
        } else {
            unsigned char d[7] = {0x2E, 0xD5, 0x42, 0x00,
                                  (unsigned char)TIMED_FN[bit - 6],
                                  (unsigned char)(ticks >> 8),
                                  (unsigned char)(ticks & 0xFF)};
            plan_add(plan, BDC, MW_DIAG, d, 7);
        }
    }
    return MW_OK;
}
static int strobe_stop_mask(int mask, mdeck_plan *plan) {
    int bit;
    plan_init(plan, MW_OK);
    for (bit = 6; bit < 8; bit++) {
        if (mask & (1 << bit)) {
            unsigned char d[7] = {0x2E, 0xD5, 0x42, 0x00,
                                  (unsigned char)TIMED_FN[bit - 6],
                                  0x00, 0x01};
            plan_add(plan, BDC, MW_DIAG, d, 7);
        }
    }
    for (bit = 3; bit >= 0; bit--) {
        if (mask & (1 << bit)) {
            unsigned char d[6] = {0x2F, 0x45, 0x01, 0x00,
                                  (unsigned char)HELD_OUT[bit], 0x00};
            plan_add(plan, BDC, MW_DIAG, d, 6);
        }
    }
    for (bit = 4; bit < 6; bit++) {
        if (mask & (1 << bit)) {
            static const unsigned char stop[] = {0x31, 0x02, 0x30, 0x00};
            plan_add(plan, bit == 4 ? FLM_L : FLM_R, MW_DIAG, stop, 4);
        }
    }
    {
        static const unsigned char def[] = {0x10, 0x01};
        if (mask & 0xCF) plan_add(plan, BDC, MW_DIAG, def, 2);
        if (mask & 0x10) plan_add(plan, FLM_L, MW_DIAG, def, 2);
        if (mask & 0x20) plan_add(plan, FLM_R, MW_DIAG, def, 2);
    }
    return MW_OK;
}
int mw_strobe_stop(int mask, mdeck_plan *plan) {
    /* FIX2 D-M4: alias of stop-all; mask ignored so an incomplete
     * caller mask can never strand a held output. */
    (void)mask;
    return strobe_stop_mask(0xFF, plan);
}
int mw_strobe_stop_all(mdeck_plan *plan) {
    return strobe_stop_mask(0xFF, plan);
}
int mw_strobe_sessions(int mask, int park, int64_t speed_mkph, int64_t age_ms,
                       int confirm, mdeck_plan *plan) {
    static const unsigned char ext[] = {0x10, 0x03};
    if ((mask & ~0xFF) || (mask & (1 << 6))) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    plan_init(plan, MW_OK);
    if (mask & 0xCF) plan_add(plan, BDC, MW_DIAG, ext, 2);
    if (mask & 0x10) plan_add(plan, FLM_L, MW_DIAG, ext, 2);
    if (mask & 0x20) plan_add(plan, FLM_R, MW_DIAG, ext, 2);
    return MW_OK;
}

int mw_accent_plan(int64_t rgb, int backup_verified, int probation_armed,
                   int park, int64_t speed_mkph, int64_t age_ms, int confirm,
                   mdeck_plan *plan) {
    static const unsigned char restart[] = {0x03};
    int gated = confirm_ok(confirm) && gate3(park, speed_mkph, age_ms);
    if (rgb == 0) {
        static const unsigned char restore[] = {0x02, 0, 0, 0};
        plan_init(plan, MW_OK);
        plan_add(plan, 0, MW_FILE_OP, restore, 4);
        if (gated) plan_add(plan, 0, MW_RESTART, restart, 1);
        return MW_OK;
    }
    if (rgb < 0 || rgb > 0xFFFFFF) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (backup_verified != 1 || probation_armed != 1) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    {
        unsigned char d[4] = {0x01, (unsigned char)(rgb >> 16),
                              (unsigned char)(rgb >> 8),
                              (unsigned char)rgb};
        plan_init(plan, MW_OK);
        plan_add(plan, 0, MW_FILE_OP, d, 4);
        plan_add(plan, 0, MW_RESTART, restart, 1);
    }
    return MW_OK;
}
int mw_effect_plan(int effect, mdeck_plan *plan) {
    unsigned char d[1];
    if (effect < 0 || effect > 3) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    d[0] = (unsigned char)effect;
    plan_init(plan, MW_OK);
    plan_add(plan, 0, MW_EFFECT, d, 1);
    return MW_OK;
}
int mw_restart_plan(int park, int64_t speed_mkph, int64_t age_ms, int confirm,
                    mdeck_plan *plan) {
    static const unsigned char restart[] = {0x03};
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    plan_init(plan, MW_OK);
    plan_add(plan, 0, MW_RESTART, restart, 1);
    return MW_OK;
}

int mw_cbs_owner(int item) {
    if (item == 0x01 || item == 0x0D) return DME_R;
    if (item == 0x02 || item == 0x06) return DSC;
    return KOMBI;
}
int mw_cbs_parse_item(const unsigned char *raw, int len, int64_t out[8]) {
    int month, year;
    if (raw == NULL || len != 12) return 0;
    month = raw[7] & 0x0F; year = raw[8] & 0x3F;
    out[0] = raw[0];
    out[1] = (raw[1] << 8) | raw[2];
    out[2] = raw[3] & 0x0F;
    out[3] = raw[3] >> 4;
    out[4] = raw[4] & 0x1F;
    out[5] = raw[5];
    out[6] = (month >= 1 && month <= 12) ? month : 0;
    out[7] = year != 0x3F ? 2000 + year : 0;
    return 1;
}
static int cbs_offered(int item) {
    static const int offered[] = {0x01,0x02,0x03,0x06,0x07,0x0A,0x0D,
                                  0x11,0x64,0x23};
    size_t i;
    for (i = 0; i < sizeof offered / sizeof offered[0]; i++)
        if (offered[i] == item) return 1;
    return 0;
}
int mw_cbs_reset_plan(int item, int version, int park, int64_t speed_mkph,
                      int64_t age_ms, int confirm, int before_saved,
                      mdeck_plan *plan) {
    unsigned char d[15] = {0x2E,0x10,0x01,0x01,0,0x64,0x1F,0x80,0x00,
                           0x0F,0xFF,0,0,0xFF,0x00};
    if (!cbs_offered(item) || (version != 5 && version != 6)) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms) || before_saved != 1) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    d[4] = (unsigned char)item;
    d[11] = version == 6 ? 0x0F : 0xFF;
    d[12] = version == 6 ? 0x3F : 0xFF;
    plan_init(plan, MW_OK);
    plan_add(plan, mw_cbs_owner(item), MW_DIAG, d, 15);
    return MW_OK;
}
int mw_cbs_reset_took(const int64_t before[8], const int64_t after[8]) {
    if (before[5] < 0 || before[5] > 100 || after[5] < 0 ||
        after[5] > 100 || before[4] < 0 || before[4] > 31 ||
        after[4] < 0 || after[4] > 31 || before[1] < 0 ||
        before[1] > 0xFFFF || after[1] < 0 || after[1] > 0xFFFF)
        return 0;
    if (before[0] != after[0]) return 0;
    return (after[5] == 0x64 || after[4] > before[4] ||
            after[1] > before[1]) ? 1 : 0;
}
int mw_cbs_refusal_plan(int item, int cluster_version, mdeck_plan *plan) {
    /* Phase 11: upstream reads 22 10 02 at the cluster 0x60, CBS 6
     * clusters only (mservice_worker.c do_cbs_reset) -- never at
     * the item owner. Unknown/5 version offers no read. */
    static const unsigned char req[] = {0x22, 0x10, 0x02};
    if (!cbs_offered(item)) { plan_init(plan, MW_INVALID); return MW_INVALID; }
    if (cluster_version != 6) { plan_init(plan, MW_GATE); return MW_GATE; }
    plan_init(plan, MW_OK);
    plan_add(plan, KOMBI, MW_DIAG, req, 3);
    return MW_OK;
}
int mw_cbs_before_plan(int item, mdeck_plan *plan) {
    static const unsigned char req[] = {0x22, 0x10, 0x01};
    if (!cbs_offered(item)) { plan_init(plan, MW_INVALID); return MW_INVALID; }
    plan_init(plan, MW_OK);
    plan_add(plan, mw_cbs_owner(item), MW_DIAG, req, 3);
    return MW_OK;
}
static int history_record_valid(const unsigned char *r, int len) {
    /* CalgonDD sh_request.h/.c: 19-byte head + 8/item, 1-13
     * items (27..123), count byte r[18] agrees, head/item fields
     * in upstream ranges. */
    int count, i, year;
    if (r == NULL || len < 27 || len > 123 || (len - 19) % 8)
        return 0;
    count = (len - 19) / 8;
    if (r[18] != count) return 0;
    year = (r[2] << 8) | r[3];
    if (r[0] < 1 || r[0] > 31 || r[1] < 1 || r[1] > 12 ||
        year < 2000 || r[9] > 1 || r[17] < 1 || r[17] > 3)
        return 0;
    for (i = 10; i < 17; i++)
        if (r[i] && (r[i] < 0x20 || r[i] > 0x7E)) return 0;
    for (i = 0; i < count; i++) {
        const unsigned char *item = r + 19 + i * 8;
        if (item[0] == 0 || item[1] < 1 || item[1] > 3) return 0;
    }
    return 1;
}
int mw_history_plan(int op, const unsigned char *record, int record_len,
                    int park, int64_t speed_mkph, int64_t age_ms, int confirm,
                    int backup_saved, const unsigned char *preview,
                    int preview_len, mdeck_plan *plan) {
    /* Add/erase at HU 0x63 (SH_ECU), never KOMBI. Erase carries
     * no record (record_len must be 0, never negative). */
    if ((op != 0 && op != 1) || record_len < 0 ||
        (op == 0 && !history_record_valid(record, record_len)) ||
        (op == 1 && record_len != 0)) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms) || backup_saved != 1) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    if (op == 0 && (preview == NULL || preview_len != record_len ||
                    memcmp(preview, record, (size_t)record_len) != 0)) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    plan_init(plan, MW_OK);
    if (op == 1) {
        static const unsigned char erase[] = {0x31, 0x01, 0xA0, 0x80};
        plan_add(plan, HU, MW_DIAG, erase, 4);
    } else {
        unsigned char d[127];
        d[0] = 0x31; d[1] = 0x01; d[2] = 0xA0; d[3] = 0x81;
        memcpy(d + 4, record, (size_t)record_len);
        plan_add(plan, HU, MW_DIAG, d, 4 + record_len);
    }
    return MW_OK;
}

int mw_savediag_plan(int64_t free_bytes, int64_t existing,
                     const int64_t *section_sizes, int n_sizes, int64_t out[4]) {
    const int64_t cap = 3072LL * 1024LL, floor_b = 102400LL * 1024LL;
    int64_t budget = cap - 1024, used = 0;
    int stopped = 0, i;
    out[0] = out[1] = out[2] = out[3] = 0;
    if (free_bytes < 0 || existing < 0 || n_sizes < 0 ||
        (n_sizes > 0 && section_sizes == NULL)) return MW_INVALID;
    for (i = 0; i < n_sizes; i++)
        if (section_sizes[i] < 0) return MW_INVALID;
    if (free_bytes < floor_b) return MW_GATE;
    for (i = 0; i < n_sizes; i++) {
        if (used + section_sizes[i] > budget) { stopped = 1; break; }
        used += section_sizes[i];
    }
    out[0] = existing + 1 - 5 > 0 ? existing + 1 - 5 : 0;
    out[1] = budget; out[2] = used; out[3] = stopped;
    return MW_OK;
}
uint32_t mw_fnv1a(const unsigned char *data, size_t len) {
    uint32_t h = 2166136261u;
    size_t i;
    for (i = 0; i < len; i++) {
        h ^= data[i];
        h = h * 16777619u;
    }
    return h;
}

void mw_sport_channel(int64_t did, int64_t raw, int64_t out[2]) {
    int64_t v;
    if (did == 0x4205) {
        v = mw_decode_4205_milli_kpa(raw);
        out[0] = v != MW_UNKNOWN ? 1 : 0;
        out[1] = v != MW_UNKNOWN ? v : raw;
    } else if (did == 0x586F) {
        v = mw_decode_586f_milli_bar(raw);
        out[0] = v != MW_UNKNOWN ? 1 : 0;
        out[1] = v != MW_UNKNOWN ? v : raw;
    } else {
        out[0] = 0; out[1] = raw;
    }
}

void mw_xdrive_init(mw_xdrive *x) { x->state = 0; x->target = 1; x->tries = 0; x->polls = 0; }
int mw_xdrive_status_plan(mdeck_plan *plan) {
    static const unsigned char cap[] = {0x22, 0xDB, 0xE1};
    static const unsigned char split[] = {0x22, 0xA1, 0x55};
    plan_init(plan, MW_OK);
    plan_add(plan, DSC, MW_DIAG, cap, 3);
    plan_add(plan, DSC, MW_DIAG, split, 3);
    return MW_OK;
}
int mw_xdrive_start(mw_xdrive *x, int target, int capability, int park,
                    int64_t speed_mkph, int64_t age_ms, int confirm,
                    mdeck_plan *plan, int64_t *delay_ms) {
    unsigned char d[4] = {0x2E, 0xDB, 0xE1, 0};
    *delay_ms = 0;
    if ((target != 0 && target != 1) ||
        (capability != 0 && capability != 1 && capability != -1)) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (x->state == 2 || x->state == 3) {
        /* pending write/read-back never overwritten (M3) */
        plan_init(plan, MW_UNRESOLVED); return MW_UNRESOLVED;
    }
    if (capability == -1) {
        plan_init(plan, MW_UNRESOLVED); return MW_UNRESOLVED;
    }
    if (capability == target) {
        static const unsigned char cap[] = {0x22, 0xDB, 0xE1};
        x->target = target; x->polls = 0; x->state = 3;
        plan_init(plan, MW_OK);
        plan_add(plan, DSC, MW_DIAG, cap, 3);
        return MW_OK;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    x->target = target; x->tries = 1; x->polls = 0; x->state = 2;
    d[3] = (unsigned char)target;
    plan_init(plan, MW_OK);
    plan_add(plan, DSC, MW_DIAG, d, 4);
    return MW_OK;
}
int mw_xdrive_reply(mw_xdrive *x, int code, int readback,
                    mdeck_plan *plan, int64_t *delay_ms) {
    static const unsigned char cap[] = {0x22, 0xDB, 0xE1};
    *delay_ms = 0;
    if (x->state == 2) {
        if (code == 1 && x->tries < 6) {
            unsigned char d[4] = {0x2E, 0xDB, 0xE1,
                                  (unsigned char)x->target};
            x->tries++;
            plan_init(plan, MW_OK);
            plan_add(plan, DSC, MW_DIAG, d, 4);
            *delay_ms = 500;
            return MW_OK;
        }
        if (code == 2) {
            x->state = 4; plan_init(plan, MW_OK); return MW_OK;
        }
        x->state = 3;
        plan_init(plan, MW_OK);
        plan_add(plan, DSC, MW_DIAG, cap, 3);
        *delay_ms = 250;
        return MW_OK;
    }
    if (x->state == 3) {
        if (readback == x->target) {
            x->state = 4; plan_init(plan, MW_OK); return MW_OK;
        }
        if (readback == -1 || (readback != 0 && readback != 1)) {
            /* Mirror Python MAX_POLLS=8 (Phase 11 H2): the 8th
             * unknown read-back is unresolved, never a 9th poll. */
            x->polls++;
            if (x->polls >= 8) {
                x->state = 4;
                plan_init(plan, MW_UNRESOLVED);
                return MW_UNRESOLVED;
            }
            plan_init(plan, MW_OK);
            plan_add(plan, DSC, MW_DIAG, cap, 3);
            *delay_ms = 250;
            return MW_OK;
        }
        x->state = 4;
        plan_init(plan, MW_UNRESOLVED);
        return MW_UNRESOLVED;
    }
    plan_init(plan, MW_INVALID);
    return MW_INVALID;
}
int mw_xdrive_restore_plan(mdeck_plan *plan) {
    static const unsigned char awd[] = {0x2E, 0xDB, 0xE1, 0x01};
    static const unsigned char cap[] = {0x22, 0xDB, 0xE1};
    plan_init(plan, MW_OK);
    plan_add(plan, DSC, MW_DIAG, awd, 4);
    plan_add(plan, DSC, MW_DIAG, cap, 3);
    return MW_OK;
}

int mw_tune_plan(int vendor, int installed_vendor, int change, int value,
                 int flap_owner, int park, int64_t speed_mkph, int64_t age_ms,
                 int confirm, mdeck_plan *plan) {
    static const unsigned char readback[] = {0x00, 0x00};
    if (vendor < 0 || vendor > 3 || installed_vendor < 0 ||
        installed_vendor > 3 || change < 0 || change > 2 ||
        value < 0 || value > 255 || flap_owner < 0 ||
        flap_owner > 2) {
        plan_init(plan, MW_INVALID); return MW_INVALID;
    }
    if (vendor == 0 || installed_vendor != vendor) {
        plan_init(plan, MW_OWNER); return MW_OWNER;
    }
    if (change == 0) {
        plan_init(plan, MW_OK);
        plan_add(plan, 0, MW_PLACEHOLDER, readback, 2);
        return MW_OK;
    }
    if (change == 2 && flap_owner == 1) {
        plan_init(plan, MW_OWNER); return MW_OWNER;
    }
    if (!confirm_ok(confirm)) { plan_init(plan, MW_CONFIRM); return MW_CONFIRM; }
    if (!gate3(park, speed_mkph, age_ms)) {
        plan_init(plan, MW_GATE); return MW_GATE;
    }
    {
        unsigned char d[2] = {(unsigned char)change,
                              (unsigned char)value};
        plan_init(plan, MW_OK);
        plan_add(plan, 0, MW_PLACEHOLDER, d, 2);
        plan_add(plan, 0, MW_PLACEHOLDER, readback, 2);
    }
    return MW_OK;
}
