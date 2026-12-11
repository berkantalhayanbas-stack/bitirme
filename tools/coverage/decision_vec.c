/* decision_vec.c -- C decision_step birim testi: Python'un karar test vektörleri (twin/test_decision_unit.py
 * üretir, C:\bitirme\simulink\decision_vectors.csv) satır satır C koduna verilir, çıktı beklenenle kıyaslanır.
 * MATLAB tarafında aynı vektörler test_decision.m (decision_logic.m) ile koşuyor; bu dosya C kodunu sınar.
 *
 * Kullanım: decision_vec <decision_vectors.csv> [ayrıntılı fark sayısı]
 * Kabul   : durum ve neden bitleri birebir; akımlar ve Ψ'ler float32 ↔ float64 farkı içinde (TOL_*);
 *           ayrıca gereksinim testleri R1-R4 (hücre aşırı gerilimi -> SAFE, vektörlerde yok).
 * Derleme : gcc -O2 -std=c99 -Ibms/common tools/coverage/decision_vec.c bms/common/bms_algo.c
 *           bms/common/soh_tree.c bms/common/stress_model.c -lm   (sil_coverage.py da bağlar)
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bms_algo.h"
#include "bms_config.h"   /* DEC_V_SAFE_HI, DEC_N_HARD: gereksinim testleri */

/* sütunlar: test,reset, 16 girdi, 8 beklenen çıktı */
enum { C_TEST, C_RESET, C_I, C_VMIN, C_VMAX, C_TC, C_TS, C_RU, C_SOC, C_BIAS, C_TV, C_IV, C_CAN, C_TM,
       C_TAMB, C_TANOM, C_KR, C_SOHC, E_STATE, E_IDIS, E_ICHG, E_PSI, E_CAUSE, E_PSIS, E_DOM, E_PSIP, N_COL };

#define TOL_I   0.05f    /* A: float32 rampa/SOP birikimi */
#define TOL_PSI 1e-3f

/* ---- Gereksinim testleri (vektörlerde olmayan yollar; beklenen sonuç gereksinimden) ----
 * Python vektörlerinde V_max hiç 3,75 V'u geçmiyor: hücre aşırı gerilimi -> SAFE yolu başka hiçbir
 * otomatik testte yok (2026-12-11 kapsam ölçümü). Gereksinim (bms_config.h): V_max > DEC_V_SAFE_HI
 * art arda DEC_N_HARD örnek -> SAFE, kilitli, I_allow = 0; daha kısa aşım ya da kesinti SAFE vermez. */
static decision_out_t step_nom(decision_t *d, float v_max)
{
    decision_out_t o;
    decision_step(d, 0.f, 3.65f, v_max, 30.f, 29.f, 9.f, 0.6f, 0.f, 1, 1, 1, 29.f, 25.f, 0, 1.f, 1.f, &o);
    return o;
}

static int req_tests(void)
{
    decision_t d;
    decision_out_t o;
    int fail = 0;
#define REQ(cond, msg) do { if (!(cond)) { printf("  REQ FAIL: %s\n", msg); fail++; } } while (0)
    /* R1: DEC_N_HARD - 1 örnek aşım SAFE vermez, DEC_N_HARD'ıncıda SAFE */
    decision_init(&d);
    for (int k = 0; k < 30; k++) o = step_nom(&d, 3.70f);          /* açılış sıfır akım kontrolü + oturma */
    REQ(o.state != 4, "R1 nominal start is not SAFE");
    for (int k = 0; k < DEC_N_HARD - 1; k++) o = step_nom(&d, DEC_V_SAFE_HI + 0.05f);
    REQ(o.state != 4, "R1 over-voltage for N_HARD-1 samples does not trip");
    o = step_nom(&d, DEC_V_SAFE_HI + 0.05f);
    REQ(o.state == 4, "R1 over-voltage for N_HARD samples trips SAFE");
    REQ(o.i_allow_dis == 0.f && o.i_allow_chg == 0.f, "R1 SAFE sets I_allow = 0");
    REQ(o.cause & 128, "R1 SAFE sets hard-limit cause bit 128");
    /* R2: SAFE kilitli: gerilim normale dönse de çıkılmaz */
    for (int k = 0; k < 300; k++) o = step_nom(&d, 3.70f);
    REQ(o.state == 4 && o.i_allow_dis == 0.f, "R2 SAFE is latched after voltage recovers (30 s)");
    /* R3: kesinti sayacı sıfırlar: N_HARD-1 aşım, 1 normal, N_HARD-1 aşım -> SAFE yok */
    decision_init(&d);
    for (int k = 0; k < 30; k++) o = step_nom(&d, 3.70f);
    for (int k = 0; k < DEC_N_HARD - 1; k++) o = step_nom(&d, DEC_V_SAFE_HI + 0.05f);
    o = step_nom(&d, 4.10f);
    for (int k = 0; k < DEC_N_HARD - 1; k++) o = step_nom(&d, DEC_V_SAFE_HI + 0.05f);
    REQ(o.state != 4, "R3 interrupted over-voltage does not trip (counter resets)");
    /* R4: sınırın tam üstü değil, eşiğe eşit değer aşım sayılmaz (> karşılaştırması) */
    decision_init(&d);
    for (int k = 0; k < 30; k++) o = step_nom(&d, 3.70f);
    for (int k = 0; k < 3 * DEC_N_HARD; k++) o = step_nom(&d, DEC_V_SAFE_HI);
    REQ(o.state != 4, "R4 V_max equal to the limit does not trip");
#undef REQ
    printf("requirement tests (cell over-voltage SAFE, R1-R4): %s\n", fail ? "FAIL" : "PASS");
    return fail;
}

