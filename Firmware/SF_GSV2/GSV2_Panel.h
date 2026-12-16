#pragma once

#include <Arduino.h>
#include "OLEDInterface.h"

// I2C0 on the section boards. arduino-pico defaults to GP4/GP5, which the
// boards use for other things.
#define GSV2_I2C_SDA   0
#define GSV2_I2C_SCL   1
#define GSV2_I2C_CLOCK 400000

#define SCREEN_ADDRESS 0x3C // every OLED module sits at this address

#define GSV2_MAX_OLEDS 6

// Message IDs every section understands, the same on the EFIS and the FCU
#define MSG_BRIGHTNESS  20 // L:A_FCU_LIGHTING_TEXT, 0..1
#define MSG_POWER       21 // L:B_FCU_POWER, 0 / 1
#define MSG_LIGHT_TEST  22 // L:S_OH_IN_LT_ANN_LT, 2 = TEST
#define MSG_SHUTDOWN    -1 // sent by the Connector when it closes
#define MSG_POWERSAVING -2 // sent by the Connector entering / leaving power saving

// Contrast with the sim knob at its minimum. Fenix keeps a floor as well, so the
// displays never go fully dark while the FCU is powered.
#define GSV2_CONTRAST_MIN 8

// How long the displays sleep before new brightness settings are sent
#define GSV2_SLEEP_MS 30

#define ANN_LT_TEST 2 // position of the ANN LT switch that lights everything

#define VALUE_LEN 8 // longest value string kept, terminator included

// One display is repainted this often. Kept here and not in MF_CUSTOMDEVICE_POLL_MS,
// which core 3.1.4 passes as uint8_t: 500 there would silently become 244.
#define GSV2_REFRESH_MS 500

/* **********************************************************************************
    What the EFIS and the FCU have in common: a few OLEDs, their brightness, the
    power and light test state, and the periodic redraw. Each section only says
    how to reach display n and what to draw on it.
********************************************************************************** */
class GSV2_Panel
{
public:
    virtual ~GSV2_Panel() {}
    void attach(uint8_t addrI2C, const char *config);
    void detach();
    void set(int16_t messageID, char *message);
    void update();

protected:
    GSV2_Panel(uint8_t oledCount);

    // routes the I2C bus to display n; a no-op where there is no multiplexer
    virtual void select(uint8_t n) {}
    // how the section brings up its bus, e.g. the FCU resets its multiplexer.
    // Also called after a display failed to answer, to free a bus it may have
    // left stuck, so it must be safe to call more than once.
    virtual void beginBus() {}
    // runs once the bus is up and before the first frame, e.g. to lay out the FCU fields
    virtual void prepare() {}
    virtual void endBus() {}
    // fills display n's framebuffer; the caller clears it before and flushes it after
    virtual void draw(uint8_t n, Adafruit_GFX &g) = 0;
    // handles the section's own messages; returns which displays to redraw, one bit each
    virtual uint8_t setValue(int16_t messageID, const char *message) = 0;

    void redraw(uint8_t n);
    void redrawMask(uint8_t mask);
    static void copyValue(char *dst, const char *src);

    uint8_t        _addrI2C;
    bool           _lightTest = false;

private:
    void applyBrightness();
    void setAllOn(bool on);
    void applyPower();
    bool showing() const { return _powered && !_powerSaving && !_shutdown; }
    bool present(uint8_t n) const { return n < _oledCount && _oled[n] && _present[n]; }

    uint8_t        _oledCount;
    OLEDInterface *_oled[GSV2_MAX_OLEDS] = {};
    bool           _present[GSV2_MAX_OLEDS] = {}; // answered at start; the others are never addressed again
    bool           _initialised  = false;
    bool           _powered      = true;  // until the sim says otherwise, so a bench test shows something
    bool           _powerSaving  = false;
    bool           _shutdown     = false;
    int16_t        _contrast     = -1;    // -1 = leave the driver's default until a value arrives
    uint8_t        _drive        = 255;   // pre-charge and VCOM, see OLEDInterface::setBrightness()
    uint8_t        _refreshIndex = 0;     // which display update() redraws next
    uint32_t       _lastRefresh  = 0;
};
