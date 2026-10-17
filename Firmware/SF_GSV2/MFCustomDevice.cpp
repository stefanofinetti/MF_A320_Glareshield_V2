#include "MFCustomDevice.h"
#include "commandmessenger.h"
#include "allocateMem.h"
#include "MFEEPROM.h"
#include "GSV2_EFIS.h"
#include "GSV2_FCU.h"
#if defined(HAS_CONFIG_IN_FLASH)
#include "MFCustomDevicesConfig.h"
#else
const char CustomDeviceConfig[] PROGMEM = {};
#endif

extern MFEEPROM MFeeprom;

/* **********************************************************************************
    The custom device pins, type and configuration is stored in the EEPROM.
    While loading the config the adresses in the EEPROM are transferred to the
    constructor. Within the constructor you have to copy the EEPROM content to a
    buffer and evaluate it. The buffer is used for all 3 types (pins, type,
    configuration), so do it step by step.

    Both devices take the same two values: the I2C address (of the OLED on the
    EFIS, of the multiplexer on the FCU) and a config string naming the OLED
    controller, see GSV2_Panel::attach().
********************************************************************************** */
#define MEMLEN_STRING_BUFFER 64

// reads a string from EEPROM or Flash at given address which is '.' terminated and saves it to the buffer
bool MFCustomDevice::getStringFromMem(uint16_t addrMem, char *buffer, bool configFromFlash)
{
    char     temp    = 0;
    uint8_t  counter = 0;
    uint16_t length  = MFeeprom.get_length();
    buffer[0]        = 0x00;
    do {
        if (configFromFlash) {
            temp = pgm_read_byte_near(CustomDeviceConfig + addrMem++);
            if (addrMem > sizeof(CustomDeviceConfig))
                return false;
        } else {
            temp = MFeeprom.read_byte(addrMem++);
            if (addrMem > length)
                return false;
        }
        buffer[counter++] = temp;              // save character and locate next buffer position
        if (counter >= MEMLEN_STRING_BUFFER) { // nameBuffer will be exceeded
            buffer[0] = 0x00;                  // leave an empty string, not a truncated one
            return false;                      // abort copying to buffer
        }
    } while (temp != '.');      // reads until limiter '.' and locates the next free buffer position
    buffer[counter - 1] = 0x00; // replace '.' by NULL, terminates the string
    return true;
}

MFCustomDevice::MFCustomDevice()
{
    _initialized = false;
}

/* **********************************************************************************
    Within the connector pins, a device name and a config string can be defined.
    These informations are stored in the EEPROM or Flash like for the other devices.
    While reading the config from the EEPROM or Flash this function is called.
    It is the first function which will be called for the custom device.
    If it fits into the memory buffer, the constructor for the customer device
    will be called.
********************************************************************************** */
void MFCustomDevice::attach(uint16_t adrPin, uint16_t adrType, uint16_t adrConfig, bool configFromFlash)
{
    if (adrPin == 0) return;

    char    *params, *p = NULL;
    char     parameter[MEMLEN_STRING_BUFFER];
    uint8_t  addrI2C;
    void    *mem = nullptr;

    /* **********************************************************************************
        Read the Type from the EEPROM or Flash, copy it into a buffer and evaluate it.
        The string does NOT get stored as this would need a lot of RAM, instead a
        variable is used to store the type.
    ********************************************************************************** */
    getStringFromMem(adrType, parameter, configFromFlash);
    if (strcmp(parameter, "SF_GSV2_EFIS") == 0) {
        _customType = GSV2_EFIS_DEVICE;
        mem         = MF_ALLOC_TYPE(GSV2_EFIS, 1);
    } else if (strcmp(parameter, "SF_GSV2_FCU") == 0) {
        _customType = GSV2_FCU_DEVICE;
        mem         = MF_ALLOC_TYPE(GSV2_FCU, 1);
    } else {
        cmdMessenger.sendCmd(kStatus, F("Custom Device is not supported by this firmware version"));
        return;
    }

    /* **********************************************************************************
        Check if the device fits into the device buffer
    ********************************************************************************** */
    if (!mem) {
        cmdMessenger.sendCmd(kStatus, F("Custom Device does not fit in Memory"));
        // nothing was constructed, so do not let detach() dereference the pointer
        _customType = 0;
        return;
    }

    /* **********************************************************************************************
        Read the pins from the EEPROM or Flash, copy them into a buffer.
        '"I2C": { "Enabled": true }' is set in the device.json files, so the only value
        is the I2C address.
    ********************************************************************************************** */
    getStringFromMem(adrPin, parameter, configFromFlash);
    params  = strtok_r(parameter, "|", &p);
    addrI2C = params ? atoi(params) : 0;

    if (_customType == GSV2_EFIS_DEVICE)
        _panel = new (mem) GSV2_EFIS();
    else
        _panel = new (mem) GSV2_FCU();

    /* **********************************************************************************
        Read the configuration from the EEPROM or Flash: the OLED controller(s).
    ********************************************************************************** */
    getStringFromMem(adrConfig, parameter, configFromFlash);
    _panel->attach(addrI2C, parameter);
    _initialized = true;
}

/* **********************************************************************************
    The custom devives gets unregistered if a new config gets uploaded.
    It gets called from CustomerDevice::Clear(). The object lives in MobiFlight's
    device arena, which is reused afterwards, so its destructor is called here
    to free what it holds on the heap.
********************************************************************************** */
void MFCustomDevice::detach()
{
    _initialized = false;
    if (_customType && _panel) {
        _panel->detach();
        _panel->~GSV2_Panel();
        _panel = nullptr;
    }
}

/* **********************************************************************************
    Within in loop() the update() function is called regularly.
    It gets called from CustomerDevice::update()
********************************************************************************** */
void MFCustomDevice::update()
{
    if (!_initialized) return;
    _panel->update();
}

/* **********************************************************************************
    If an output for the custom device is defined in the connector,
    this function gets called when a new value is available.
    It gets called from CustomerDevice::OnSet()
********************************************************************************** */
void MFCustomDevice::set(int16_t messageID, char *setPoint)
{
    if (!_initialized) return;
    _panel->set(messageID, setPoint);
}
