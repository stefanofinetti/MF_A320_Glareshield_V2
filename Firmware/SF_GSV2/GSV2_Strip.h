#pragma once

#include <Adafruit_GFX.h>
#include "OLEDInterface.h"

#define GSV2_STRIP_BLOCKS 3
#define GSV2_STRIP_WIDTH  (GSV2_STRIP_BLOCKS * SCREEN_WIDTH) // 384

/* **********************************************************************************
    One strip of three butted displays seen as a single 384 x 64 canvas. x 0-127
    is the first display, 128-255 the second, 256-383 the third. The ~5 mm of
    black glass between two active areas has no pixels, so it is not part of the
    canvas: x 127 and x 128 are physically 5 mm apart. A field must therefore sit
    inside one 128 px block, which GSV2_FCU checks when it lays the fields out.

    Drawing goes through Adafruit_GFX as usual. Every pixel is routed to the one
    display being repainted, the target; pixels that belong to the other two are
    dropped, so each display can be repainted on its own, from its own buffer.
    setOrigin() shifts everything drawn after it, so a field can be drawn in its
    own coordinates, as V1 drew its windows, wherever it sits on the strip.

    In measure mode nothing is drawn: the canvas only records the horizontal
    extent of what would have been, to find each field's width.
********************************************************************************** */
class GSV2_Strip : public Adafruit_GFX
{
public:
    GSV2_Strip() : Adafruit_GFX(GSV2_STRIP_WIDTH, SCREEN_HEIGHT) {}

    void target(Adafruit_GFX *slice, uint8_t block)
    {
        _slice   = slice;
        _block   = block;
        _measure = false;
    }

    void measure()
    {
        _slice   = nullptr;
        _measure = true;
        _minX    = INT16_MAX;
        _maxX    = INT16_MIN;
    }

    void setOrigin(int16_t x, int16_t y)
    {
        _ox = x;
        _oy = y;
    }

    int16_t minX() const { return _minX; }
    int16_t maxX() const { return _maxX; }

    void drawPixel(int16_t x, int16_t y, uint16_t color) override
    {
        x += _ox;
        y += _oy;
        if (_measure) {
            if (x < _minX)
                _minX = x;
            if (x > _maxX)
                _maxX = x;
            return;
        }
        if (!_slice || y < 0 || y >= SCREEN_HEIGHT || x < 0 || x >= GSV2_STRIP_WIDTH)
            return;
        if (x / SCREEN_WIDTH != _block)
            return;
        _slice->drawPixel(x - _block * SCREEN_WIDTH, y, color);
    }

private:
    Adafruit_GFX *_slice   = nullptr;
    uint8_t       _block   = 0;
    bool          _measure = false;
    int16_t       _ox = 0, _oy = 0;
    int16_t       _minX = INT16_MAX, _maxX = INT16_MIN;
};
