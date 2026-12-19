/* Portable MDeck logic: see include/mdeck_logic.h. C99, no I/O, no
 * QNX/BMW headers. Every branch mirrors the Python original; parity is
 * proven by shared vectors, not asserted. */
#include "mdeck_logic.h"

#include <math.h>
#include <string.h>

static int finite_d(double x) { return isfinite(x) != 0; }

int mdeck_read_only_allowed(const unsigned char *uds, size_t len) {
    static const unsigned char masks[3] = {0x0C, 0xFF, 0xAF};
    static const unsigned short dids[4] = {0xF187, 0xF18C, 0xF101, 0xF197};
    size_t i;
    if (uds == NULL) return 0;
    if (len == 2 && uds[0] == 0x3E && uds[1] == 0x00) return 1;
    if (len == 3 && uds[0] == 0x19 && uds[1] == 0x02) {
        for (i = 0; i < 3; i++) if (uds[2] == masks[i]) return 1;
        return 0;
    }
    if (len == 3 && uds[0] == 0x22) {
        unsigned int did = ((unsigned int)uds[1] << 8) | uds[2];
        for (i = 0; i < 4; i++) if (did == dids[i]) return 1;
        return 0;
    }
    return 0;
}

int mdeck_gate_parked_speed0(double t, int park, double speed_kmh,
                             double now, double max_age_s,
                             int *reason_out) {
    int reason;
    double age;
    if (!finite_d(t) || !finite_d(now) || !finite_d(max_age_s)
            || max_age_s < 0) {
        reason = MDECK_GATE_CLOCK_INVALID;
    } else if ((age = now - t) < 0 || age > max_age_s) {
        reason = MDECK_GATE_STALE;
    } else if (park != 1) {
        reason = MDECK_GATE_PARK_UNCONFIRMED;
    } else if (!finite_d(speed_kmh)) {
        reason = MDECK_GATE_SPEED_UNKNOWN;
    } else if (speed_kmh != 0) {
        reason = MDECK_GATE_SPEED_NONZERO;
    } else {
        reason = MDECK_GATE_OK;
    }
    if (reason_out != NULL) *reason_out = reason;
    return reason == MDECK_GATE_OK;
}

void mdeck_balance_config_default(mdeck_balance_config *cfg) {
    if (cfg == NULL) return;
    memset(cfg, 0, sizeof(*cfg));
    cfg->stale_s = 3.0;
    cfg->warm_coolant_c = 70.0;
    cfg->alert_enabled = 0;
    cfg->warn_on_pct = 10.0;
    cfg->warn_off_pct = 7.0;
    cfg->warn_on_abs_kpa = 20.0;
    cfg->warn_off_abs_kpa = 14.0;
    cfg->min_mean_kpa = 20.0;
    cfg->debounce_on = 3;
    cfg->debounce_off = 3;
}

int mdeck_balance_config_valid(const mdeck_balance_config *cfg) {
    if (cfg == NULL) return 0;
    if (!finite_d(cfg->stale_s) || !finite_d(cfg->warm_coolant_c)
            || !finite_d(cfg->warn_on_pct) || !finite_d(cfg->warn_off_pct)
            || !finite_d(cfg->warn_on_abs_kpa)
            || !finite_d(cfg->warn_off_abs_kpa)
            || !finite_d(cfg->min_mean_kpa)) return 0;
    if (!(0 <= cfg->warn_off_pct && cfg->warn_off_pct < cfg->warn_on_pct))
        return 0;
    if (!(0 <= cfg->warn_off_abs_kpa
            && cfg->warn_off_abs_kpa < cfg->warn_on_abs_kpa)) return 0;
    if (cfg->stale_s <= 0 || cfg->debounce_on < 1 || cfg->debounce_off < 1
            || cfg->min_mean_kpa < 0) return 0;
    /* Phase 19 D19-06: alert_enabled is a bool in Python; any
     * other int is a forged/mutated config, not "enabled". */
    if (cfg->alert_enabled != 0 && cfg->alert_enabled != 1) return 0;
    return 1;
}

void mdeck_balance_monitor_init(mdeck_balance_monitor *mon,
                                const mdeck_balance_config *cfg) {
    if (mon == NULL) return;
    memset(mon, 0, sizeof(*mon));
    /* Phase 19 D19-06: an invalid config is not copied in --
     * Python BalanceConfig refuses to construct one, and a
     * debounce_on=0 copy warned on a healthy pair.  Default
     * (alert disabled) is the fail-closed substitute; callers
     * can check mdeck_balance_config_valid before init. */
    if (cfg != NULL && mdeck_balance_config_valid(cfg))
        mon->cfg = *cfg;
    else mdeck_balance_config_default(&mon->cfg);
}

