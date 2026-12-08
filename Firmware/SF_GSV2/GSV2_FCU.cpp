#include "GSV2_FCU.h"
#include "commandmessenger.h"
#include <Fonts/FreeSans18pt7b.h>
#include "Fonts/FreeSans8pt7b.h"
#include "Fonts/DSEG7Classic_Regular15pt7b.h" // https://github.com/keshikan/DSEG and https://rop.nl/truetype2gfx/

/* **********************************************************************************
    The multiplexer is reset once at start, so it comes up with every channel off
    whatever state it was left in. The pin is then held high (the board's pull-up
    would do the same).
********************************************************************************** */
void GSV2_FCU::beginBus()
{
    pinMode(GSV2_TCA_RESET_PIN, OUTPUT);
    digitalWrite(GSV2_TCA_RESET_PIN, LOW);
    delayMicroseconds(10);
    digitalWrite(GSV2_TCA_RESET_PIN, HIGH);
    delayMicroseconds(10);
}

void GSV2_FCU::endBus()
{
    // all channels off
    Wire.beginTransmission(_addrI2C);
    Wire.write(0);
    Wire.endTransmission();
}

/* **********************************************************************************
    The TCA9548A switches on the STOP of the write, so the display can be addressed
    straight away. V1 waited 5 ms here, for every display drawn.
********************************************************************************** */
void GSV2_FCU::select(uint8_t n)
{
    Wire.beginTransmission(_addrI2C);
    Wire.write(1 << n);
    Wire.endTransmission();
}

/* **********************************************************************************
    Lays the windows out on the strips: measures how wide each one really draws,
    then moves any that would cross a seam. Done once, before the first frame.
********************************************************************************** */
void GSV2_FCU::prepare()
{
    _strip.setTextSize(1);
    _strip.setTextWrap(false);
    for (uint8_t f = 0; f < FCU_FIELD_COUNT; f++)
        placeField(f);
}

/* **********************************************************************************
    The extent of a window, in its own coordinates, over every state that changes
    what it draws: the light test, and every mix of the TRK-FPA / MACH and managed
    flags. DSEG7 digits all have the same advance, so the values at hand stand for
    any value of the same length.
********************************************************************************** */
void GSV2_FCU::measureField(uint8_t f, int16_t &minX, int16_t &maxX)
{
    const bool    test = _lightTest;
    const uint8_t spdM = _spdManaged, mach = _spdMach, hdgM = _hdgManaged;
    const uint8_t trk = _trkMode, altM = _altManaged, vsM = _vsManaged;

    minX = INT16_MAX;
    maxX = INT16_MIN;
    for (uint8_t pass = 0; pass < 5; pass++) {
        // pass 0: light test; passes 1-4: the mode and managed flags, 00 01 10 11
        uint8_t mix = pass - 1;
        _lightTest  = (pass == 0);
        _trkMode    = _spdMach = mix & 0x01;
        _spdManaged = _hdgManaged = _altManaged = _vsManaged = (mix >> 1) & 0x01;

        _strip.measure();
        _strip.setOrigin(0, 0);
        drawField(f, _strip);
        if (_strip.minX() < minX)
            minX = _strip.minX();
        if (_strip.maxX() > maxX)
            maxX = _strip.maxX();
    }

    _lightTest  = test;
    _spdManaged = spdM;
    _spdMach    = mach;
    _hdgManaged = hdgM;
    _trkMode    = trk;
    _altManaged = altM;
    _vsManaged  = vsM;
}

