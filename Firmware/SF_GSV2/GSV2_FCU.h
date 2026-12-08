#pragma once

#include "GSV2_Panel.h"
#include "GSV2_Strip.h"

// TCA9548A reset, active low, 10k pull-up on the board
#define GSV2_TCA_RESET_PIN 28

/* **********************************************************************************
    Six SH1106 in two strips of three, one per multiplexer channel, all at 0x3C:
    channels 0-2 = L1 L2 L3 (left strip), 3-5 = R1 R2 R3 (right strip). The
    display index is the channel, and its bit in the redraw mask. Display n is
    block n % 3 of canvas n / 3.
********************************************************************************** */
#define FCU_OLED_COUNT  6
#define FCU_CANVAS_LEFT  0
#define FCU_CANVAS_RIGHT 1

// The windows drawn on the strips
enum FcuField {
    FCU_FIELD_SPD,
    FCU_FIELD_HDG,
    FCU_FIELD_LBL_HDG, // HDG / TRK half of the HDG-V/S / TRK-FPA indicators
    FCU_FIELD_LBL_VS,  // V/S / FPA half
    FCU_FIELD_ALT,
    FCU_FIELD_VS,
    FCU_FIELD_COUNT
};

/* **********************************************************************************
    Where each window goes: the canvas, and the canvas position of the window's
    own (0, 0), the top left of V1's 128 x 64 window. This is the one place to
    edit once the knob positions are fixed in FreeCAD.

    PLACEHOLDERS: one window per display, SPD and HDG on the left strip, ALT and
    V/S on the right. The indicators are split across the centre bar, as on the
    real FCU: HDG / TRK at the right edge of L3, V/S / FPA at the left edge of R1
    (2026-12-08; on one display they all went to R1).

    A window whose drawing would cross x = 128 or 256 is moved at start to the
    next display (or the previous one, at the end of the strip), and the
    Connector log says so. One wider than a display is not drawn at all.
********************************************************************************** */
struct FcuPlace {
    uint8_t canvas;
    int16_t x;
    int16_t y;
};

static const FcuPlace FCU_LAYOUT[FCU_FIELD_COUNT] = {
    /* SPD */ {FCU_CANVAS_LEFT, 0, 0},
    /* HDG */ {FCU_CANVAS_LEFT, 128, 0},
    /* LBL HDG */ {FCU_CANVAS_LEFT, 256 + 84, 0},
    /* LBL VS  */ {FCU_CANVAS_RIGHT, 10, 0},
    /* ALT */ {FCU_CANVAS_RIGHT, 128, 0},
    /* VS  */ {FCU_CANVAS_RIGHT, 256, 0},
};

#define FCU_FIELD_HIDDEN 0xFF // display index of a window that does not fit

// Message IDs of the FCU, as in sf_gsv2_fcu.device.json
#define MSG_FCU_SPD_VALUE   0
#define MSG_FCU_SPD_MANAGED 1
#define MSG_FCU_SPD_MACH    2 // 0 = SPD, 1 = MACH
#define MSG_FCU_HDG_VALUE   3
#define MSG_FCU_HDG_MANAGED 4
#define MSG_FCU_TRK_MODE    5 // 0 = HDG-V/S, 1 = TRK-FPA
#define MSG_FCU_ALT_VALUE   6
#define MSG_FCU_ALT_MANAGED 7
#define MSG_FCU_VS_VALUE    8
#define MSG_FCU_FPA_VALUE   9
#define MSG_FCU_VS_MANAGED  10

class GSV2_FCU : public GSV2_Panel
{
public:
    GSV2_FCU() : GSV2_Panel(FCU_OLED_COUNT) {}

protected:
    void    select(uint8_t n) override;
    void    beginBus() override;
    void    prepare() override;
    void    endBus() override;
    void    draw(uint8_t n, Adafruit_GFX &g) override;
    uint8_t setValue(int16_t messageID, const char *message) override;

private:
    void    measureField(uint8_t f, int16_t &minX, int16_t &maxX);
    void    placeField(uint8_t f);
    uint8_t fieldMask(uint8_t f) const;
    void    drawField(uint8_t f, Adafruit_GFX &g);
    void    drawSpd(Adafruit_GFX &g);
    void    drawHdg(Adafruit_GFX &g);
    void    drawLblHdg(Adafruit_GFX &g);
    void    drawLblVs(Adafruit_GFX &g);
    void    drawAlt(Adafruit_GFX &g);
    void    drawVs(Adafruit_GFX &g);

    GSV2_Strip _strip;
    // where each window ended up after the seam check
    int16_t    _fieldX[FCU_FIELD_COUNT]    = {};
    int16_t    _fieldY[FCU_FIELD_COUNT]    = {};
    uint8_t    _fieldOled[FCU_FIELD_COUNT] = {FCU_FIELD_HIDDEN, FCU_FIELD_HIDDEN, FCU_FIELD_HIDDEN,
                                              FCU_FIELD_HIDDEN, FCU_FIELD_HIDDEN, FCU_FIELD_HIDDEN};

    uint8_t _spdManaged           = 0;
    uint8_t _spdMach              = 0;
    char    _spdValue[VALUE_LEN]  = "000";
    uint8_t _hdgManaged           = 0;
    char    _hdgValue[VALUE_LEN]  = "000";
    uint8_t _trkMode              = 0;
    uint8_t _altManaged           = 0;
    char    _altValue[VALUE_LEN]  = "00000";
    uint8_t _vsManaged            = 0;
    char    _vsValue[VALUE_LEN]   = "00000";
    char    _fpaValue[VALUE_LEN]  = "-0.0";
};
