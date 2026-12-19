/* MDeck Phase 9 native workers: portable C99, no QNX/BMW headers, no I/O.
 *
 * Portable write-sequence logic for connectors 260-269 (+272 tune
 * slot interlocks): gauges/twin-bank, shift, warm-up, launch, fault
 * scan/clear, exhaust flap, MStrobe actuation, MTools
 * accent/effects/restart, MService CBS/history validators +
 * fail-closed standalone plans, SaveDiag, Sport/xDrive.  This is
 * NOT the full payload: the history copy/marker/rewrite and CBS
 * poll sequences are Python-canonical (workers.py) and not yet
 * ported to C, tune vendor bytes are placeholder-only here, and
 * there is no HSFZ transport/lease client, RHMI plugin,
 * DescFiles, worker mains, witness acquisition, accent file
 * worker, UI/launcher, signing/update or staging in this code
 * (native QNX payload 0/15; see framework/native/README.md).
 * Functions return
 * action plans (ecu + UDS bytes) for the QNX worker to send under the
 * diagnostic lease; state machines consume reply codes. Hand-back and
 * restore plans are always available and never gated (handback=1).
 * Confirm + fresh Park/speed-0 witnesses interlock every actuation.
 * Confirm contract (Phase 13 D-M2): canonical confirm=1 does NOT
 * name a target; the adapter/UI layer must require a named confirm
 * ("flap:open", "tune:2", ...) before requesting a canonical plan.
 * Never expose the bare canonical confirm directly to a UI.
 *
 * Mirror of framework/mdeck/workers.py; shared vectors in
 * tests/vectors_workers.txt must agree line for line (gcc + clang,
 * ASan/UBSan). DID 4205/586F use the upstream unsigned forms
 * with sentinel/range rejection; 586F low-pressure signedness
 * is still UNVERIFIED on this F90 (the s16-hPa form is not
 * identical at sentinel/high raw and is not used); other
 * channels pass raw flagged unverified. DA2E Park encoding unresolved:
 * uncalibrated decode fails closed. Twin DME 0x12/0x13 never merged;
 * KAFAS 0x5D. AirPlay GPL receiver is separate and not in this code;
 * NBT-AAD via NBTApps is foreign, detection-only: never
 * installed/updated/removed/renumbered by MDeck, HSFZ-only
 * diagnostics, no second Android Auto path, no HUD/cluster
 * sender. Licence: MDeck code derived from MIT cores
 * (CalgonDD v1.8.9, iDriveDeck 9c947a55, OwlDrive v2.34); upstream
 * notices preserved in the release bundle. No BMW proprietary data.
 */
#ifndef MDECK_WORKERS_H
#define MDECK_WORKERS_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum mdeck_w_status {
    MW_OK = 0, MW_GATE = 1, MW_CONFIRM = 2, MW_INVALID = 3,
    MW_PROBE = 4, MW_OWNER = 5, MW_UNRESOLVED = 6
};
enum mdeck_w_kind { MW_DIAG = 1, MW_FILE_OP = 2, MW_RESTART = 3,
                    MW_EFFECT = 4, MW_PLACEHOLDER = 5 };
/* MW_PLACEHOLDER actions are abstract plans, never wire bytes:
 * a transport must refuse them (kind != MW_DIAG or ecu == 0). */
#define MW_UNKNOWN (-2147483647 - 1)
#define MW_MAX_ACTIONS 32
/* 128: service-history add request is 4 + up to 123 record bytes
 * (CalgonDD sh_request.h SH_MAX_REQUEST=127) at HU 0x63. */
#define MW_MAX_DATA 128

typedef struct {
    int ecu;
    int kind;
    int len;
    int handback;      /* ungated hand-back/restore step */
    int unverified;    /* UNVERIFIED on this F90, labelled */
    int conditional;   /* unsendable until named evidence exists */
    unsigned char data[MW_MAX_DATA];
} mdeck_action;

typedef struct {
    int status;
    int n;
    mdeck_action actions[MW_MAX_ACTIONS];
} mdeck_plan;

/* Fresh Park (1) + speed 0 (milli-km/h) within max_age_ms. Else closed. */
int mw_gate_ok(int park, int64_t speed_mkph, int64_t age_ms, int64_t max_age_ms);
/* DA2E decode: uncalibrated -> -1 unknown always (fail closed). */
int mw_da2e_park(int b3, int b4, int calibrated, int park_b3, int park_b4,
                 int witness, int need_witness);

int mw_witness_read_plan(mdeck_plan *plan);
/* samples: P,R,N,D each (b3,b4,selector; selector -1 = witness
 * not captured, Phase 14); out[4] calibrated,
 * park_b3, park_b4, need_witness; returns 1 calibrated 0 refused. */
