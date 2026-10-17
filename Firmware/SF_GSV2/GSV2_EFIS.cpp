#include "GSV2_EFIS.h"
#include <Fonts/FreeSans9pt7b.h>
#include "Fonts/DSEG7Classic_Regular20pt7b.h" // https://github.com/keshikan/DSEG and https://rop.nl/truetype2gfx/
#include "Fonts/DSEG7Classic_Regular22pt7b.h"

uint8_t GSV2_EFIS::setValue(int16_t messageID, const char *message)
{
    switch (messageID) {
    case MSG_EFIS_BARO_SELECT:
        _baroSelect = atoi(message);
        break;
    case MSG_EFIS_BARO_HPA:
        copyValue(_valueHpa, message);
        break;
    case MSG_EFIS_BARO_INHG:
        copyValue(_valueInHg, message);
        break;
    case MSG_EFIS_BARO_MODE:
        _baroMode = atoi(message);
        break;
    default:
        return 0;
    }
    return 0x01;
}

// Drawing as V1 (FCU_EFIS.cpp, from Gagagu by way of elral)
void GSV2_EFIS::draw(uint8_t n, Adafruit_GFX &g)
{
    if (_lightTest) {
        g.setFont(&FreeSans9pt7b);
        g.setCursor(20, 15);
        g.println("QFE");
        g.setCursor(85, 15);
        g.println("QNH");
        g.setFont(&DSEG7Classic_Regular20pt7b);
        g.setCursor(0, 60);
        g.println("8888");
        g.fillCircle(64, 60, 2, 1);
        return;
    }

    if (_baroMode == 2 || _baroMode == 3) {
        g.setFont(&DSEG7Classic_Regular22pt7b);
        g.setCursor(10, 60);
        g.println("5td");
        return;
    }

    g.setFont(&FreeSans9pt7b);
    if (_baroMode == 0) {
        g.setCursor(0, 15);
        g.println("QFE");
    } else {
        g.setCursor(85, 15);
        g.println("QNH");
    }
    g.setFont(&DSEG7Classic_Regular20pt7b);
    g.setCursor(0, 60);
    if (_baroSelect == 0) {
        g.println(_valueInHg);
        g.fillCircle(64, 60, 2, 1);
    } else {
        g.println(_valueHpa);
    }
}