static int fresh(const mdeck_balance_monitor *mon,
                 const mdeck_bank_sample *s, double now) {
    double age;
    if (s == NULL || !s->present || !finite_d(s->t)) return 0;
    age = now - s->t;
    return age >= 0 && age <= mon->cfg.stale_s;
}

static void reset_counters(mdeck_balance_monitor *mon) {
    mon->on_count = 0;
    mon->off_count = 0;
    mon->has_last_key = 0;
}

static void step(mdeck_balance_monitor *mon,
                 const mdeck_balance_reading *r) {
    const mdeck_balance_config *cfg = &mon->cfg;
    int over = r->delta_abs_kpa >= cfg->warn_on_abs_kpa
        && (!r->has_delta_pct || r->delta_pct >= cfg->warn_on_pct);
    int under;
    over = over && r->has_delta_pct;
    under = r->delta_abs_kpa <= cfg->warn_off_abs_kpa
        || (r->has_delta_pct && r->delta_pct <= cfg->warn_off_pct);
    if (!mon->warning) {
        /* Saturate (QA p5c2): on_count == INT_MAX was signed-
         * overflow UB, same class as accent healthy (phase 6). */
        mon->on_count = over
            ? (mon->on_count < 1000000 ? mon->on_count + 1
                                       : mon->on_count)
            : 0;
        mon->off_count = 0;
        if (mon->on_count >= cfg->debounce_on) {
            mon->warning = 1;
            mon->on_count = 0;
        }
    } else {
        mon->off_count = under
            ? (mon->off_count < 1000000 ? mon->off_count + 1
                                        : mon->off_count)
            : 0;
        mon->on_count = 0;
        if (mon->off_count >= cfg->debounce_off) {
            mon->warning = 0;
            mon->off_count = 0;
        }
    }
}

