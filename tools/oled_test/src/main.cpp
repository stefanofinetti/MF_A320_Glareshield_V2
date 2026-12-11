/*  FCU and EFIS OLED bench test, no MobiFlight (2026-12-05, EFIS 2026-12-12).

    For each TCA9548A channel 0-5 (L1 L2 L3 R1 R2 R3) it checks that the
    multiplexer and the SH1106 at 0x3C answer, starts the display and turns
    every pixel on with "entire display ON" (0xA5), so no frame buffer is
    involved. A display that answers but stays dark has a power or glass
    fault, not a software one.

    The report goes to USB serial at 115200 and is repeated every 5 s, so a
    terminal opened late still sees it. The pass is repeated too, so a
    display fixed while powered lights up on its own.

    FCU wiring: GP0 SDA, GP1 SCL, GP28 TCA9548A reset (active low).
    EFIS wiring (build with -DEFIS_OLED): GP0 SDA, GP1 SCL, one SH1106 straight
    on the bus, no multiplexer; its reset is the RC R11/C16 on the board.
*/
#include <Arduino.h>
#include <Wire.h>

static const uint8_t PIN_SDA = 0, PIN_SCL = 1, PIN_TCA_RST = 28;
static const uint8_t TCA = 0x70, OLED = 0x3C;
#ifdef EFIS_OLED
static const char *TITLE = "EFIS OLED test";
static const uint8_t CHANNELS = 1;
static const char *NAME[1] = {"BARO"};
#else
static const char *TITLE = "FCU OLED test";
static const uint8_t CHANNELS = 6;
static const char *NAME[6] = {"L1", "L2", "L3", "R1", "R2", "R3"};
#endif

static String report;

static void busStart()
{
    Wire.end();
    Wire.setSDA(PIN_SDA);
    Wire.setSCL(PIN_SCL);
    Wire.setClock(100000);
    Wire.begin();
    Wire.setTimeout(25, true);
}

static void tcaReset()
{
#ifdef EFIS_OLED
    busStart(); // no multiplexer: just restart the bus
    return;
#endif
    digitalWrite(PIN_TCA_RST, LOW);
    delay(2);
    digitalWrite(PIN_TCA_RST, HIGH);
    delay(2);
    busStart();
}

static bool ack(uint8_t addr)
{
    Wire.beginTransmission(addr);
    return Wire.endTransmission() == 0;
}

static bool tcaSelect(uint8_t mask)
{
#ifdef EFIS_OLED
    return true; // the display sits straight on the bus
#endif
    Wire.beginTransmission(TCA);
    Wire.write(mask);
    return Wire.endTransmission() == 0;
}

static bool cmds(const uint8_t *c, size_t n)
{
    Wire.beginTransmission(OLED);
    Wire.write(0x00); // command stream
    for (size_t i = 0; i < n; i++)
        Wire.write(c[i]);
    return Wire.endTransmission() == 0;
}

// SH1106 start-up from its datasheet: internal DC-DC on (pump from VDDB),
// contrast at maximum, then every pixel on regardless of RAM.
static const uint8_t INIT[] = {
    0xAE,       // display off
    0xD5, 0x80, // clock
    0xA8, 0x3F, // 64 lines
    0xD3, 0x00, // offset
    0x40,       // start line
    0xAD, 0x8B, // DC-DC on (SH1106)
    0x32,       // pump 8.0 V (SH1106)
    0x8D, 0x14, // charge pump on (SSD1306 family; an SH1106 ignores it)
    0xA1, 0xC8, // segment / COM direction
    0xDA, 0x12, // COM pins
    0x81, 0xFF, // contrast max
    0xD9, 0x22, // pre-charge
    0xDB, 0x40, // VCOMH
    0xA5,       // entire display ON
    0xA6,       // not inverted
    0xAF        // display on
};

// SH1106 status byte (read with D/C# = command): bit 6 = 1 while the display is OFF.
// A glass that ACKs but never changes it is not receiving the data bits: in I2C mode
// SDA comes in on D1 (FPC contact 19) and the ACK goes out on D2 (contact 20).
static int status()
{
    Wire.beginTransmission(OLED);
    Wire.write(0x00);
    if (Wire.endTransmission(false) != 0)
        return -1;
    if (Wire.requestFrom(OLED, (uint8_t)1) != 1)
        return -1;
    return Wire.read();
}

static String hex(int v)
{
    if (v < 0)
        return "--";
    String s = String(v, HEX);
    return (v < 16 ? "0x0" : "0x") + s;
}

static void line(const String &s)
{
    report += s + "\r\n";
    Serial.println(s);
}

static void runPass()
{
    report = "";
    line(String("=== ") + TITLE + " ===");
    pinMode(PIN_SDA, INPUT);
    pinMode(PIN_SCL, INPUT);
    line(String("Bus idle: SDA ") + (digitalRead(PIN_SDA) ? "high" : "LOW (stuck)") +
         ", SCL " + (digitalRead(PIN_SCL) ? "high" : "LOW (stuck)"));
    tcaReset();
#ifdef EFIS_OLED
    // with nothing on the bus only the 4.7k pull-ups answer for it: idle high
    // and no ACK at 0x3C is the right result before the carrier is soldered
#else
    if (!ack(TCA))
    {
        line("TCA9548A at 0x70: NO ANSWER. Stop: check the Zero side of the bus.");
        return;
    }
    line("TCA9548A at 0x70: ok");
#endif

    for (uint8_t ch = 0; ch < CHANNELS; ch++)
    {
        String s = String("ch ") + ch + " " + NAME[ch] + ": ";
        if (!tcaSelect(1 << ch))
        {
            s += "TCA does not take the channel";
        }
#ifndef EFIS_OLED
        else if (!ack(TCA))
        {
            s += "BUS LOCKED as soon as the channel opens (SCL/SDA shorted)";
        }
#endif
        else if (!ack(OLED))
        {
            s += "no answer at 0x3C";
        }
        else if (!cmds(INIT, sizeof(INIT)))
        {
            s += "answers, but the start-up commands fail";
        }
        else
        {
            static const uint8_t OFF[] = {0xAE}, ON[] = {0xAF};
            int on1 = status();
            cmds(OFF, 1);
            delay(5);
            int off = status();
            cmds(ON, 1);
            delay(5);
            int on2 = status();
            bool obeys = on1 >= 0 && off >= 0 && on2 >= 0 && !(on1 & 0x40) && (off & 0x40) && !(on2 & 0x40);
            s += "answers, start-up sent. Status on " + hex(on1) + " / off " + hex(off) + " / on " + hex(on2) +
                 (obeys ? ": OBEYS commands, must be ALL WHITE" : ": DOES NOT OBEY (data not reaching it: FPC contact 19?)");
        }
        line(s);
        if (!tcaSelect(0))
        {
            line("   (bus stuck after this channel: TCA reset)");
        }
        tcaReset();
    }
    line("If a display says ALL WHITE and stays dark: no +3V8 on it, or its glass/FPC.");
}

void setup()
{
#ifndef EFIS_OLED // on the EFIS GP28 is not the multiplexer reset: leave it alone
    pinMode(PIN_TCA_RST, OUTPUT);
    digitalWrite(PIN_TCA_RST, HIGH);
#endif
    Serial.begin(115200);
    uint32_t t = millis();
    while (!Serial && millis() - t < 3000)
        delay(10);
    delay(200); // displays power up
}

void loop()
{
    runPass();
    for (int i = 0; i < 5; i++)
    {
        delay(1000);
    }
}
