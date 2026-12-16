#pragma once

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_SH110X.h>

#define SCREEN_WIDTH   128  // OLED display width, in pixels
#define SCREEN_HEIGHT  64   // OLED display height, in pixels
#define OLED_RESET     -1   // no reset pin on the modules

// Command bytes shared by the SSD1306 and the SH1106
#define OLED_CMD_CONTRAST    0x81
#define OLED_CMD_PRECHARGE   0xD9
#define OLED_CMD_VCOM        0xDB
#define OLED_CMD_DISPLAY_OFF 0xAE
#define OLED_CMD_DISPLAY_ON  0xAF

enum OLEDType {
    SSD1306,
    SH1106
};

/* **********************************************************************************
    One OLED module: the Adafruit driver that matches the controller, and its own
    1 KB framebuffer. The V1 Mega had to share one buffer among seven displays; the
    RP2040 has the RAM to give each display its own.

    Drawing goes through gfx(), which both drivers share. Only what Adafruit_GFX
    does not cover (init, clear, flush, raw commands) is switched on the type here.

    The driver is allocated on the heap and deleted in the destructor, which frees
    its framebuffer. A config upload from the Connector detaches and attaches the
    custom device again, so nothing must be left behind.
********************************************************************************** */
class OLEDInterface
{
public:
    OLEDInterface(OLEDType type, TwoWire *wire)
    {
        _type = type;
        if (_type == SSD1306) {
            _ssd1306 = new Adafruit_SSD1306(SCREEN_WIDTH, SCREEN_HEIGHT, wire, OLED_RESET);
            _gfx     = _ssd1306;
        } else {
            _sh1106 = new Adafruit_SH1106G(SCREEN_WIDTH, SCREEN_HEIGHT, wire, OLED_RESET);
            _gfx    = _sh1106;
        }
    }

    ~OLEDInterface()
    {
        delete _ssd1306;
        delete _sh1106;
    }

    // Wire is already running on GP0/GP1, so the driver must not begin() it again.
    bool begin(uint8_t i2cAddress)
    {
        if (_type == SSD1306)
            return _ssd1306->begin(SSD1306_SWITCHCAPVCC, i2cAddress, true, false);
        else
            return _sh1106->begin(i2cAddress, true);
    }

    Adafruit_GFX &gfx() { return *_gfx; }

    void clearDisplay()
    {
        if (_type == SSD1306)
            _ssd1306->clearDisplay();
        else
            _sh1106->clearDisplay();
    }

    void display()
    {
        if (_type == SSD1306)
            _ssd1306->display();
        else
            _sh1106->display();
    }

    void command(uint8_t c)
    {
        if (_type == SSD1306)
            _ssd1306->ssd1306_command(c);
        else
            _sh1106->oled_command(c);
    }

    /* Contrast alone (0x81) hardly dims these glasses: the pre-charge pulse and the
       VCOM deselect level light the pixels as well. drive scales those two, 255 being
       what the Adafruit drivers set at start and 0 the lowest the controllers allow.

       Pre-charge and discharge share one byte, in opposite nibbles on the two
       controllers. Neither may be 0, and their sum stays 16 so that the frame rate
       does not change with the brightness.

       Only call it while the display is asleep, see GSV2_Panel::applyBrightness(). */
    void setBrightness(uint8_t contrast, uint8_t drive)
    {
        uint8_t precharge = 1 + (drive * 14 + 127) / 255; // 1..15
        uint8_t discharge = 16 - precharge;
        uint8_t vcom      = (drive * 0x40 + 127) / 255;   // 0..0x40
        uint8_t periods   = _type == SSD1306 ? (precharge << 4) | discharge
                                             : (discharge << 4) | precharge;

        const uint8_t cmd[] = {OLED_CMD_CONTRAST, contrast,
                               OLED_CMD_PRECHARGE, periods,
                               OLED_CMD_VCOM, vcom};
        if (_type == SSD1306) {
            for (uint8_t c : cmd)
                _ssd1306->ssd1306_command(c);
        } else {
            _sh1106->oled_commandList(cmd, sizeof(cmd));
        }
    }

    void setOn(bool on)
    {
        command(on ? OLED_CMD_DISPLAY_ON : OLED_CMD_DISPLAY_OFF);
    }

private:
    OLEDType          _type;
    Adafruit_GFX     *_gfx     = nullptr;
    Adafruit_SSD1306 *_ssd1306 = nullptr;
    Adafruit_SH1106G *_sh1106  = nullptr;
};