void mdeck_balance_evaluate(mdeck_balance_monitor *mon,
                            const mdeck_bank_sample *right,
                            const mdeck_bank_sample *left,
                            double now, mdeck_balance_reading *out) {
    int fresh_r, fresh_l, amb_r_ok, amb_l_ok, warm;
    if (mon == NULL || out == NULL) return;
    double amb, mean;
    memset(out, 0, sizeof(*out));
    out->status = MDECK_BAL_UNKNOWN;
    out->weaker_bank = -1;
    out->ambient_source = -1;
    /* Phase 19 D19-06: config mutated/forged after init also
     * fails closed -- unknown, counters reset, never a warning
     * step on an invalid config. */
    if (!mdeck_balance_config_valid(&mon->cfg)) {
        reset_counters(mon);
        return;
    }
    if ((right != NULL && right->present && right->address != 0x12)
            || (left != NULL && left->present && left->address != 0x13)) {
        out->status = MDECK_BAL_BAD_ADDRESS;
        return;
    }
    fresh_r = fresh(mon, right, now);
    fresh_l = fresh(mon, left, now);
    if (!fresh_r || !fresh_l) { reset_counters(mon); return; }
    if (!finite_d(right->boost_abs_kpa) || !finite_d(left->boost_abs_kpa)) {
        reset_counters(mon);
        return;
    }
    amb_r_ok = finite_d(right->ambient_kpa);
    amb_l_ok = finite_d(left->ambient_kpa);
    if (amb_r_ok && amb_l_ok) {
        out->gauge_right_kpa = right->boost_abs_kpa - right->ambient_kpa;
        out->gauge_left_kpa = left->boost_abs_kpa - left->ambient_kpa;
        out->has_gauge_right = out->has_gauge_left = 1;
        out->ambient_source = -1;
    } else if (amb_r_ok || amb_l_ok) {
        amb = amb_r_ok ? right->ambient_kpa : left->ambient_kpa;
        out->ambient_source = amb_r_ok ? 0x12 : 0x13;
        out->gauge_right_kpa = right->boost_abs_kpa - amb;
        out->gauge_left_kpa = left->boost_abs_kpa - amb;
        out->has_gauge_right = out->has_gauge_left = 1;
    }
    if (!out->has_gauge_right) { reset_counters(mon); return; }
    /* Plausibility bound (Phase 17 D17-05), same -100..450
     * kPa host bound as workers twin_boost: implausible bank
     * is unknown, gauges cleared, no headline/delta/weaker. */
    if (!(out->gauge_right_kpa >= -100.0 &&
          out->gauge_right_kpa <= 450.0) ||
        !(out->gauge_left_kpa >= -100.0 &&
          out->gauge_left_kpa <= 450.0)) {
        out->has_gauge_right = out->has_gauge_left = 0;
        out->gauge_right_kpa = out->gauge_left_kpa = 0;
        out->ambient_source = -1;
        reset_counters(mon);
        return;
    }
    /* Gauge difference, not absolute (Phase 12 D-M1). */
    out->delta_abs_kpa = fabs(out->gauge_right_kpa
                              - out->gauge_left_kpa);
    out->has_delta_abs = 1;
    out->headline_kpa = out->gauge_right_kpa < out->gauge_left_kpa
        ? out->gauge_right_kpa : out->gauge_left_kpa;
    out->has_headline = 1;
    if (out->gauge_right_kpa != out->gauge_left_kpa)
        out->weaker_bank = out->gauge_right_kpa < out->gauge_left_kpa
            ? 0x12 : 0x13;
    mean = (out->gauge_right_kpa + out->gauge_left_kpa) / 2.0;
    if (mean >= mon->cfg.min_mean_kpa && mean > 0) {
        out->delta_pct = 100.0 * out->delta_abs_kpa / mean;
        out->has_delta_pct = 1;
    }
    warm = finite_d(right->coolant_c)
        && right->coolant_c >= mon->cfg.warm_coolant_c
        && finite_d(left->coolant_c)
        && left->coolant_c >= mon->cfg.warm_coolant_c;
    if (!warm) {
        out->status = MDECK_BAL_SUPPRESSED_WARMUP;
        reset_counters(mon);
        return;
    }
    if (!mon->cfg.alert_enabled) {
        out->status = MDECK_BAL_ALERT_DISABLED;
        return;   /* Python: counters/key untouched on this path */
    }
    if (!mon->has_last_key || mon->last_right_t != right->t
            || mon->last_left_t != left->t) {
        /* Phase 19 D19-05 mirror: alternating replay A/B/A
         * advanced the debounce from two distinct pairs.  A
         * pair going backwards in either bank, or a backwards
         * evaluation clock, restarts the consecutive count. */
        if ((mon->has_last_key
                && (right->t < mon->last_right_t
                    || left->t < mon->last_left_t))
            || (mon->has_last_now && now < mon->last_now)) {
            mon->on_count = 0;
            mon->off_count = 0;
        }
        mon->has_last_key = 1;
        mon->last_right_t = right->t;
        mon->last_left_t = left->t;
        mon->has_last_now = 1;
        mon->last_now = now;
        step(mon, out);
    }
    out->status = mon->warning ? MDECK_BAL_WARNING : MDECK_BAL_OK;
}

int mdeck_connector_weight(int connector) {
    if (connector < 260 || connector > 274) return -1;
    return 533 - connector;
}

int mdeck_action_id(int connector, int slot) {
    if (connector < 260 || connector > 274 || slot < 0 || slot > 99)
        return -1;
    return 10000 + connector * 100 + slot;
}

int mdeck_classify_reply(int ecu, int expect_sid,
                         const unsigned char *payload, size_t len) {
    const unsigned char *uds;
    size_t ulen;
    /* QA p5: ecu/expect_sid were truncated to unsigned char, so
     * ecu=0x112 aliased 0x12 and ACCEPTed. Out-of-byte = never accept. */
    if (ecu < 0 || ecu > 0xFF || expect_sid < 0 || expect_sid > 0xFF)
        return MDECK_REPLY_DROP_LATE_ECU;
    if (payload == NULL || len < 2 || payload[1] != 0xF4)
        return MDECK_REPLY_DROP_NOT_FOR_TESTER;
    if (payload[0] != (unsigned char)ecu)
        return MDECK_REPLY_DROP_LATE_ECU;
    uds = payload + 2;
    ulen = len - 2;
    if (ulen >= 1 && uds[0] == 0x7F && ulen >= 2 && uds[1] != expect_sid)
        return MDECK_REPLY_DROP_STALE_NEGATIVE;
    if (ulen >= 1 && (uds[0] == 0x7E || uds[0] == 0x59 || uds[0] == 0x62)
            && uds[0] != (unsigned char)(expect_sid + 0x40))
        return MDECK_REPLY_DROP_STALE_POSITIVE;
    return MDECK_REPLY_ACCEPT;
}