int main(int argc, char **argv)
{
    const int req_fail = req_tests();
    const char *path = argc > 1 ? argv[1] : "C:/bitirme/simulink/decision_vectors.csv";
    const int show = argc > 2 ? atoi(argv[2]) : 10;
    FILE *f = fopen(path, "r");
    if (!f) { fprintf(stderr, "cannot open %s\n", path); return 2; }
    char line[2048];
    if (!fgets(line, sizeof line, f)) return 2;           /* başlık */

    decision_t d;
    decision_out_t o;
    double v[N_COL];
    long n = 0, n_test = 0, bad_state = 0, bad_cause = 0, bad_dom = 0, bad_cur = 0, bad_psi = 0, shown = 0;
    float max_di = 0.f, max_dpsi = 0.f;
    long state_cnt[5] = { 0 }, trans = 0;
    int prev_state = 1;
    while (fgets(line, sizeof line, f)) {
        char *p = line;
        for (int k = 0; k < N_COL; k++) { v[k] = strtod(p, &p); if (*p == ',') p++; }
        if (v[C_RESET] > 0.5) { decision_init(&d); n_test++; prev_state = 1; }
        decision_step(&d, (float)v[C_I], (float)v[C_VMIN], (float)v[C_VMAX], (float)v[C_TC], (float)v[C_TS],
                      (float)v[C_RU], (float)v[C_SOC], (float)v[C_BIAS], (uint8_t)(v[C_TV] > 0.5),
                      (uint8_t)(v[C_IV] > 0.5), (uint8_t)(v[C_CAN] > 0.5), (float)v[C_TM], (float)v[C_TAMB],
                      (uint8_t)(v[C_TANOM] > 0.5), (float)v[C_KR], (float)v[C_SOHC], &o);
        n++;
        if (o.state >= 1 && o.state <= 4) state_cnt[o.state]++;
        if (o.state != prev_state) trans++;
        prev_state = o.state;

        const int es = (int)lround(v[E_STATE]), ec = (int)lround(v[E_CAUSE]), ed = (int)lround(v[E_DOM]);
        const float di = fmaxf(fabsf(o.i_allow_dis - (float)v[E_IDIS]), fabsf(o.i_allow_chg - (float)v[E_ICHG]));
        const float dp = fmaxf(fmaxf(fabsf(o.psi - (float)v[E_PSI]), fabsf(o.psi_s - (float)v[E_PSIS])),
                               fabsf(o.psi_p - (float)v[E_PSIP]));
        max_di = fmaxf(max_di, di);
        max_dpsi = fmaxf(max_dpsi, dp);
        const int s_bad = o.state != es, c_bad = o.cause != ec, d_bad = o.dom != ed;
        bad_state += s_bad; bad_cause += c_bad; bad_dom += d_bad;
        bad_cur += di > TOL_I; bad_psi += dp > TOL_PSI;
        if ((s_bad || c_bad || d_bad || di > TOL_I || dp > TOL_PSI) && shown < show) {
            printf("  mismatch row %ld (test %d): state %u/%d cause %u/%d dom %u/%d dI %.4f dPsi %.5f\n",
                   n, (int)v[C_TEST], o.state, es, o.cause, ec, o.dom, ed, di, dp);
            shown++;
        }
    }
    fclose(f);
    printf("C decision_step vs Python decision.py: %ld samples, %ld test segments\n", n, n_test);
    printf("states visited: NORMAL %ld, DERATE %ld, LIMP %ld, SAFE %ld; state changes %ld\n",
           state_cnt[1], state_cnt[2], state_cnt[3], state_cnt[4], trans);
    printf("mismatches: state %ld, cause %ld, dominant %ld, current > %.2f A %ld, psi > %.0e %ld\n",
           bad_state, bad_cause, bad_dom, TOL_I, bad_cur, TOL_PSI, bad_psi);
    printf("max |current difference| %.4f A, max |psi difference| %.2e\n", max_di, max_dpsi);
    const int ok = !bad_state && !bad_cause && !bad_dom && !bad_cur && !bad_psi && !req_fail;
    printf("%s\n", ok ? "PASS" : "FAIL");
    return ok ? 0 : 1;
}