/* **********************************************************************************
    The seam rule: a window must lie inside one 128 px block of its strip. One that
    crosses x = 128 or 256 is moved right until it starts on the next display or,
    when that would run off the strip, left until it ends on the previous one.
    One wider than a display cannot be placed and is not drawn.
********************************************************************************** */
void GSV2_FCU::placeField(uint8_t f)
{
    const FcuPlace &p = FCU_LAYOUT[f];
    int16_t         minX, maxX;
    int16_t         x = p.x;

    _fieldOled[f] = FCU_FIELD_HIDDEN;
    measureField(f, minX, maxX);
    if (minX > maxX)
        return; // draws nothing
    if (maxX - minX + 1 > SCREEN_WIDTH) {
        cmdMessenger.sendCmd(kStatus, F("SF_GSV2: an FCU window is wider than a display, not drawn"));
        return;
    }

    // keep it on the strip
    if (x + minX < 0)
        x = -minX;
    else if (x + maxX >= GSV2_STRIP_WIDTH)
        x = GSV2_STRIP_WIDTH - 1 - maxX;

    int16_t left  = x + minX;
    int16_t right = x + maxX;
    if (left / SCREEN_WIDTH != right / SCREEN_WIDTH) {
        int16_t seam = (right / SCREEN_WIDTH) * SCREEN_WIDTH;
        if (seam + (maxX - minX) < GSV2_STRIP_WIDTH)
            x += seam - left;            // start on the next display
        else
            x -= right - (seam - 1);     // end on the previous one
        cmdMessenger.sendCmd(kStatus, F("SF_GSV2: an FCU window crossed a seam and was moved"));
    }

    _fieldX[f]    = x;
    _fieldY[f]    = p.y;
    _fieldOled[f] = p.canvas * GSV2_STRIP_BLOCKS + (x + minX) / SCREEN_WIDTH;
}

uint8_t GSV2_FCU::fieldMask(uint8_t f) const
{
    return _fieldOled[f] == FCU_FIELD_HIDDEN ? 0 : (1 << _fieldOled[f]);
}

uint8_t GSV2_FCU::setValue(int16_t messageID, const char *message)
{
    switch (messageID) {
    case MSG_FCU_SPD_VALUE:
        copyValue(_spdValue, message);
        return fieldMask(FCU_FIELD_SPD);
    case MSG_FCU_SPD_MANAGED:
        _spdManaged = atoi(message);
        return fieldMask(FCU_FIELD_SPD);
    case MSG_FCU_SPD_MACH:
        _spdMach = atoi(message);
        return fieldMask(FCU_FIELD_SPD);
    case MSG_FCU_HDG_VALUE:
        copyValue(_hdgValue, message);
        return fieldMask(FCU_FIELD_HDG);
    case MSG_FCU_HDG_MANAGED:
        _hdgManaged = atoi(message);
        return fieldMask(FCU_FIELD_HDG);
    case MSG_FCU_TRK_MODE:
        _trkMode = atoi(message);
        return fieldMask(FCU_FIELD_HDG) | fieldMask(FCU_FIELD_LBL_HDG) | fieldMask(FCU_FIELD_LBL_VS) |
               fieldMask(FCU_FIELD_VS);
    case MSG_FCU_ALT_VALUE:
        copyValue(_altValue, message);
        return fieldMask(FCU_FIELD_ALT);
    case MSG_FCU_ALT_MANAGED:
        _altManaged = atoi(message);
        return fieldMask(FCU_FIELD_ALT);
    case MSG_FCU_VS_VALUE:
        copyValue(_vsValue, message);
        return fieldMask(FCU_FIELD_VS);
    case MSG_FCU_FPA_VALUE:
        copyValue(_fpaValue, message);
        return fieldMask(FCU_FIELD_VS);
    case MSG_FCU_VS_MANAGED:
        _vsManaged = atoi(message);
        return fieldMask(FCU_FIELD_VS);
    default:
        return 0;
    }
}

/* **********************************************************************************
    Display n is block n % 3 of strip n / 3. Every window placed on it is drawn
    through the strip canvas, which keeps only this display's pixels. A display
    with no window stays blank.
********************************************************************************** */
void GSV2_FCU::draw(uint8_t n, Adafruit_GFX &g)
{
    _strip.target(&g, n % GSV2_STRIP_BLOCKS);
    _strip.setTextColor(1);
    _strip.setTextSize(1);
    _strip.setTextWrap(false);
    for (uint8_t f = 0; f < FCU_FIELD_COUNT; f++) {
        if (_fieldOled[f] != n)
            continue;
        _strip.setOrigin(_fieldX[f], _fieldY[f]);
        drawField(f, _strip);
    }
}

void GSV2_FCU::drawField(uint8_t f, Adafruit_GFX &g)
{
    switch (f) {
    case FCU_FIELD_SPD:
        drawSpd(g);
        break;
    case FCU_FIELD_HDG:
        drawHdg(g);
        break;
    case FCU_FIELD_LBL_HDG:
        drawLblHdg(g);
        break;
    case FCU_FIELD_LBL_VS:
        drawLblVs(g);
        break;
    case FCU_FIELD_ALT:
        drawAlt(g);
        break;
    case FCU_FIELD_VS:
        drawVs(g);
        break;
    }
}

