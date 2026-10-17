#pragma once

#include <Arduino.h>
#include "GSV2_Panel.h"

// one entry per custom device type this firmware knows
enum {
    GSV2_EFIS_DEVICE = 1,
    GSV2_FCU_DEVICE
};

class MFCustomDevice
{
public:
    MFCustomDevice();
    void attach(uint16_t adrPin, uint16_t adrType, uint16_t adrConfig, bool configFromFlash = false);
    void detach();
    void update();
    void set(int16_t messageID, char *setPoint);

private:
    bool        getStringFromMem(uint16_t addrMem, char *buffer, bool configFromFlash);
    bool        _initialized = false;
    GSV2_Panel *_panel       = nullptr;
    uint8_t     _customType  = 0;
};
