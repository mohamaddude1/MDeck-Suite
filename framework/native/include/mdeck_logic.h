/* MDeck portable logic (phase 5): C99, no QNX/BMW headers, no I/O.
 *
 * This is the host-compilable extraction of the Python decision logic in
 * mdeck/f90logic.py + mdeck/scan.py + mdeck/input.py. It decides; it
 * never sends. Shared vectors in tests/vectors.txt are run through both
 * this C code and the Python originals and must agree line for line
 * (framework/tests/test_phase5_native.py).
 *
 * Licence: MDeck code derived from MIT cores (CalgonDD v1.8.9,
 * iDriveDeck 9c947a55, OwlDrive v2.34); notices in the release bundle.
 * No BMW/QNX proprietary headers or libraries are included or needed.
 */
#ifndef MDECK_LOGIC_H
#define MDECK_LOGIC_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---- read-only scan allowlist (mdeck/scan.py check_read_only) ---- */
/* Exact bytes only: 3E 00; 19 02 {0C,FF,AF}; 22 {F187,F18C,F101,F197}.
 * Clear/session/security/write/routine can never pass. NULL refused. */
int mdeck_read_only_allowed(const unsigned char *uds, size_t len);

/* ---- vehicle gate (mdeck/f90logic.py VehicleGate.parked_speed0) ---- */
/* park: 1 = positive Park, 0 = not Park, -1 = unknown (fail closed).
 * speed_kmh: NaN/inf = unknown. Returns 1 only for fresh Park + 0. */
enum mdeck_gate_reason {
    MDECK_GATE_OK = 0,
    MDECK_GATE_CLOCK_INVALID = 1,
    MDECK_GATE_STALE = 2,
    MDECK_GATE_PARK_UNCONFIRMED = 3,
    MDECK_GATE_SPEED_UNKNOWN = 4,
    MDECK_GATE_SPEED_NONZERO = 5
};
int mdeck_gate_parked_speed0(double t, int park, double speed_kmh,
                             double now, double max_age_s,
                             int *reason_out);

/* ---- twin-DME bank balance (mdeck/f90logic.py BankBalanceMonitor) ---- */
enum mdeck_balance_status {
    MDECK_BAL_OK = 0,
    MDECK_BAL_WARNING = 1,
    MDECK_BAL_UNKNOWN = 2,
    MDECK_BAL_SUPPRESSED_WARMUP = 3,
    MDECK_BAL_ALERT_DISABLED = 4,
    MDECK_BAL_BAD_ADDRESS = 5   /* Python raises ValueError here */
};

typedef struct {
    double stale_s;
    double warm_coolant_c;
    int alert_enabled;          /* thresholds UNVERIFIED: ship 0 */
    double warn_on_pct, warn_off_pct;
    double warn_on_abs_kpa, warn_off_abs_kpa;
    double min_mean_kpa;
    int debounce_on, debounce_off;
} mdeck_balance_config;

typedef struct {
    int present;                /* 0 = sample missing entirely */
    int address;                /* must be slot address 0x12 / 0x13 */
    double t;
    double boost_abs_kpa;       /* NaN = missing/invalid */
    double ambient_kpa;         /* NaN = missing */
    double coolant_c;           /* NaN = missing */
} mdeck_bank_sample;

typedef struct {
    int status;                 /* enum mdeck_balance_status */
    int has_headline; double headline_kpa;   /* lower bank, both fresh */
    int has_gauge_right; double gauge_right_kpa;
    int has_gauge_left; double gauge_left_kpa;
    int has_delta_abs; double delta_abs_kpa;
    int has_delta_pct; double delta_pct;     /* absent near zero mean */
    int weaker_bank;            /* 0x12/0x13, or -1 */
    int ambient_source;         /* 0x12/0x13, or -1 (each bank its own) */
} mdeck_balance_reading;

