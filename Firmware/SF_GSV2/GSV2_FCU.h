#pragma once

#include "GSV2_Panel.h"

// TCA9548A reset, active low, 10k pull-up on the board
#define GSV2_TCA_RESET_PIN 28

// Multiplexer channels as wired on the FCU board. The channel is also the
// display's index, and its bit in the redraw mask.
#define FCU_OLED_SPD 0
#define FCU_OLED_HDG 1
#define FCU_OLED_LBL 2 // the HDG-V/S / TRK-FPA window
#define FCU_OLED_ALT 3
#define FCU_OLED_VS  4
#define FCU_OLED_COUNT 5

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

/* **********************************************************************************
    FCU: five OLEDs behind a TCA9548A, one per channel, all at 0x3C.
********************************************************************************** */
class GSV2_FCU : public GSV2_Panel
{
public:
    GSV2_FCU() : GSV2_Panel(FCU_OLED_COUNT) {}

protected:
    void    select(uint8_t n) override;
    void    beginBus() override;
    void    endBus() override;
    void    draw(uint8_t n, Adafruit_GFX &g) override;
    uint8_t setValue(int16_t messageID, const char *message) override;

private:
    void drawSpd(Adafruit_GFX &g);
    void drawHdg(Adafruit_GFX &g);
    void drawLbl(Adafruit_GFX &g);
    void drawAlt(Adafruit_GFX &g);
    void drawVs(Adafruit_GFX &g);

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
