/* SPDX-License-Identifier: GPL-2.0-or-later */
/* X0X KICKS through the SDK alpha: one page and one render for Digitakt mk1 and Digitone mk1. */
#include "elekloader/sdk_alpha_machine.h"
#include "../../targets/coldfire/engine.h"

enum { TONE_TUNE, DECAY, ATTACK, MODEL };
static const struct elek_ui_knob tone_tune = { .id = TONE_TUNE, .label = "TNTUN", .def = ELEK_UI_BOUND(64) };
static const struct elek_ui_knob decay = { .id = DECAY, .label = "DECAY", .def = ELEK_UI_BOUND(64) };
static const struct elek_ui_knob attack = { .id = ATTACK, .label = "ATTK", .def = ELEK_UI_BOUND(64) };
/* "808" and "909" in 4x7 digits: columns 1-4, 6-9 and 11-14 (bit 15 is the left). */
#define DIGITS(a, b, c) (uint16_t)((a) << 11 | (b) << 6 | (c) << 1)
#define NUMBER(a, b, c) { .rows = { [4] = DIGITS(a##0, b##0, c##0), DIGITS(a##1, b##1, c##1), \
    DIGITS(a##2, b##2, c##2), DIGITS(a##3, b##3, c##3), DIGITS(a##4, b##4, c##4), \
    DIGITS(a##5, b##5, c##5), DIGITS(a##6, b##6, c##6) } }
enum { D0_0 = 6, D0_1 = 9, D0_2 = 9, D0_3 = 9, D0_4 = 9, D0_5 = 9, D0_6 = 6,
       D8_0 = 6, D8_1 = 9, D8_2 = 9, D8_3 = 6, D8_4 = 9, D8_5 = 9, D8_6 = 6,
       D9_0 = 6, D9_1 = 9, D9_2 = 9, D9_3 = 7, D9_4 = 1, D9_5 = 9, D9_6 = 6 };
static const struct elek_ui_glyph models[] = { NUMBER(D8_, D0_, D8_), NUMBER(D9_, D0_, D9_) };
static const struct elek_ui_knob model = { .id = MODEL, .label = "MODEL", .glyph = &models[0] };
static const struct elek_ui_page pages[] = {
    { .label = "X0X KICKS", .knob = {
        [ELEK_ENCODER_A] = &tone_tune, [ELEK_ENCODER_B] = &decay,
        [ELEK_ENCODER_C] = &attack, [ELEK_ENCODER_F] = &model } },
};

/* The engine's own split: 909 from native 16384 (64) up. */
static void present(const struct elek_ui_context *ctx, struct elek_ui_presentation *out)
{
    uint32_t is909 = ctx->knob[MODEL]->raw_value >= 16384;
    out->knob[MODEL]->glyph = &models[is909];
    out->knob[TONE_TUNE]->label = is909 ? "TUNE" : "TONE";
    out->knob[ATTACK]->visible = is909;
}

static struct x0x_voice voices[ELEK_VOICES_MAX];
static uint16_t blocks[ELEK_VOICES_MAX], quiet[ELEK_VOICES_MAX];

static void render(const struct elek_ui_context *ctx, const struct elek_voice *v, int32_t *out)
{
    if (v->voice >= ELEK_VOICES_MAX || ctx->knob_count != 4) {
        x0x_silence(out);
        return;
    }
    /* The engine takes native 8.8 positions; MODEL and the controls latch on START. */
    x0x_render(&voices[v->voice], out, v->fresh,
        (uint32_t)ctx->knob[TONE_TUNE]->raw_value, (uint32_t)ctx->knob[DECAY]->raw_value,
        (uint32_t)ctx->knob[MODEL]->raw_value, (uint32_t)ctx->knob[ATTACK]->raw_value);
    /* +6 dB for both models: the 909 then peaks near full scale (0.50 before) and the 808 (0.32)
     * matches its loudness at the default controls. Clamped so a louder setting cannot wrap. */
    int32_t peak = 0;
    for (int i = 0; i < ELEK_VOICE_FRAMES; ++i) {
        int32_t s = out[i];
        int32_t magnitude = s < 0 ? ~s : s;                  /* ~s: no overflow at INT32_MIN */
        peak = magnitude > peak ? magnitude : peak;
        out[i] = s > INT32_MAX / 2 ? INT32_MAX : s < -(INT32_MAX / 2) ? -INT32_MAX : s * 2;
    }
    /* Stop synthesizing a tail once it is inaudible: after the 909 onset (block 36), 40 blocks in
     * a row (27 ms, longer than a 52 Hz cycle) below -90 dBFS of engine output. The next trig
     * restarts the voice. */
    if (v->fresh)
        blocks[v->voice] = quiet[v->voice] = 0;
    if (++blocks[v->voice] > 36) {
        quiet[v->voice] = peak < 67909 ? quiet[v->voice] + 1 : 0; /* 2^31 * 10^(-90/20): -90 dBFS */
        if (quiet[v->voice] >= 40)
            voices[v->voice].selected = 0;
        if (blocks[v->voice] > 60000)
            blocks[v->voice] = 37;                                /* stay past the onset, no wrap */
    }
}

static const struct elek_machine machine = {
    .id = 20, .name = "X0X KICKS", .short_name = "X0X",
    .pages = pages, .page_count = 1, .present = present, .render = render,
};
ELEK_REGISTER_MACHINE(machine);