typedef struct {
    mdeck_balance_config cfg;
    int warning;
    int on_count, off_count;
    int has_last_key;
    double last_right_t, last_left_t;
    int has_last_now;           /* Phase 19 D19-05 replay guard */
    double last_now;
} mdeck_balance_monitor;

/* Defaults identical to Python BalanceConfig(). */
void mdeck_balance_config_default(mdeck_balance_config *cfg);
/* 1 if config passes the same validation as Python __post_init__. */
int mdeck_balance_config_valid(const mdeck_balance_config *cfg);
void mdeck_balance_monitor_init(mdeck_balance_monitor *mon,
                                const mdeck_balance_config *cfg);
/* One evaluation. Re-evaluating the same sample pair never advances
 * debounce; a pair/clock going backwards restarts the consecutive
 * count (replay cannot accumulate). An invalid config (forged or
 * mutated after init) fails closed: status unknown, no warning
 * step. Warning state survives data loss (status says unknown). */
void mdeck_balance_evaluate(mdeck_balance_monitor *mon,
                            const mdeck_bank_sample *right,
                            const mdeck_bank_sample *left,
                            double now, mdeck_balance_reading *out);

/* ---- allocation arithmetic (installer.py weight, input.py blocks) ---- */
/* 533-connector for 260..274 (274 reserved), else -1. */
int mdeck_connector_weight(int connector);
/* 10000+connector*100+slot for connector 260..274, slot 0..99, else -1. */
int mdeck_action_id(int connector, int slot);

/* ---- HSFZ reply classification (scan.py transport/engine defence) ---- */
/* Classify a reply UDS payload for `ecu` awaiting service `expect_sid`,
 * given the frame's source/target bytes. Mirrors the drop rules:
 * wrong target, wrong source (late answer), stale SID, stale negative. */
enum mdeck_reply_class {
    MDECK_REPLY_ACCEPT = 0,
    MDECK_REPLY_DROP_NOT_FOR_TESTER = 1,  /* payload[1] != 0xF4 / short */
    MDECK_REPLY_DROP_LATE_ECU = 2,        /* payload[0] != ecu */
    MDECK_REPLY_DROP_STALE_NEGATIVE = 3,  /* 7F for another service */
    MDECK_REPLY_DROP_STALE_POSITIVE = 4   /* 7E/59/62 for another svc */
};
int mdeck_classify_reply(int ecu, int expect_sid,
                         const unsigned char *payload, size_t len);

/* ---- guardrails (mdeck/guardrails.py, phase 5 cycle 2) ---- */
/* ASCII domain: Python also strips/matches some Unicode whitespace and
 * digits; the C port is byte/ASCII only (stated, vector domain ASCII).
 * Strings are NUL-terminated; embedded NULs are outside the C API. */

/* BDC DA D6: 2-byte big-endian u16/10 V, sanity 8..17 V.
 * Returns 1 and sets *volts_out, else 0 (unknown, never guessed). */
int mdeck_decode_dad6(const unsigned char *raw, size_t len,
                      double *volts_out);

typedef struct {
    double abort_below_v;       /* default 12.4, UNVERIFIED placeholder */
    double resume_at_or_above_v;/* default 12.7 (hysteresis) */
    double max_sample_age_s;    /* default 10 */
} mdeck_voltage_config;
typedef struct {
    mdeck_voltage_config cfg;
    int aborted;
} mdeck_voltage_guard;
enum mdeck_voltage_reason {
    MDECK_VOLT_OK = 0,
    MDECK_VOLT_STALE = 1,        /* missing/stale/future sample */
    MDECK_VOLT_IMPLAUSIBLE = 2,  /* NaN/inf or outside 8..17 V */
    MDECK_VOLT_SAG = 3,          /* below abort threshold */
    MDECK_VOLT_STILL_ABORTED = 4,/* below resume threshold */
    MDECK_VOLT_RECOVERED = 5     /* new scan may start; no auto-resume */
};
void mdeck_voltage_config_default(mdeck_voltage_config *cfg);
int mdeck_voltage_config_valid(const mdeck_voltage_config *cfg);
void mdeck_voltage_guard_init(mdeck_voltage_guard *g,
                              const mdeck_voltage_config *cfg);
