/* Host test harness: runs tests/vectors.txt through the portable C
 * logic and prints canonical lines. The Python parity test generates
 * the same lines from the Python mdeck package and diffs exactly. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#include "mdeck_logic.h"

static int parse_hex(const char *s, unsigned char *out, size_t cap) {
    size_t n, i;
    if (strcmp(s, "-") == 0) return 0;
    n = strlen(s);
    if (n % 2 != 0 || n / 2 > cap) return -1;
    for (i = 0; i < n / 2; i++) {
        unsigned int v;
        if (sscanf(s + 2 * i, "%2x", &v) != 1) return -1;
        out[i] = (unsigned char)v;
    }
    return (int)(n / 2);
}

static int parse_hex_str(const char *s, char *out, size_t cap) {
    int n = parse_hex(s, (unsigned char *)out, cap - 1);
    if (n < 0) return -1;
    out[n] = '\0';
    return n;
}
static void print_hex(const char *s) {
    size_t i, n = strlen(s);
    if (n == 0) { printf(" -"); return; }
    printf(" ");
    for (i = 0; i < n; i++) printf("%02x", (unsigned char)s[i]);
}
static void fmt_opt(int has, double v) {
    if (has) printf(" %.3f", v);
    else printf(" -");
}

int main(int argc, char **argv) {
    FILE *f;
    char line[4096];
    mdeck_balance_monitor mon;
    mdeck_balance_config cfg;
    mdeck_voltage_guard vguard;
    mdeck_accent_guard aguard;
    long count = 0;
    if (argc != 2) { fprintf(stderr, "usage: test_native vectors.txt\n"); return 2; }
    f = fopen(argv[1], "r");
    if (f == NULL) { perror("vectors"); return 2; }
    mdeck_balance_config_default(&cfg);
    mdeck_balance_monitor_init(&mon, &cfg);
    mdeck_voltage_guard_init(&vguard, NULL);
    mdeck_accent_guard_init(&aguard, 0, 0, 0);
    while (fgets(line, sizeof(line), f) != NULL) {
        char kind[32];
        if (line[0] == '#' || line[0] == '\n') continue;
        if (sscanf(line, "%31s", kind) != 1) continue;
        count++;
        if (strcmp(kind, "allow") == 0) {
            char hex[256]; unsigned char buf[128]; int n;
            if (sscanf(line, "%*s %255s", hex) != 1) return 3;
            n = parse_hex(hex, buf, sizeof(buf));
            printf("allow %s %d\n", hex,
                   n < 0 ? -1 : mdeck_read_only_allowed(buf, (size_t)n));
        } else if (strcmp(kind, "gate") == 0) {
            double t, speed, now, max_age; int park, reason, ok;
            if (sscanf(line, "%*s %lf %d %lf %lf %lf",
                       &t, &park, &speed, &now, &max_age) != 5) return 3;
            ok = mdeck_gate_parked_speed0(t, park, speed, now, max_age,
                                          &reason);
            printf("gate %d %d\n", ok, reason);
        } else if (strcmp(kind, "bal_reset") == 0) {
            int alert;
            if (sscanf(line, "%*s %d", &alert) != 1) return 3;
            mdeck_balance_config_default(&cfg);
            cfg.alert_enabled = alert;
            mdeck_balance_monitor_init(&mon, &cfg);
            printf("bal_reset %d\n", alert);
        } else if (strcmp(kind, "bal") == 0) {
            double now; mdeck_bank_sample r, l; mdeck_balance_reading o;
            int rp, lp, ra, la;
            memset(&r, 0, sizeof(r)); memset(&l, 0, sizeof(l));
            if (sscanf(line, "%*s %lf %d %d %lf %lf %lf %lf %d %d %lf %lf %lf %lf",
                       &now, &rp, &ra, &r.t, &r.boost_abs_kpa,
                       &r.ambient_kpa, &r.coolant_c,
                       &lp, &la, &l.t, &l.boost_abs_kpa,
                       &l.ambient_kpa, &l.coolant_c) != 13) return 3;
            r.present = rp; r.address = ra;
            l.present = lp; l.address = la;
            mdeck_balance_evaluate(&mon, &r, &l, now, &o);
            printf("bal %d", o.status);
            fmt_opt(o.has_headline, o.headline_kpa);
            fmt_opt(o.has_gauge_right, o.gauge_right_kpa);
            fmt_opt(o.has_gauge_left, o.gauge_left_kpa);
            fmt_opt(o.has_delta_abs, o.delta_abs_kpa);
            fmt_opt(o.has_delta_pct, o.delta_pct);
            if (o.weaker_bank < 0) printf(" -");
            else printf(" %02x", o.weaker_bank);
            if (o.ambient_source < 0) printf(" -");
            else printf(" %02x", o.ambient_source);
            printf("\n");
        } else if (strcmp(kind, "alloc") == 0) {
            int conn, slot;
            if (sscanf(line, "%*s %d %d", &conn, &slot) != 2) return 3;
            printf("alloc %d %d\n", mdeck_connector_weight(conn),
                   mdeck_action_id(conn, slot));
        } else if (strcmp(kind, "reply") == 0) {
            unsigned int ecu, sid; char hex[256];
            unsigned char buf[128]; int n;
            if (sscanf(line, "%*s %x %x %255s", &ecu, &sid, hex) != 3)
                return 3;
            n = parse_hex(hex, buf, sizeof(buf));
            printf("reply %d\n", n < 0 ? -1
                   : mdeck_classify_reply((int)ecu, (int)sid, buf,
                                          (size_t)n));
        } else if (strcmp(kind, "config") == 0) {
            mdeck_balance_config c;
            if (sscanf(line, "%*s %lf %lf %lf %lf %lf %lf %lf %d %d",
                       &c.stale_s, &c.warm_coolant_c, &c.warn_on_pct,
                       &c.warn_off_pct, &c.warn_on_abs_kpa,
                       &c.warn_off_abs_kpa, &c.min_mean_kpa,
                       &c.debounce_on, &c.debounce_off) != 9) return 3;
            c.alert_enabled = 0;
            printf("config %d\n", mdeck_balance_config_valid(&c));
        } else if (strcmp(kind, "dad6") == 0) {
            char hex[256]; unsigned char buf[128]; int n, ok;
            double volts = 0;
            if (sscanf(line, "%*s %255s", hex) != 1) return 3;
            n = parse_hex(hex, buf, sizeof(buf));
            ok = n < 0 ? 0 : mdeck_decode_dad6(buf, (size_t)n, &volts);
            if (ok) printf("dad6 1 %.1f\n", volts);
            else printf("dad6 0 -\n");
        } else if (strcmp(kind, "volt_cfg") == 0
                   || strcmp(kind, "volt_reset") == 0) {
            mdeck_voltage_config c;
            if (sscanf(line, "%*s %lf %lf %lf", &c.abort_below_v,
                       &c.resume_at_or_above_v,
                       &c.max_sample_age_s) != 3) return 3;
            if (kind[5] == 'c')
                printf("volt_cfg %d\n", mdeck_voltage_config_valid(&c));
            else {
                mdeck_voltage_guard_init(&vguard, &c);
                printf("volt_reset %d\n", vguard.aborted);
            }
        } else if (strcmp(kind, "volt") == 0) {
            double volts, sample_t, now; int reason, ok;
            if (sscanf(line, "%*s %lf %lf %lf", &volts, &sample_t,
                       &now) != 3) return 3;
            ok = mdeck_voltage_check(&vguard, volts, sample_t, now,
                                     &reason);
            printf("volt %d %d %d\n", ok, reason, vguard.aborted);
        } else if (strcmp(kind, "vinmask") == 0) {
            char hex[1024], in[512], out[18];
            if (sscanf(line, "%*s %1023s", hex) != 1) return 3;
            if (parse_hex_str(hex, in, sizeof(in)) < 0) return 3;
            printf("vinmask %d %s\n",
                   mdeck_mask_vin(in, out, sizeof(out)), out);
        } else if (strcmp(kind, "vinscrub") == 0) {
            char hex[2048], in[1024], out[1024]; int n;
            if (sscanf(line, "%*s %2047s", hex) != 1) return 3;
            if (parse_hex_str(hex, in, sizeof(in)) < 0) return 3;
            n = mdeck_scrub_vins(in, out, sizeof(out));
            printf("vinscrub %d", n);
            if (n >= 0) print_hex(out);
            printf("\n");
        } else if (strcmp(kind, "vinmatch") == 0) {
            char h1[512], h2[512], a[256], b[256];
            if (sscanf(line, "%*s %511s %511s", h1, h2) != 2) return 3;
            if (parse_hex_str(h1, a, sizeof(a)) < 0
                    || parse_hex_str(h2, b, sizeof(b)) < 0) return 3;
            printf("vinmatch %d\n", mdeck_vin_matches_local(a, b));
        } else if (strcmp(kind, "savediag") == 0) {
            double free_b; long long existing, sizes[64];
            char list[1024]; size_t ns = 0; int rc;
            mdeck_savediag_plan plan;
            if (sscanf(line, "%*s %lf %lld %1023s", &free_b, &existing,
                       list) != 3) return 3;
            if (strcmp(list, "-") != 0) {
                char *tok = strtok(list, ",");
                while (tok != NULL && ns < 64) {
                    sizes[ns++] = strtoll(tok, NULL, 10);
                    tok = strtok(NULL, ",");
                }
            }
            rc = mdeck_plan_savediag(free_b, existing, sizes, ns, &plan);
            printf("savediag %d %lld %lld %d %lld\n", rc,
                   plan.delete_oldest, plan.section_budget_bytes,
                   plan.stopped_full, plan.sections_used_bytes);
        } else if (strncmp(kind, "accent", 6) == 0) {
            int rc = 0;
            if (strcmp(kind, "accent_reset") == 0) {
                int p, h, a;
                if (sscanf(line, "%*s %d %d %d", &p, &h, &a) != 3)
                    return 3;
                rc = mdeck_accent_guard_init(&aguard, p, h, a);
            } else if (strcmp(kind, "accent_apply") == 0) {
                int v;
                if (sscanf(line, "%*s %d", &v) != 1) return 3;
                rc = mdeck_accent_apply(&aguard, v);
            } else if (strcmp(kind, "accent_start") == 0) {
                rc = mdeck_accent_on_start(&aguard);
            } else if (strcmp(kind, "accent_healthy") == 0) {
                double ms;
                if (sscanf(line, "%*s %lf", &ms) != 1) return 3;
                rc = mdeck_accent_on_healthy(&aguard, ms);
            } else if (strcmp(kind, "accent_restore") == 0) {
                mdeck_accent_restore(&aguard);
                rc = 1;
            } else if (strcmp(kind, "accent_serialize") == 0) {
                char out[64];
                rc = mdeck_accent_serialize(&aguard, out, sizeof(out));
                printf("accent_serialize %d", rc);
                if (rc >= 0) print_hex(out);
                printf(" %d %d %d\n", aguard.pending, aguard.healthy,
                       aguard.armed);
                continue;
            } else if (strcmp(kind, "accent_parse") == 0) {
                char hex[2048], in[1024];
                if (sscanf(line, "%*s %2047s", hex) != 1) return 3;
                if (strcmp(hex, "-") == 0)
                    mdeck_accent_parse("", &aguard);
                else {
                    if (parse_hex_str(hex, in, sizeof(in)) < 0)
                        return 3;
                    mdeck_accent_parse(in, &aguard);
                }
                rc = 1;
            } else return 3;
            printf("%s %d %d %d %d\n", kind, rc, aguard.pending,
                   aguard.healthy, aguard.armed);
        } else {
            fprintf(stderr, "unknown vector kind %s\n", kind);
            return 3;
        }
    }
    fclose(f);
    fprintf(stderr, "vectors=%ld\n", count);
    return 0;
}