/* ---- guardrails (mdeck/guardrails.py) ---- */

int mdeck_decode_dad6(const unsigned char *raw, size_t len,
                      double *volts_out) {
    double volts;
    if (raw == NULL || len != 2) return 0;
    volts = (((unsigned int)raw[0] << 8) | raw[1]) / 10.0;
    if (volts < 8.0 || volts > 17.0) return 0;
    if (volts_out != NULL) *volts_out = volts;
    return 1;
}

void mdeck_voltage_config_default(mdeck_voltage_config *cfg) {
    if (cfg == NULL) return;
    memset(cfg, 0, sizeof(*cfg));
    cfg->abort_below_v = 12.4;
    cfg->resume_at_or_above_v = 12.7;
    cfg->max_sample_age_s = 10.0;
}

int mdeck_voltage_config_valid(const mdeck_voltage_config *cfg) {
    if (cfg == NULL) return 0;
    if (!finite_d(cfg->abort_below_v)
            || !finite_d(cfg->resume_at_or_above_v)
            || !finite_d(cfg->max_sample_age_s)) return 0;
    if (!(8.0 <= cfg->abort_below_v
            && cfg->abort_below_v < cfg->resume_at_or_above_v
            && cfg->resume_at_or_above_v <= 17.0)) return 0;
    return cfg->max_sample_age_s > 0;
}

void mdeck_voltage_guard_init(mdeck_voltage_guard *g,
                              const mdeck_voltage_config *cfg) {
    if (g == NULL) return;
    memset(g, 0, sizeof(*g));
    if (cfg != NULL) g->cfg = *cfg;
    else mdeck_voltage_config_default(&g->cfg);
}

int mdeck_voltage_check(mdeck_voltage_guard *g, double volts,
                        double sample_t, double now, int *reason_out) {
    int reason, ok;
    double age;
    if (g == NULL) {
        if (reason_out != NULL) *reason_out = MDECK_VOLT_STALE;
        return 0;
    }
    age = now - sample_t;
    if (!mdeck_voltage_config_valid(&g->cfg)) {
        /* QA p5c2: NaN thresholds made every comparison false and
         * the guard returned OK at 11.0 V with an ancient sample.
         * Python VoltageConfig raises; C init is void, so the
         * check itself must fail closed on an invalid config. */
        reason = MDECK_VOLT_IMPLAUSIBLE;
        g->aborted = 1;
        ok = 0;
    } else if (!finite_d(sample_t) || !finite_d(now) || age < 0
            || age > g->cfg.max_sample_age_s) {
        reason = MDECK_VOLT_STALE;
        g->aborted = 1;
        ok = 0;
    } else if (!finite_d(volts) || volts < 8.0 || volts > 17.0) {
        reason = MDECK_VOLT_IMPLAUSIBLE;
        g->aborted = 1;
        ok = 0;
    } else if (g->aborted) {
        if (volts >= g->cfg.resume_at_or_above_v) {
            g->aborted = 0;
            reason = MDECK_VOLT_RECOVERED;
            ok = 1;
        } else {
            reason = MDECK_VOLT_STILL_ABORTED;
            ok = 0;
        }
    } else if (volts < g->cfg.abort_below_v) {
        reason = MDECK_VOLT_SAG;
        g->aborted = 1;
        ok = 0;
    } else {
        reason = MDECK_VOLT_OK;
        ok = 1;
    }
    if (reason_out != NULL) *reason_out = reason;
    return ok;
}

static int ascii_space(unsigned char c) {
    return c == ' ' || c == '\t' || c == '\n' || c == '\v'
        || c == '\f' || c == '\r';
}
static int ascii_alnum(unsigned char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')
        || (c >= '0' && c <= '9');
}
static unsigned char ascii_upper(unsigned char c) {
    return (c >= 'a' && c <= 'z') ? (unsigned char)(c - 'a' + 'A') : c;
}
static int vin_char(unsigned char c) {
    c = ascii_upper(c);
    if (c >= '0' && c <= '9') return 1;
    return c >= 'A' && c <= 'Z' && c != 'I' && c != 'O' && c != 'Q';
}
/* Stripped span [lo,hi) of a NUL-terminated string. */
static void strip_span(const char *s, size_t *lo, size_t *hi) {
    size_t a = 0, b = strlen(s);
    while (a < b && ascii_space((unsigned char)s[a])) a++;
    while (b > a && ascii_space((unsigned char)s[b - 1])) b--;
    *lo = a; *hi = b;
}

