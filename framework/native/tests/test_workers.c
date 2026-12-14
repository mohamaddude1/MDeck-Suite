/* Phase 9 workers parity harness: runs vectors_workers.txt through the
 * portable C99 workers and prints canonical lines. The Python test
 * generates the same lines from mdeck/workers.py and diffs exactly. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "mdeck_workers.h"

static void print_plan(const char *op, const mdeck_plan *p) {
    int i, j;
    printf("%s %d %d", op, p->status, p->n);
    for (i = 0; i < p->n; i++) {
        printf(" %02x:", p->actions[i].ecu);
        for (j = 0; j < p->actions[i].len; j++)
            printf("%02x", p->actions[i].data[j]);
        printf(":%d%s%s%s", p->actions[i].kind,
               p->actions[i].handback ? "h" : "",
               p->actions[i].unverified ? "u" : "",
               p->actions[i].conditional ? "c" : "");
    }
    printf("\n");
}
static int parse_hex(const char *s, unsigned char *out, int cap) {
    size_t n, i;
    if (strcmp(s, "-") == 0) return 0;
    n = strlen(s);
    if (n % 2 != 0 || (int)(n / 2) > cap) return -1;
    for (i = 0; i < n / 2; i++) {
        unsigned int v;
        if (sscanf(s + 2 * i, "%2x", &v) != 1) return -1;
        out[i] = (unsigned char)v;
    }
    return (int)(n / 2);
}

int main(int argc, char **argv) {
    FILE *f;
    char line[4096];
    mw_warmup warm;
    mw_launch launch;
    mw_clear clear;
    mw_xdrive xd;
    mw_flm_pacer pacer, step_pacer;
    if (argc != 2) { fprintf(stderr, "usage: test_workers vectors\n"); return 2; }
    f = fopen(argv[1], "r");
    if (f == NULL) { perror("vectors"); return 2; }
    mw_warmup_init(&warm, 80000, 80000, 3);
    mw_launch_init(&launch, 2);
    mw_clear_init(&clear);
    mw_xdrive_init(&xd);
    mw_flm_pacer_init(&pacer, 250, 1000);
    mw_flm_pacer_init(&step_pacer, 250, 1000);
    while (fgets(line, sizeof line, f) != NULL) {
        char kind[32];
        long a, b, c, d, e, g, h, i3, j3, k3;
        mdeck_plan plan;
        int64_t delay;
        if (line[0] == '#' || line[0] == '\n') continue;
        if (sscanf(line, "%31s", kind) != 1) continue;
        if (strcmp(kind, "gate") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3) return 3;
            printf("gate %d\n", mw_gate_ok((int)a, b, c, 2000));
        } else if (strcmp(kind, "da2e") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            printf("da2e %d\n", mw_da2e_park((int)a, (int)b, (int)c, (int)d,
                                             (int)e, (int)g, (int)h));
        } else if (strcmp(kind, "witness") == 0) {
            /* Phase 12: mw_witness_read_plan parity (was unexercised) */
            mw_witness_read_plan(&plan);
            print_plan("witness", &plan);
        } else if (strcmp(kind, "da2ecal") == 0) {
            /* Phase 12: mw_da2e_calibration parity; 12 ints are
             * P,R,N,D each (b3,b4,selector). Canonical line always
             * prints the 4 out values (zeroed when refused). */
            int samples[12], out[4] = {0, 0, 0, 0}, ok, i;
            long v[12];
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld %ld"
                             " %ld %ld %ld %ld",
                       &v[0], &v[1], &v[2], &v[3], &v[4], &v[5],
                       &v[6], &v[7], &v[8], &v[9], &v[10], &v[11]) != 12)
                return 3;
            for (i = 0; i < 12; i++) samples[i] = (int)v[i];
            ok = mw_da2e_calibration(samples, out);
            printf("da2ecal %d %d %d %d %d\n", ok,
                   ok ? out[0] : 0, ok ? out[1] : 0,
                   ok ? out[2] : 0, ok ? out[3] : 0);
        } else if (strcmp(kind, "d4205") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            printf("d4205 %lld\n", (long long)mw_decode_4205_milli_kpa(a));
        } else if (strcmp(kind, "d586f") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            printf("d586f %lld\n", (long long)mw_decode_586f_milli_bar(a));
        } else if (strcmp(kind, "twin") == 0) {
            int64_t out[5];
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g) != 6) return 3;
            mw_twin_boost(a, b, c, d, (int)e, g, 3000, out);
            printf("twin %lld %lld %lld %lld %lld\n",
                   (long long)out[0], (long long)out[1],
                   (long long)out[2], (long long)out[3],
                   (long long)out[4]);
        } else if (strcmp(kind, "shift") == 0) {
            int64_t out[2];
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3) return 3;
            mw_shift_lamp(a, b, (int)c, out);
            printf("shift %lld %lld\n", (long long)out[0], (long long)out[1]);
        } else if (strcmp(kind, "warm_reset") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3) return 3;
            mw_warmup_init(&warm, a, b, (int)c);
            printf("warm_reset %ld %ld %ld\n", a, b, c);
        } else if (strcmp(kind, "warm") == 0) {
            int64_t out[3];
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            mw_warmup_update(&warm, a, b, out);
            printf("warm %lld %lld %lld\n", (long long)out[0], (long long)out[1], (long long)out[2]);
        } else if (strcmp(kind, "launch_reset") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            mw_launch_init(&launch, 2);
            printf("launch_reset %d\n", mw_launch_set_mode(&launch, (int)a));
        } else if (strcmp(kind, "launch") == 0) {
            int ev;
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            ev = mw_launch_update(&launch, a, b);
            printf("launch %d %d %lld %lld %lld\n", ev, launch.state,
                   (long long)launch.split_ms,
                   (long long)launch.result_ms,
                   (long long)launch.best_ms);
        } else if (strcmp(kind, "scan") == 0) {
            int out[36], n, st, i;
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3) return 3;
            st = mw_scan_plan((int)a, (int)b, (int)c, out, &n);
            printf("scan %d %d", st, n);
            for (i = 0; i < n; i++) printf(" %02x", out[i]);
            printf("\n");
        } else if (strcmp(kind, "clear_reset") == 0) {
            mw_clear_init(&clear);
            printf("clear_reset 0\n");
        } else if (strcmp(kind, "clear_start") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h, &i3, &j3, &k3) != 10)
                return 3;
            mw_clear_start(&clear, (int)a, b, (int)c, d, e, (int)g,
                           h, i3, (int)j3, (int)k3, &plan, &delay);
            printf("clear_start %d %lld", clear.state, (long long)delay);
            /* reuse plan printer shape after prefix */
            {
                int i, j;
                printf(" %d %d", plan.status, plan.n);
                for (i = 0; i < plan.n; i++) {
                    printf(" %02x:", plan.actions[i].ecu);
                    for (j = 0; j < plan.actions[i].len; j++)
                        printf("%02x", plan.actions[i].data[j]);
                    printf(":%d%s%s%s", plan.actions[i].kind,
                           plan.actions[i].handback ? "h" : "",
                           plan.actions[i].unverified ? "u" : "",
                           plan.actions[i].conditional ? "c" : "");
                }
                printf("\n");
            }
        } else if (strcmp(kind, "clear_reply") == 0) {
            int i, j;
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            mw_clear_reply(&clear, (int)a, &plan, &delay);
            printf("clear_reply %d %lld %d %d", clear.state, (long long)delay,
                   plan.status, plan.n);
            for (i = 0; i < plan.n; i++) {
                printf(" %02x:", plan.actions[i].ecu);
                for (j = 0; j < plan.actions[i].len; j++)
                    printf("%02x", plan.actions[i].data[j]);
                printf(":%d%s%s%s", plan.actions[i].kind,
                       plan.actions[i].handback ? "h" : "",
                       plan.actions[i].unverified ? "u" : "",
                       plan.actions[i].conditional ? "c" : "");
            }
            printf("\n");
        } else if (strcmp(kind, "clear_retry") == 0) {
            /* Phase 12: mw_clear_retry_reread parity (stateful) */
            int i, j;
            mw_clear_retry_reread(&clear, &plan, &delay);
            printf("clear_retry %d %lld %d %d", clear.state, (long long)delay,
                   plan.status, plan.n);
            for (i = 0; i < plan.n; i++) {
                printf(" %02x:", plan.actions[i].ecu);
                for (j = 0; j < plan.actions[i].len; j++)
                    printf("%02x", plan.actions[i].data[j]);
                printf(":%d%s%s%s", plan.actions[i].kind,
                       plan.actions[i].handback ? "h" : "",
                       plan.actions[i].unverified ? "u" : "",
                       plan.actions[i].conditional ? "c" : "");
            }
            printf("\n");
        } else if (strcmp(kind, "clear_abandon") == 0) {
            /* Phase 14: mw_clear_abandon parity (stateful) */
            int i, j;
            mw_clear_abandon(&clear, &plan, &delay);
            printf("clear_abandon %d %lld %d %d", clear.state,
                   (long long)delay, plan.status, plan.n);
            for (i = 0; i < plan.n; i++) {
                printf(" %02x:", plan.actions[i].ecu);
                for (j = 0; j < plan.actions[i].len; j++)
                    printf("%02x", plan.actions[i].data[j]);
                printf(":%d%s%s%s", plan.actions[i].kind,
                       plan.actions[i].handback ? "h" : "",
                       plan.actions[i].unverified ? "u" : "",
                       plan.actions[i].conditional ? "c" : "");
            }
            printf("\n");
        } else if (strcmp(kind, "flap") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            mw_flap_actions((int)a, (int)b, (int)c, (int)d, e, g, (int)h,
                            &plan);
            print_plan("flap", &plan);
        } else if (strcmp(kind, "flapvar") == 0) {
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            printf("flapvar %d\n", mw_flap_variant((int)a, (int)b));
        } else if (strcmp(kind, "flapprobe") == 0) {
            /* Phase 12: mw_flap_probe_actions parity */
            int stage_sent;
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            mw_flap_probe_actions((int)a, (int)b, (int)c, (int)d, e, g,
                                  (int)h, &stage_sent, &plan);
            printf("flapprobe %d", stage_sent);
            {
                int i, j;
                printf(" %d %d", plan.status, plan.n);
                for (i = 0; i < plan.n; i++) {
                    printf(" %02x:", plan.actions[i].ecu);
                    for (j = 0; j < plan.actions[i].len; j++)
                        printf("%02x", plan.actions[i].data[j]);
                    printf(":%d%s%s%s", plan.actions[i].kind,
                           plan.actions[i].handback ? "h" : "",
                           plan.actions[i].unverified ? "u" : "",
                           plan.actions[i].conditional ? "c" : "");
                }
                printf("\n");
            }
        } else if (strcmp(kind, "lamp") == 0) {
            /* Phase 12: mw_lamp_allowed parity */
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3)
                return 3;
            printf("lamp %d\n",
                   mw_lamp_allowed((int)a, (unsigned)b, (unsigned)c));
        } else if (strcmp(kind, "strobe_pace_reset") == 0) {
            mw_flm_pacer_init(&step_pacer, 250, 1000);
            printf("strobe_pace_reset 0\n");
        } else if (strcmp(kind, "strobe_step") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h, &i3, &j3) != 9)
                return 3;
            mw_strobe_step((int)a, (int)b, (int)c, (int)d, e, g,
                           (int)h, (int)i3, j3, &step_pacer, &plan);
            print_plan("strobe_step", &plan);
        } else if (strcmp(kind, "strobe_stop") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            mw_strobe_stop((int)a, &plan);
            print_plan("strobe_stop", &plan);
        } else if (strcmp(kind, "strobe_stopall") == 0) {
            mw_strobe_stop_all(&plan);
            print_plan("strobe_stopall", &plan);
        } else if (strcmp(kind, "strobe_sess") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e) != 5) return 3;
            mw_strobe_sessions((int)a, (int)b, c, d, (int)e, &plan);
            print_plan("strobe_sess", &plan);
        } else if (strcmp(kind, "accent") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            mw_accent_plan(a, (int)b, (int)c, (int)d, e, g, (int)h,
                           &plan);
            print_plan("accent", &plan);
        } else if (strcmp(kind, "effect") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            mw_effect_plan((int)a, &plan);
            print_plan("effect", &plan);
        } else if (strcmp(kind, "restart") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld", &a, &b, &c, &d) != 4)
                return 3;
            mw_restart_plan((int)a, b, c, (int)d, &plan);
            print_plan("restart", &plan);
        } else if (strcmp(kind, "cbs_owner") == 0) {
            /* Phase 12: mw_cbs_owner parity */
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            printf("cbs_owner %02x\n", mw_cbs_owner((int)a));
        } else if (strcmp(kind, "cbs_reset") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            mw_cbs_reset_plan((int)a, (int)b, (int)c, d, e, (int)g,
                              (int)h, &plan);
            print_plan("cbs_reset", &plan);
        } else if (strcmp(kind, "cbs_item") == 0) {
            char hex[128]; unsigned char buf[64]; int64_t out[8]; int n, ok;
            if (sscanf(line, "%*s %127s", hex) != 1) return 3;
            n = parse_hex(hex, buf, sizeof buf);
            ok = n >= 0 && mw_cbs_parse_item(buf, n, out);
            if (ok)
                printf("cbs_item 1 %lld %lld %lld %lld %lld %lld %lld %lld\n",
                       (long long)out[0], (long long)out[1],
                       (long long)out[2], (long long)out[3],
                       (long long)out[4], (long long)out[5],
                       (long long)out[6], (long long)out[7]);
            else
                printf("cbs_item 0\n");
        } else if (strcmp(kind, "cbs_took") == 0) {
            char h1[128], h2[128]; unsigned char b1[64], b2[64];
            int64_t o1[8], o2[8]; int n1, n2;
            if (sscanf(line, "%*s %127s %127s", h1, h2) != 2) return 3;
            n1 = parse_hex(h1, b1, sizeof b1);
            n2 = parse_hex(h2, b2, sizeof b2);
            if (n1 < 0 || n2 < 0 || !mw_cbs_parse_item(b1, n1, o1) ||
                !mw_cbs_parse_item(b2, n2, o2))
                printf("cbs_took 0\n");
            else
                printf("cbs_took %d\n", mw_cbs_reset_took(o1, o2));
        } else if (strcmp(kind, "cbs_refusal") == 0) {
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            mw_cbs_refusal_plan((int)a, (int)b, &plan);
            print_plan("cbs_refusal", &plan);
        } else if (strcmp(kind, "cbs_before") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            mw_cbs_before_plan((int)a, &plan);
            print_plan("cbs_before", &plan);
        } else if (strcmp(kind, "history") == 0) {
            char hex[256], prev[256];
            unsigned char buf[128], pbuf[128]; int n, pn;
            if (sscanf(line, "%*s %ld %255s %ld %ld %ld %ld %ld %255s",
                       &a, hex, &b, &c, &d, &e, &g, prev) != 8) return 3;
            n = parse_hex(hex, buf, sizeof buf);
            pn = parse_hex(prev, pbuf, sizeof pbuf);
            mw_history_plan((int)a, buf, n < 0 ? 99 : n, (int)b, c, d,
                            (int)e, (int)g, pbuf, pn < 0 ? 99 : pn,
                            &plan);
            print_plan("history", &plan);
        } else if (strcmp(kind, "savediag") == 0) {
            char sizes[256]; int64_t sz[16], out[4]; int ns = 0, st;
            char *tok;
            if (sscanf(line, "%*s %ld %ld %255s", &a, &b, sizes) != 3)
                return 3;
            if (strcmp(sizes, "-") != 0) {
                tok = strtok(sizes, ",");
                while (tok != NULL && ns < 16) {
                    sz[ns++] = strtoll(tok, NULL, 10);
                    tok = strtok(NULL, ",");
                }
            }
            st = mw_savediag_plan(a, b, sz, ns, out);
            printf("savediag %d %lld %lld %lld %lld\n", st,
                   (long long)out[0], (long long)out[1],
                   (long long)out[2], (long long)out[3]);
        } else if (strcmp(kind, "fnv") == 0) {
            char hex[256]; unsigned char buf[128]; int n;
            if (sscanf(line, "%*s %255s", hex) != 1) return 3;
            n = parse_hex(hex, buf, sizeof buf);
            printf("fnv %u\n", mw_fnv1a(buf, n < 0 ? 0 : (size_t)n));
        } else if (strcmp(kind, "sport") == 0) {
            int64_t out[2];
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            mw_sport_channel(a, b, out);
            printf("sport %lld %lld\n", (long long)out[0], (long long)out[1]);
        } else if (strcmp(kind, "xd_reset") == 0) {
            mw_xdrive_init(&xd);
            printf("xd_reset 0\n");
        } else if (strcmp(kind, "xd_start") == 0) {
            int i, j;
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            mw_xdrive_start(&xd, (int)a, (int)b, (int)c, d, e, (int)g,
                            (int)h, &plan, &delay);
            printf("xd_start %d %lld %d %d", xd.state, (long long)delay,
                   plan.status, plan.n);
            for (i = 0; i < plan.n; i++) {
                printf(" %02x:", plan.actions[i].ecu);
                for (j = 0; j < plan.actions[i].len; j++)
                    printf("%02x", plan.actions[i].data[j]);
                printf(":%d%s%s%s", plan.actions[i].kind,
                       plan.actions[i].handback ? "h" : "",
                       plan.actions[i].unverified ? "u" : "",
                       plan.actions[i].conditional ? "c" : "");
            }
            printf("\n");
        } else if (strcmp(kind, "xd_reply") == 0) {
            int i, j;
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            mw_xdrive_reply(&xd, (int)a, (int)b, &plan, &delay);
            printf("xd_reply %d %lld %d %d", xd.state, (long long)delay,
                   plan.status, plan.n);
            for (i = 0; i < plan.n; i++) {
                printf(" %02x:", plan.actions[i].ecu);
                for (j = 0; j < plan.actions[i].len; j++)
                    printf("%02x", plan.actions[i].data[j]);
                printf(":%d%s%s%s", plan.actions[i].kind,
                       plan.actions[i].handback ? "h" : "",
                       plan.actions[i].unverified ? "u" : "",
                       plan.actions[i].conditional ? "c" : "");
            }
            printf("\n");
        } else if (strcmp(kind, "xd_identity") == 0) {
            char hex[64]; unsigned char buf[32]; int n, idx = 0, r;
            if (sscanf(line, "%*s %ld %63s", &a, hex) != 2) return 3;
            n = parse_hex(hex, buf, sizeof buf);
            r = mw_xdrive_identity((int)a, n < 0 ? NULL : buf,
                                   n < 0 ? 0 : n, &idx);
            printf("xd_identity %d %06x\n", r, idx);
        } else if (strcmp(kind, "xd_status") == 0) {
            mw_xdrive_status_plan(&plan);
            print_plan("xd_status", &plan);
        } else if (strcmp(kind, "xd_restore") == 0) {
            mw_xdrive_restore_plan(&xd, &plan);
            print_plan("xd_restore", &plan);
        } else if (strcmp(kind, "gate_max") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld", &a, &b, &c, &d) != 4)
                return 3;
            printf("gate_max %d\n", mw_gate_ok((int)a, b, c, d));
        } else if (strcmp(kind, "launch_mode") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            printf("launch_mode %d %d\n",
                   mw_launch_set_mode(&launch, (int)a), launch.state);
        } else if (strcmp(kind, "flapclass") == 0) {
            char hex[64]; unsigned char buf[32]; int n;
            if (sscanf(line, "%*s %63s %ld %ld", hex, &a, &b) != 3)
                return 3;
            n = parse_hex(hex, buf, sizeof buf);
            printf("flapclass %d\n",
                   mw_flap_reply_class(n < 0 ? NULL : buf,
                                       n < 0 ? 0 : n,
                                       (int)a, (int)b));
        } else if (strcmp(kind, "flapnrc") == 0) {
            char hex[64]; unsigned char buf[32]; int n;
            if (sscanf(line, "%*s %63s %ld %ld", hex, &a, &b) != 3)
                return 3;
            n = parse_hex(hex, buf, sizeof buf);
            printf("flapnrc %d\n",
                   mw_flap_reply_nrc(n < 0 ? NULL : buf,
                                     n < 0 ? 0 : n,
                                     (int)a, (int)b));
        } else if (strcmp(kind, "flapnext") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e) != 5) return 3;
            printf("flapnext %d\n",
                   mw_flap_handback_next((int)a, (int)b, (int)c,
                                         (int)d, (int)e));
        } else if (strcmp(kind, "strobe_timed") == 0) {
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            mw_strobe_timed_action((int)a, (int)b, &plan);
            print_plan("strobe_timed", &plan);
        } else if (strcmp(kind, "strobe_brake") == 0) {
            if (sscanf(line, "%*s %ld", &a) != 1) return 3;
            mw_strobe_brake_actions((int)a, &plan);
            print_plan("strobe_brake", &plan);
        } else if (strcmp(kind, "strobe_held") == 0) {
            if (sscanf(line, "%*s %ld %ld", &a, &b) != 2) return 3;
            mw_strobe_held_action((int)a, (int)b, &plan);
            print_plan("strobe_held", &plan);
        } else if (strcmp(kind, "cbs_family") == 0) {
            char hex[64]; unsigned char buf[32]; int n, idx = 0, ver;
            if (sscanf(line, "%*s %ld %63s", &a, hex) != 2) return 3;
            n = parse_hex(hex, buf, sizeof buf);
            ver = mw_cbs_family_version((int)a, n < 0 ? NULL : buf,
                                        n < 0 ? 0 : n, &idx);
            printf("cbs_family %d %06x\n", ver, idx);
        } else if (strcmp(kind, "history_valid") == 0) {
            char hex[256]; unsigned char buf[128]; int n;
            if (sscanf(line, "%*s %255s %ld", hex, &a) != 2) return 3;
            n = parse_hex(hex, buf, sizeof buf);
            printf("history_valid %d\n",
                   n >= 0 && mw_history_record_valid(buf, n, (int)a));
        } else if (strcmp(kind, "twin_stale") == 0) {
            /* Phase 12 fix2 R8: twin custom stale_ms parity. */
            int64_t out[5];
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h) != 7) return 3;
            mw_twin_boost(a, b, c, d, (int)e, g, h, out);
            printf("twin_stale %lld %lld %lld %lld %lld\n",
                   (long long)out[0], (long long)out[1],
                   (long long)out[2], (long long)out[3],
                   (long long)out[4]);
        } else if (strcmp(kind, "cbs_took_raw") == 0) {
            /* Phase 12 fix2 R4: raw int64 ids, cast-truncation. */
            int64_t before[8], after[8];
            long v[16]; int i;
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld %ld"
                             " %ld %ld %ld %ld %ld %ld %ld %ld",
                       &v[0], &v[1], &v[2], &v[3], &v[4], &v[5],
                       &v[6], &v[7], &v[8], &v[9], &v[10], &v[11],
                       &v[12], &v[13], &v[14], &v[15]) != 16)
                return 3;
            for (i = 0; i < 8; i++) {
                before[i] = v[i]; after[i] = v[8 + i];
            }
            printf("cbs_took_raw %d\n",
                   mw_cbs_reset_took(before, after));
        } else if (strcmp(kind, "flm_element") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3)
                return 3;
            mw_flm_element_plan((int)a, (int)b, (int)c, &plan);
            print_plan("flm_element", &plan);
        } else if (strcmp(kind, "flm_channel") == 0) {
            if (sscanf(line, "%*s %ld %ld %ld", &a, &b, &c) != 3)
                return 3;
            mw_flm_channel_plan((int)a, (int)b, (int)c, &plan);
            print_plan("flm_channel", &plan);
        } else if (strcmp(kind, "flm_pace") == 0) {
            /* op ecu now arg: 0 reset 1 check(arg=handback)
             * 2 record 3 timeout 4 success */
            int64_t wait = 0, until = 0;
            int allowed = 0;
            if (sscanf(line, "%*s %ld %ld %ld %ld",
                       &a, &b, &c, &d) != 4) return 3;
            if (a == 0) {
                mw_flm_pacer_init(&pacer, 250, 1000);
                allowed = 1;
            } else if (a == 1) {
                allowed = mw_flm_pace_check(&pacer, (int)b, c,
                                            (int)d, &wait);
            } else if (a == 2) {
                mw_flm_pace_record(&pacer, (int)b, c);
                allowed = 1;
            } else if (a == 3) {
                until = mw_flm_pace_timeout(&pacer, (int)b, c,
                                            &plan);
                allowed = until >= 0;
                wait = until;
            } else if (a == 4) {
                mw_flm_pace_success(&pacer, (int)b);
                allowed = 1;
            }
            printf("flm_pace %d %lld %d %lld\n", allowed,
                   (long long)wait,
                   (b == 0x43 || b == 0x44)
                       ? pacer.timeouts[b == 0x44] : -1,
                   (long long)((b == 0x43 || b == 0x44)
                       ? pacer.cooldown_until_ms[b == 0x44] : -1));
        } else if (strcmp(kind, "tune") == 0) {
            long i2;
            if (sscanf(line, "%*s %ld %ld %ld %ld %ld %ld %ld %ld %ld",
                       &a, &b, &c, &d, &e, &g, &h, &i2, &delay) != 9)
                return 3;
            mw_tune_plan((int)a, (int)b, (int)c, (int)d, (int)e, (int)g,
                         h, i2, (int)delay, &plan);
            print_plan("tune", &plan);
        } else {
            fprintf(stderr, "unknown vector %s\n", kind);
            return 3;
        }
    }
    fclose(f);
    return 0;
}