int mw_da2e_calibration(const int samples[12], int out[4]);

/* 260 Gauges: upstream unsigned 4205/586F forms only. */
int64_t mw_decode_4205_milli_kpa(int64_t raw);
int64_t mw_decode_586f_milli_bar(int64_t raw);
/* out[5]: status, headline, delta, weaker_ecu, alert (off by
 * default).  Gauge bound -100000..450000 mkPa, stale <=60000 ms
 * (Phase 14 host bounds); implausible bank = silent/unknown. */
void mw_twin_boost(int64_t right_mkpa, int64_t left_mkpa, int64_t right_age_ms,
                   int64_t left_age_ms, int alert_enabled,
                   int64_t alert_delta_mkpa, int64_t stale_ms, int64_t out[5]);

/* 261 Shift: out[2] state, lights. Target 6000-8000. */
void mw_shift_lamp(int64_t rpm, int64_t target, int prev_on, int64_t out[2]);

/* 262 Warm-up */
typedef struct { int64_t coolant_target_mc, oil_target_mc; int need, count,
                 ready; } mw_warmup;
void mw_warmup_init(mw_warmup *w, int64_t coolant_mc, int64_t oil_mc, int need);
void mw_warmup_update(mw_warmup *w, int64_t coolant_mc, int64_t oil_mc,
                      int64_t out[3]);

/* 263 Launch: 8 upstream modes, interpolation, lift abort, best. */
typedef struct {
    int mode, state;
    int64_t last_ms, last_mkph, start_ms, peak_mkph;
    int64_t split_ms, result_ms, best_ms;  /* best_ms = current mode */
    int64_t last_kph, last_zero_ms, first_ms, first_kph;
    int64_t change_ms, change_kph, peak_kph;
    int start_refined;
    int64_t best_by_mode[8];
} mw_launch;
void mw_launch_init(mw_launch *t, int mode);
int mw_launch_set_mode(mw_launch *t, int mode);
int mw_launch_update(mw_launch *t, int64_t now_ms, int64_t mkph);

/* 264 scan plan: mode 0 full36 1 quick17 2 group 3 single.
 * Returns status; addresses into out (cap 36), count in *n. */
int mw_scan_plan(int mode, int group, int address, int *out, int *n);

/* 264 clear flow state machine (see workers.py ClearFlow). */
typedef struct { int ecu, state, extended, reread_fails;
                 int erase_ok, info_ok, session_ok,
                     session_needed; } mw_clear;
void mw_clear_init(mw_clear *c);
/* DME-only (0x12/0x13 separately); snapshot_count and
 * confirm_named_count must equal fault_count; ignition_on=1,
 * engine_on=0, confirm=1 exactly. */
int mw_clear_start(mw_clear *c, int ecu, int64_t fault_count, int park,
                   int64_t speed_mkph, int64_t age_ms, int confirm,
                   int64_t snapshot_count, int64_t confirm_named_count,
                   int ignition_on, int engine_on,
                   mdeck_plan *plan, int64_t *delay_ms);
/* Reply codes: 0 positive (re-read: zero DTCs), 1 nrc21,
 * 2 session-class, 3 other-NRC, 4 no-answer, 5 re-read faults
 * remain, 6 malformed. State 7 verified requires positive
 * erase + info erase + session (when needed) + zero-DTC
 * re-read; otherwise terminal state 9 not-verified (Phase 11 H3). */
int mw_clear_reply(mw_clear *c, int code, mdeck_plan *plan,
                   int64_t *delay_ms);
int mw_clear_retry_reread(mw_clear *c, mdeck_plan *plan, int64_t *delay_ms);
/* Phase 14 abandon: in-flight (1-6,8) -> terminal 9 not-verified,
 * restore hand-back iff 10 03 was emitted, never a second erase. */
int mw_clear_abandon(mw_clear *c, mdeck_plan *plan, int64_t *delay_ms);

/* 264 exhaust flap: mode 0 hand-back (always) 1 open 2 closed.
 * Variant resolution is upstream force/NRC: mw_flap_variant(stage,
 * reply) with stages 0 release60FD 1 release611E 2 forceV1
 * 3 forceV2 4 forceV3 5 release60C1 6 forceV4; returns variant
 * 1-4, 0 abort, or negative next step (-1 rel611E -2 forceV1
 * -3 forceV2 -4 forceV3 -5 rel60C1 -6 forceV4). */
int mw_flap_actions(int mode, int variant, int owner, int park,
                    int64_t speed_mkph, int64_t age_ms, int confirm,
                    mdeck_plan *plan);