int mdeck_mask_vin(const char *vin, char *out, size_t cap) {
    size_t lo, hi, i;
    int valid = 0;
    if (out == NULL || cap < 18) return -1;
    if (vin != NULL) {
        strip_span(vin, &lo, &hi);
        if (hi - lo == 17) {
            valid = 1;
            for (i = 0; i < 17; i++)
                if (!vin_char((unsigned char)vin[lo + i])) valid = 0;
        }
    }
    if (!valid) {
        memset(out, '*', 17);
        out[17] = '\0';
        return 0;
    }
    for (i = 0; i < 3; i++)
        out[i] = (char)ascii_upper((unsigned char)vin[lo + i]);
    memset(out + 3, '*', 11);
    for (i = 0; i < 3; i++)
        out[14 + i] = (char)ascii_upper((unsigned char)vin[lo + 14 + i]);
    out[17] = '\0';
    return 1;
}

int mdeck_scrub_vins(const char *text, char *out, size_t cap) {
    size_t n, i = 0;
    int count = 0;
    if (text == NULL || out == NULL) return -1;
    n = strlen(text);
    if (cap < n + 1) return -1;
    while (i < n) {
        int match = 0;
        if (i + 17 <= n
                && (i == 0 || !ascii_alnum((unsigned char)text[i - 1]))
                && (i + 17 == n
                    || !ascii_alnum((unsigned char)text[i + 17]))) {
            size_t j;
            match = 1;
            for (j = 0; j < 17; j++)
                if (!vin_char((unsigned char)text[i + j])) match = 0;
        }
        if (match) {
            char masked[18];
            char token[18];
            memcpy(token, text + i, 17);
            token[17] = '\0';
            mdeck_mask_vin(token, masked, sizeof(masked));
            memcpy(out + i, masked, 17);
            i += 17;
            count++;
        } else {
            out[i] = text[i];
            i++;
        }
    }
    out[n] = '\0';
    return count;
}

int mdeck_vin_matches_local(const char *candidate,
                            const char *expected) {
    size_t clo, chi, elo, ehi, i;
    if (candidate == NULL || expected == NULL) return 0;
    strip_span(candidate, &clo, &chi);
    strip_span(expected, &elo, &ehi);
    if (chi - clo != 17 || ehi - elo != 17) return 0;
    for (i = 0; i < 17; i++)
        if (ascii_upper((unsigned char)candidate[clo + i])
                != ascii_upper((unsigned char)expected[elo + i]))
            return 0;
    return 1;
}

int mdeck_accent_guard_init(mdeck_accent_guard *g, int pending,
                            int healthy, int armed) {
    if (g == NULL) return 0;
    memset(g, 0, sizeof(*g));
    if (pending < 0 || pending > 1000 || healthy < 0 || healthy > 1000)
        return 0;
    g->pending = pending;
    g->healthy = healthy;
    g->armed = armed != 0;
    return 1;
}

int mdeck_accent_apply(mdeck_accent_guard *g,
                       int factory_backup_verified) {
    if (g == NULL || factory_backup_verified != 1) return 0;
    g->pending = 0;
    g->healthy = 0;
    g->armed = 1;
    return 1;
}

int mdeck_accent_on_start(mdeck_accent_guard *g) {
    if (g == NULL || !g->armed) return 0;
    if (g->pending >= MDECK_GUARD_FAILED_STARTS) return 1;
    g->pending += 1;
    return 0;
}

int mdeck_accent_on_healthy(mdeck_accent_guard *g, double ran_ms) {
    if (g == NULL || !g->armed) return 0;
    if (!finite_d(ran_ms) || ran_ms < MDECK_GUARD_HEALTHY_MS) return 0;
    g->pending = 0;
    /* Saturate: healthy == INT_MAX (out-of-contract struct) was
     * signed-overflow UB on += 1 (phase 6, UBSan). */
    if (g->healthy < 1000000) g->healthy += 1;
    if (g->healthy >= MDECK_GUARD_HEALTHY_STARTS) {
        g->armed = 0;
        return 1;
    }
    return 0;
}

void mdeck_accent_restore(mdeck_accent_guard *g) {
    if (g == NULL) return;
    g->pending = 0;
    g->healthy = 0;
    g->armed = 0;
}

