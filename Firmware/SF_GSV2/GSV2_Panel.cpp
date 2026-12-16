#include "GSV2_Panel.h"
#include "commandmessenger.h"

GSV2_Panel::GSV2_Panel(uint8_t oledCount)
{
    _oledCount = oledCount > GSV2_MAX_OLEDS ? GSV2_MAX_OLEDS : oledCount;
}

/* **********************************************************************************
    The config string from the Connector names the OLED controller. One word sets
    every display; on the FCU a list separated by '|' sets them one by one, in
    multiplexer channel order, e.g. "SH1106|SH1106|SSD1306|SH1106|SH1106".
    Anything that is not recognised is taken as SH1106, which is what V1 used.
    '.' and ',' cannot be used: the Connector uses them as separators.
********************************************************************************** */
static OLEDType parseType(const char *token)
{
    if (token && strstr(token, "1306"))
        return SSD1306;
    return SH1106;
}

void GSV2_Panel::attach(uint8_t addrI2C, const char *config)
{
    _addrI2C = addrI2C;

    // setSDA/setSCL only take effect while Wire is stopped
    Wire.end();
    Wire.setSDA(GSV2_I2C_SDA);
    Wire.setSCL(GSV2_I2C_SCL);
    Wire.setClock(GSV2_I2C_CLOCK);
    Wire.begin();
    // a transfer that times out restarts the I2C block instead of leaving it stuck
    Wire.setTimeout(25, true);
    beginBus();
    prepare();

    char    buffer[64];
    char   *token, *rest = nullptr;
    OLEDType type = SH1106;
    strncpy(buffer, config ? config : "", sizeof(buffer) - 1);
    buffer[sizeof(buffer) - 1] = 0x00;
    token = strtok_r(buffer, "| ", &rest);

    for (uint8_t n = 0; n < _oledCount; n++) {
        if (token) {
            type  = parseType(token);
            token = strtok_r(nullptr, "| ", &rest);
        }
        // once the list runs out, the last type given carries on
        _oled[n] = new OLEDInterface(type, &Wire);
        select(n);
        // the SH1106 driver reports a module that does not answer; the SSD1306 one does not check
        _present[n] = _oled[n]->begin(SCREEN_ADDRESS);
        if (!_present[n]) {
            char msg[48];
            snprintf(msg, sizeof(msg), "SF_GSV2: OLED %u does not answer, skipped", n);
            cmdMessenger.sendCmd(kStatus, msg);
            // a faulty channel can hold the bus, multiplexer included: start both again
            Wire.end();
            Wire.begin();
            beginBus();
        }
    }
    _initialised = true;

    for (uint8_t n = 0; n < _oledCount; n++)
        redraw(n);
}

void GSV2_Panel::detach()
{
    if (!_initialised)
        return;
    _initialised = false;
    for (uint8_t n = 0; n < _oledCount; n++) {
        if (present(n)) {
            select(n);
            _oled[n]->setOn(false);
        }
        delete _oled[n];
        _oled[n]  = nullptr;
        _present[n] = false;
    }
    endBus();
}

void GSV2_Panel::copyValue(char *dst, const char *src)
{
    // zero fill what follows the string: the padding code reads past the end on purpose
    strncpy(dst, src, VALUE_LEN - 1);
    dst[VALUE_LEN - 1] = 0x00;
}

void GSV2_Panel::set(int16_t messageID, char *message)
{
    if (!_initialised)
        return;

    bool wasShowing = showing();
    // the Connector sends values again when it comes back after closing
    if (messageID >= 0)
        _shutdown = false;

    switch (messageID) {
    case MSG_SHUTDOWN:
        _shutdown = true;
        break;

    case MSG_POWERSAVING:
        _powerSaving = (atoi(message) == 1);
        break;

    case MSG_BRIGHTNESS: {
        // the LVar is 0..1; anything above 1 is taken as raw contrast with the rest at
        // full, handy on the bench
        float level = atof(message);
        if (level < 0)
            level = 0;
        if (level <= 1.0f) {
            _contrast = (int16_t)(GSV2_CONTRAST_MIN + level * (255 - GSV2_CONTRAST_MIN) + 0.5f);
            _drive    = (uint8_t)(level * 255.0f + 0.5f);
        } else {
            _contrast = level > 255.0f ? 255 : (int16_t)level;
            _drive    = 255;
        }
        applyBrightness();
        break;
    }

    case MSG_POWER:
        _powered = (atoi(message) != 0);
        break;

    case MSG_LIGHT_TEST: {
        bool test = (atoi(message) == ANN_LT_TEST);
        if (test != _lightTest) {
            _lightTest = test;
            redrawMask(0xFF);
        }
        break;
    }

    default:
        redrawMask(setValue(messageID, message));
        break;
    }

    if (showing() != wasShowing)
        applyPower();
}

/* **********************************************************************************
    Nothing here needs new values from the Connector: this exists only so that a
    display which missed an update gets painted again instead of showing a stale
    frame until the next value happens to arrive. One display per call, in turn,
    so the loop is never blocked for more than one frame (about 25 ms).
    The brightness is not repeated here: see applyBrightness().
********************************************************************************** */
void GSV2_Panel::update()
{
    if (!_initialised || millis() - _lastRefresh < GSV2_REFRESH_MS)
        return;
    _lastRefresh = millis();
    redraw(_refreshIndex);
    if (++_refreshIndex >= _oledCount)
        _refreshIndex = 0;
}

void GSV2_Panel::redraw(uint8_t n)
{
    if (!_initialised || !present(n) || !showing())
        return;
    select(n);
    _oled[n]->clearDisplay();
    Adafruit_GFX &g = _oled[n]->gfx();
    g.setTextColor(1);
    g.setTextSize(1);
    draw(n, g);
    _oled[n]->display();
}

void GSV2_Panel::redrawMask(uint8_t mask)
{
    for (uint8_t n = 0; n < _oledCount; n++)
        if (mask & (1 << n))
            redraw(n);
}

/* **********************************************************************************
    These SH1106 glasses only take the new settings while asleep. Sent to a lit
    display, even the values it already has turn it dark until the next sleep / wake
    (0.0.5, 2026-12-16). So: all asleep, let the frame in progress end, set, wake.
********************************************************************************** */
void GSV2_Panel::applyBrightness()
{
    if (_contrast < 0)
        return;
    bool on = showing();
    if (on) {
        setAllOn(false);
        delay(GSV2_SLEEP_MS);
    }
    for (uint8_t n = 0; n < _oledCount; n++) {
        if (!present(n))
            continue;
        select(n);
        _oled[n]->setBrightness((uint8_t)_contrast, _drive);
    }
    if (on)
        setAllOn(true);
}

void GSV2_Panel::setAllOn(bool on)
{
    for (uint8_t n = 0; n < _oledCount; n++) {
        if (!present(n))
            continue;
        select(n);
        _oled[n]->setOn(on);
    }
}

/* **********************************************************************************
    Off is the controllers' sleep command, not a blank frame: the panel goes fully
    dark and the framebuffer is kept. While off nothing is redrawn, so coming back
    on repaints everything with the values that arrived meanwhile.
********************************************************************************** */
void GSV2_Panel::applyPower()
{
    bool on = showing();
    setAllOn(on);
    if (on)
        redrawMask(0xFF);
}
