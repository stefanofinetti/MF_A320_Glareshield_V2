#pragma once

#include "GSV2_Panel.h"

// Message IDs of the EFIS, as in sf_gsv2_efis.device.json
#define MSG_EFIS_BARO_SELECT 0 // inHg = 0, hPa = 1
#define MSG_EFIS_BARO_HPA    1
#define MSG_EFIS_BARO_INHG   2 // without the dot
#define MSG_EFIS_BARO_MODE   3 // 0 = QFE, 1 = QNH, 2 = STD

/* **********************************************************************************
    EFIS L or R: one OLED, the barometer window, straight on the bus. The same
    firmware serves both sides; the Connector tells them apart by serial.
********************************************************************************** */
class GSV2_EFIS : public GSV2_Panel
{
public:
    GSV2_EFIS() : GSV2_Panel(1) {}

protected:
    void    draw(uint8_t n, Adafruit_GFX &g) override;
    uint8_t setValue(int16_t messageID, const char *message) override;

private:
    // comes up showing what the aircraft shows cold and dark: QNH 1013 hPa
    uint8_t _baroMode             = 1;
    uint8_t _baroSelect           = 1;
    char    _valueHpa[VALUE_LEN]  = "1013";
    char    _valueInHg[VALUE_LEN] = "2992";
};