/* 1 = scan may proceed. Fail-closed; check order mirrors Python:
 * stale, then implausible, then recovery, then sag. */
int mdeck_voltage_check(mdeck_voltage_guard *g, double volts,
                        double sample_t, double now, int *reason_out);

/* VIN masking: valid 17-char VIN -> WMI + 11 '*' + last 3 (upper).
 * Anything else -> 17 '*'. out must hold 18 bytes. Returns 1 if the
 * input was a well-formed VIN, 0 if fully masked, -1 on NULL out. */
int mdeck_mask_vin(const char *vin, char *out, size_t cap);
/* Mask every VIN-shaped token in text (underscore is a boundary,
 * adjacent [A-Za-z0-9] is not). Returns count masked, or -1 if out
 * is too small/NULL. Output length equals input length. */
int mdeck_scrub_vins(const char *text, char *out, size_t cap);
/* Local equality only (strip + case-fold, both exactly 17 chars;
 * alphabet deliberately not checked, mirroring Python). */
int mdeck_vin_matches_local(const char *candidate, const char *expected);

/* Accent probation (CalgonDD picture_guard port). */
#define MDECK_GUARD_FAILED_STARTS 3
#define MDECK_GUARD_HEALTHY_STARTS 3
#define MDECK_GUARD_HEALTHY_MS 60000.0
typedef struct { int pending, healthy, armed; } mdeck_accent_guard;
/* 1 if counts in 0..1000 (Python constructor), else 0, guard zeroed. */
int mdeck_accent_guard_init(mdeck_accent_guard *g, int pending,
                            int healthy, int armed);
/* 1 = armed; refuses (0) unless factory_backup_verified == 1. */
int mdeck_accent_apply(mdeck_accent_guard *g,
                       int factory_backup_verified);
/* 1 = restore factory now. */
int mdeck_accent_on_start(mdeck_accent_guard *g);
/* 1 = probation complete (>=60 s starts x3). */
int mdeck_accent_on_healthy(mdeck_accent_guard *g, double ran_ms);
void mdeck_accent_restore(mdeck_accent_guard *g);
/* "pending=N healthy=M\n" if armed else "". Returns length, -1 small. */
int mdeck_accent_serialize(const mdeck_accent_guard *g, char *out,
                           size_t cap);
/* NULL/"" = not armed; unreadable = fresh probation (armed, 0/0),
 * mirroring upstream fscanf tolerance (signs, spacing, trailing junk,
 * huge counts). Always succeeds for non-NULL g. */
void mdeck_accent_parse(const char *text, mdeck_accent_guard *g);

/* SaveDiag planner (upstream CAP_KB/FLOOR_KB numbers). */
#define MDECK_SAVEDIAG_CAP_BYTES (3072LL * 1024LL)
#define MDECK_SAVEDIAG_FLOOR_FREE_BYTES (102400LL * 1024LL)
#define MDECK_SAVEDIAG_CLOSING_RESERVE_BYTES 1024LL
#define MDECK_SAVEDIAG_MAX_SNAPSHOTS 5LL
typedef struct {
    int ok;
    long long delete_oldest;
    long long section_budget_bytes;
    long long sections_used_bytes;
    int stopped_full;
} mdeck_savediag_plan;
/* 1 = save allowed, 0 = refused (free unknown/below floor),
 * -1 = invalid input (Python raises ValueError). A section that would
 * cross the budget is omitted whole and planning stops (conservative
 * vs upstream truncation; same as Python). */
int mdeck_plan_savediag(double free_bytes, long long existing_count,
                        const long long *section_sizes, size_t n_sizes,
                        mdeck_savediag_plan *out);

#ifdef __cplusplus
}
#endif
#endif /* MDECK_LOGIC_H */