/* **********************************************************************************
    Drawing as V1 (FCU_EFIS.cpp, from Gagagu by way of elral). The values arrive as
    strings without leading zeros; the padding below reads past the end of a value
    on purpose and relies on copyValue() having zero filled the rest.
********************************************************************************** */
void GSV2_FCU::drawSpd(Adafruit_GFX &g)
{
    g.setFont(&FreeSans8pt7b);
    if (_lightTest) {
        g.setCursor(25, 20);
        g.println("SPD");
        g.setCursor(65, 20);
        g.println("MACH");
        g.setFont(&DSEG7Classic_Regular15pt7b);
        g.setCursor(28, 55);
        g.println("888");
        g.fillCircle(104, 40, 3, 1);
        return;
    }

    if (_spdMach == 1) {
        g.setCursor(65, 20);
        g.println("MACH");
    } else {
        g.setCursor(25, 20);
        g.println("SPD");
    }

    g.setFont(&DSEG7Classic_Regular15pt7b);
    g.setCursor(28, 55);
    if (_spdManaged == 1) {
        g.println("---");
        g.fillCircle(104, 40, 3, 1);
    } else {
        g.println(_spdValue);
    }
}

void GSV2_FCU::drawHdg(Adafruit_GFX &g)
{
    char hdg[4] = "000";

    g.setFont(&FreeSans8pt7b);
    if (_lightTest) {
        g.setCursor(20, 20);
        g.println("HDG");
        g.setCursor(60, 20);
        g.println("TRK");
        g.setCursor(95, 20);
        g.println("LAT");
        g.setFont(&DSEG7Classic_Regular15pt7b);
        g.setCursor(28, 55);
        g.println("888");
        g.fillCircle(104, 40, 3, 1);
        return;
    }

    if (_trkMode == 0) {
        g.setCursor(20, 20);
        g.println("HDG");
    } else {
        g.setCursor(60, 20);
        g.println("TRK");
    }
    g.setCursor(95, 20);
    g.println("LAT");

    g.setFont(&DSEG7Classic_Regular15pt7b);
    g.setCursor(28, 55);
    if (_hdgManaged == 1) {
        g.println("---");
        g.fillCircle(104, 40, 3, 1);
        return;
    }

    if (_hdgValue[1] == 0x00) {
        hdg[2] = _hdgValue[0];
    } else if (_hdgValue[2] == 0x00) {
        hdg[1] = _hdgValue[0];
        hdg[2] = _hdgValue[1];
    } else {
        hdg[0] = _hdgValue[0];
        hdg[1] = _hdgValue[1];
        hdg[2] = _hdgValue[2];
    }
    g.println(hdg);
}

// V1 drew both halves in one window, HDG/TRK at x 30 and V/S/FPA at x 74.
void GSV2_FCU::drawLblHdg(Adafruit_GFX &g)
{
    g.setFont(&FreeSans8pt7b);
    if (_lightTest || _trkMode == 0) {
        g.setCursor(0, 30);
        g.println("HDG");
    }
    if (_lightTest || _trkMode != 0) {
        g.setCursor(0, 45);
        g.println("TRK");
    }
}

void GSV2_FCU::drawLblVs(Adafruit_GFX &g)
{
    g.setFont(&FreeSans8pt7b);
    if (_lightTest || _trkMode == 0) {
        g.setCursor(0, 30);
        g.println("V/S");
    }
    if (_lightTest || _trkMode != 0) {
        g.setCursor(0, 45);
        g.println("FPA");
    }
}