int mdeck_accent_serialize(const mdeck_accent_guard *g, char *out,
                           size_t cap) {
    /* Manual formatting: no stdio in the portable logic. */
    char tmp[40];
    size_t n = 0;
    int vals[2], i;
    static const char *labels[2] = {"pending=", " healthy="};
    if (g == NULL || out == NULL) return -1;
    if (!g->armed) {
        if (cap < 1) return -1;
        out[0] = '\0';
        return 0;
    }
    vals[0] = g->pending; vals[1] = g->healthy;
    for (i = 0; i < 2; i++) {
        const char *s = labels[i];
        char digits[12];
        int d = 0, v = vals[i];
        while (*s) tmp[n++] = *s++;
        {
            /* Unsigned magnitude: -INT_MIN is signed-overflow UB
             * (phase 6). tmp sized for two INT_MIN fields + labels
             * + newline exactly; keep the bound obvious. */
            unsigned int mag = v < 0
                ? (unsigned int)(-(v + 1)) + 1u : (unsigned int)v;
            if (v < 0) tmp[n++] = '-';
            if (mag == 0) digits[d++] = '0';
            while (mag > 0) {
                digits[d++] = (char)('0' + (int)(mag % 10u));
                mag /= 10u;
            }
        }
        while (d > 0) tmp[n++] = digits[--d];
    }
    tmp[n++] = '\n';
    if (cap < n + 1) return -1;
    memcpy(out, tmp, n);
    out[n] = '\0';
    return (int)n;
}

static const char *parse_count(const char *p, long *value, int *ok) {
    int neg = 0, sig = 0;
    long v = 0;
    *ok = 0;
    if (*p == '+' || *p == '-') { neg = *p == '-'; p++; }
    if (*p < '0' || *p > '9') return p;
    while (*p >= '0' && *p <= '9') {
        if (*p != '0' || sig > 0) sig++;
        if (sig <= 4) v = v * 10 + (*p - '0');
        p++;
    }
    if (sig > 4) return p;   /* >9999: Python fresh-probation path */
    *value = neg ? -v : v;
    *ok = 1;
    return p;
}

void mdeck_accent_parse(const char *text, mdeck_accent_guard *g) {
    const char *p;
    if (g == NULL) return;
    long pending, healthy;
    int ok1, ok2;
    mdeck_accent_guard_init(g, 0, 0, 0);
    if (text == NULL || text[0] == '\0') return;
    g->armed = 1;            /* unreadable = fresh probation */
    p = text;
    while (ascii_space((unsigned char)*p)) p++;
    if (strncmp(p, "pending=", 8) != 0) return;
    p = parse_count(p + 8, &pending, &ok1);
    if (!ok1) return;
    while (ascii_space((unsigned char)*p)) p++;
    if (strncmp(p, "healthy=", 8) != 0) return;
    p = parse_count(p + 8, &healthy, &ok2);
    if (!ok2) return;
    if (pending < 0 || pending > 1000 || healthy < 0 || healthy > 1000)
        return;
    g->pending = (int)pending;
    g->healthy = (int)healthy;
}

int mdeck_plan_savediag(double free_bytes, long long existing_count,
                        const long long *section_sizes, size_t n_sizes,
                        mdeck_savediag_plan *out) {
    size_t i;
    long long used = 0;
    if (out == NULL) return -1;
    memset(out, 0, sizeof(*out));
    if (existing_count < 0 || existing_count > 64) return -1;
    if (n_sizes > 0 && section_sizes == NULL) return -1;
    for (i = 0; i < n_sizes; i++)
        if (section_sizes[i] < 0) return -1;
    if (!finite_d(free_bytes)
            || free_bytes < (double)MDECK_SAVEDIAG_FLOOR_FREE_BYTES)
        return 0;
    out->ok = 1;
    out->delete_oldest = existing_count
        > MDECK_SAVEDIAG_MAX_SNAPSHOTS - 1
        ? existing_count - (MDECK_SAVEDIAG_MAX_SNAPSHOTS - 1) : 0;
    out->section_budget_bytes = MDECK_SAVEDIAG_CAP_BYTES
        - MDECK_SAVEDIAG_CLOSING_RESERVE_BYTES;
    for (i = 0; i < n_sizes; i++) {
        if (section_sizes[i] > out->section_budget_bytes - used) {
            out->stopped_full = 1;
            break;
        }
        used += section_sizes[i];
    }
    out->sections_used_bytes = used;
    return 1;
}