int mw_flap_variant(int stage, int reply);
/* Parse 2F reply: 0 positive, 1 NRC13, 2 NRC22/31, 3 other NRC,
 * 4 no-answer/malformed/wrong-echo/pending (second bank withheld). */
int mw_flap_reply_class(const unsigned char *reply, int len,
                        int hi, int lo);
/* Parsed final NRC byte, or -1 (positive/no-answer/pending/
 * malformed): threaded into the hand-back chain (Phase 14
 * D-M1; class 2 conflates NRC 22/31, regulated falls through
 * only on 0x31). */
int mw_flap_reply_nrc(const unsigned char *reply, int len,
                      int hi, int lo);
/* Next hand-back identifier index or -1 done. nrc/prev_class
 * -1 = none/unknown context. Regulated 611E falls through
 * only on NRC 0x31; unknown positive 60FD -> 611E is terminal
 * (vacuum only on double failure). Vacuum 60C1 actions are
 * unverified=1 in every chain (D-M2). */
int mw_flap_handback_next(int variant, int index, int reply_class,
                          int nrc, int prev_class);
int mw_flap_probe_actions(int next_step, int mode, int owner, int park,
                          int64_t speed_mkph, int64_t age_ms, int confirm,
                          int *stage_sent, mdeck_plan *plan);

/* FLM pacing: min toggle interval + timeout cooldown backoff
 * (host bounds 0..60000 ms, timeout counter saturates at 1000;
 * hand-back never paced).  Index 0=0x43 1=0x44. */
typedef struct {
    int64_t min_toggle_ms, cooldown_ms;
    int64_t last_ms[2], cooldown_until_ms[2];
    int timeouts[2];
} mw_flm_pacer;
void mw_flm_pacer_init(mw_flm_pacer *p, int64_t min_toggle_ms,
                       int64_t cooldown_ms);
/* 1 allowed 0 wait (*wait_ms set); handback always allowed. */
int mw_flm_pace_check(mw_flm_pacer *p, int ecu, int64_t now_ms,
                      int handback, int64_t *wait_ms);
void mw_flm_pace_record(mw_flm_pacer *p, int ecu, int64_t now_ms);
/* Timeout: stop hand-back plan + cooldown; returns cooldown
 * until ms, or -1 on bad input. */
int64_t mw_flm_pace_timeout(mw_flm_pacer *p, int ecu,
                            int64_t now_ms, mdeck_plan *plan);
void mw_flm_pace_success(mw_flm_pacer *p, int ecu);

/* 265 MStrobe: mask bits mirror/rear/FLM/timed (see workers.py). */
/* confirm=1 exactly and session_mask covering mask (sessions
 * opened via mw_strobe_sessions first) are required per step.
 * pwm drives held + FLM: pwm=0 is a dark step (held hand-back,
 * FLM routine stop, timed bits forced ticks=1 end, handback=1),
 * never held-on at 100 (Phase 14 D-L4). */
/* FLM bits with pwm>0 require pacer + now_ms (Phase 17
 * D17-06 canonical pacing; NULL pacer/bad clock/paced side
 * refuses the whole step, MW_GATE/MW_INVALID, nothing
 * emitted).  pwm=0 FLM stop hand-back never paced. */
int mw_strobe_step(int mask, int pwm, int ticks, int park,
                   int64_t speed_mkph, int64_t age_ms, int confirm,
                   int session_mask, int64_t now_ms,
                   mw_flm_pacer *pacer, mdeck_plan *plan);
/* always available; mask ignored, alias of stop-all (FIX2 D-M4) */
int mw_strobe_stop(int mask, mdeck_plan *plan);
int mw_strobe_stop_all(mdeck_plan *plan);  /* full hand-back, any mask */
int mw_strobe_sessions(int mask, int park, int64_t speed_mkph, int64_t age_ms,
                       int confirm, mdeck_plan *plan);
int mw_lamp_allowed(int d542, unsigned code, unsigned on);
/* Canonical strobe constructors: brake pair, timed caps/allowlist,
 * held linearity label.  Status + plan like other mw_* plans. */
int mw_strobe_timed_action(int fn, int ticks, mdeck_plan *plan);
int mw_strobe_brake_actions(int ticks, mdeck_plan *plan);
int mw_strobe_held_action(int output, int value, mdeck_plan *plan);
/* FLM01 channel map CAR-PROVEN on the maintainer's F90 2026-12-14 (map
 * only, not whole app; symmetric 0x43/0x44; CHn = nth pair):
 * DRL/ring CH1+10, low CH2+3+9, high CH5+7, cornering CH6,
 * side marker CH4, nothing CH8+11+12, NO front-indicator
 * channel (mirror-repeater/BDC route).  Element codes:
 * 0 drl 1 low 2 high 3 cornering 4 side_marker 5 indicator
 * 6 none.  Low/none/indicator refused on (dipped rule);
 * pwm=0 refused for every element/channel (all-zero frame is
 * invalid, routine stop is the only off; Phase 13 D-L3). */