void GSV2_FCU::drawAlt(Adafruit_GFX &g)
{
    char alt[6] = "00000";

    g.setFont(&FreeSans8pt7b);
    g.setCursor(52, 20);
    g.print("ALT");
    g.setCursor(94, 20);
    g.print("LVL");
    g.print("/");
    g.drawFastVLine(82, 15, 5, 1);
    g.drawFastHLine(82, 15, 10, 1);

    g.setFont(&DSEG7Classic_Regular15pt7b);
    g.setCursor(0, 55);
    if (_lightTest) {
        g.print("88888");
        g.fillCircle(124, 39, 3, 1);
        return;
    }

    if (_altValue[3] == 0x00) {
        alt[2] = _altValue[0];
        alt[3] = _altValue[1];
        alt[4] = _altValue[2];
    } else if (_altValue[4] == 0x00) {
        alt[1] = _altValue[0];
        alt[2] = _altValue[1];
        alt[3] = _altValue[2];
        alt[4] = _altValue[3];
    } else {
        memcpy(alt, _altValue, 5);
    }
    g.print(alt);

    if (_altManaged == 1)
        g.fillCircle(124, 39, 3, 1);
}

void GSV2_FCU::drawVs(Adafruit_GFX &g)
{
    char vs[12] = "0000";

    g.setFont(&FreeSans8pt7b);
    if (_lightTest) {
        g.setCursor(40, 20);
        g.print("V/S");
        g.setCursor(86, 20);
        g.print("FPA");
        g.drawFastHLine(26, 15, 10, 1);
        g.drawFastVLine(36, 15, 5, 1);
        g.setFont(&FreeSans18pt7b);
        g.setCursor(0, 50);
        g.print("+");
        g.setFont(&DSEG7Classic_Regular15pt7b);
        g.setCursor(24, 55);
        g.print("8888");
        return;
    }

    g.setCursor(2, 20);
    g.print("CH");
    if (_trkMode == 0) {
        g.setCursor(40, 20);
        g.print("V/S");
    } else {
        g.setCursor(86, 20);
        g.print("FPA");
    }
    g.drawFastHLine(26, 15, 10, 1);
    g.drawFastVLine(36, 15, 5, 1);

    if (_vsManaged == 1) {
        g.setFont(&DSEG7Classic_Regular15pt7b);
        g.setCursor(0, 55);
        g.print("-----");
        return;
    }

    if (_trkMode == 0) {
        // V/S in hundreds of feet per minute, sign in front
        if (_vsValue[1] == 0x00) {
            g.setFont(&FreeSans18pt7b);
            g.setCursor(0, 50);
            g.print("+");
            g.setFont(&DSEG7Classic_Regular15pt7b);
            g.setCursor(24, 55);
            g.print(vs);
        } else if (_vsValue[0] == '-') {
            g.setFont(&DSEG7Classic_Regular15pt7b);
            g.setCursor(0, 55);
            g.print("-");
            if (_vsValue[4] == 0x00) {
                vs[1] = _vsValue[1];
                vs[2] = _vsValue[2];
                vs[3] = _vsValue[3];
            } else {
                memcpy(vs, _vsValue + 1, 4);
            }
            g.print(vs);
        } else {
            g.setFont(&FreeSans18pt7b);
            g.setCursor(0, 50);
            g.print("+");
            if (_vsValue[3] == 0x00) {
                vs[1] = _vsValue[0];
                vs[2] = _vsValue[1];
                vs[3] = _vsValue[2];
            } else {
                memcpy(vs, _vsValue, 4);
            }
            g.setFont(&DSEG7Classic_Regular15pt7b);
            g.setCursor(24, 55);
            g.print(vs);
        }
        return;
    }

    // FPA in degrees, one decimal
    if (_fpaValue[0] == '-') {
        g.setFont(&DSEG7Classic_Regular15pt7b);
        g.setCursor(0, 55);
        strcpy(vs, _fpaValue);
        if (_fpaValue[2] == 0x00)
            strcat(vs, ".0");
        g.print(vs);
    } else {
        g.setFont(&FreeSans18pt7b);
        g.setCursor(0, 50);
        g.print("+");
        if (strcmp(_fpaValue, "0") == 0) {
            strcpy(vs, "0.0");
        } else if (_fpaValue[1] == 0x00) {
            strcpy(vs, _fpaValue);
            strcat(vs, ".0");
        } else {
            vs[0] = _fpaValue[0];
            vs[1] = _fpaValue[1];
            vs[2] = _fpaValue[2];
            vs[3] = 0x00;
        }
        g.setFont(&DSEG7Classic_Regular15pt7b);
        g.setCursor(24, 55);
        g.print(vs);
    }
}