int mw_flm_element_plan(int ecu, int element, int pwm,
                        mdeck_plan *plan);
int mw_flm_channel_plan(int ecu, int channel, int pwm,
                        mdeck_plan *plan);
/* 266 MTools */
/* Restart gated (confirm=1 + Park/speed-0) for apply and restore;
 * restore file-op always emitted, restart only when gated. */
int mw_accent_plan(int64_t rgb, int backup_verified, int probation_armed,
                   int park, int64_t speed_mkph, int64_t age_ms, int confirm,
                   mdeck_plan *plan);
int mw_effect_plan(int effect, mdeck_plan *plan);
int mw_restart_plan(int park, int64_t speed_mkph, int64_t age_ms, int confirm,
                    mdeck_plan *plan);

/* 267 MService */
int mw_cbs_owner(int item);
/* out[8]: id value unit status count avail month year; 1 ok 0 bad */
int mw_cbs_parse_item(const unsigned char *raw, int len, int64_t out[8]);
int mw_cbs_reset_plan(int item, int version, int park, int64_t speed_mkph,
                      int64_t age_ms, int confirm, int before_saved,
                      mdeck_plan *plan);
int mw_cbs_reset_took(const int64_t before[8], const int64_t after[8]);
int mw_history_plan(int op, const unsigned char *record, int record_len,
                    int park, int64_t speed_mkph, int64_t age_ms, int confirm,
                    int backup_saved, const unsigned char *preview,
                    int preview_len, mdeck_plan *plan);
int mw_cbs_refusal_plan(int item, int cluster_version, mdeck_plan *plan);
/* 22 F150 reply -> CBS version for this F90 family, or -1
 * (unknown/foreign/wrong-ECU: fail closed).  Index via out. */
int mw_cbs_family_version(int ecu, const unsigned char *reply, int len,
                          int *index_out);
int mw_history_record_valid(const unsigned char *record, int len,
                            int new_entry);
int mw_cbs_before_plan(int item, mdeck_plan *plan);

/* 268 SaveDiag: out[4] delete_oldest budget used stopped_full */
int mw_savediag_plan(int64_t free_bytes, int64_t existing,
                     const int64_t *section_sizes, int n_sizes, int64_t out[4]);
uint32_t mw_fnv1a(const unsigned char *data, size_t len);

/* 269 Sport channel + xDrive switch */
void mw_sport_channel(int64_t did, int64_t raw, int64_t out[2]);
/* Identity gate (Phase 17 D17-02): write only on iDriveDeck
 * verified-write F150 indices 0F1860/0F2510/0F2850; DSC_G11
 * 0F2100 (this F90)/unknown/none = status-only, MW_GATE, no
 * bypass.  dsc_index 0 = none bound. */
/* wrote: 1 only once a 2E DBE1 write was emitted (RD17-01:
 * state 3 alone cannot distinguish write read-back from
 * verify-only status read). */
typedef struct { int state, target, tries, polls, dsc_index, wrote; }
    mw_xdrive;
void mw_xdrive_init(mw_xdrive *x);
/* 22 F150 reply from DSC: 1 verified-write, 0 status-only
 * (known or unknown index), -1 malformed/wrong ECU. */
int mw_xdrive_identity(int ecu, const unsigned char *reply, int len,
                       int *index_out);
int mw_xdrive_status_plan(mdeck_plan *plan);
int mw_xdrive_start(mw_xdrive *x, int target, int capability, int park,
                    int64_t speed_mkph, int64_t age_ms, int confirm,
                    int dsc_index, mdeck_plan *plan,
                    int64_t *delay_ms);
int mw_xdrive_reply(mw_xdrive *x, int code, int readback,
                    mdeck_plan *plan, int64_t *delay_ms);
/* Pending-WRITE supersede always; verify-only pending or
 * nothing pending needs bound verified-write identity else
 * MW_GATE, no plan, never 2E DBE1 (D17-02/RD17-01). */
int mw_xdrive_restore_plan(mw_xdrive *x, mdeck_plan *plan);

/* 272 Tune slot interlocks/ownership: actions are MW_PLACEHOLDER,
 * ecu 0, unsendable; vendor profile supplies real twin-DME bytes. */
int mw_tune_plan(int vendor, int installed_vendor, int change, int value,
                 int flap_owner, int park, int64_t speed_mkph, int64_t age_ms,
                 int confirm, mdeck_plan *plan);

#ifdef __cplusplus
}
#endif
#endif /* MDECK_WORKERS_H */
