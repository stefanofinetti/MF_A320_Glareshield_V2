"""Write the EFIS L and EFIS R V2 configs into a MobiFlight project (.mfproj, JSON).

    python tools/mfproj/build_efis.py C:/Users/sfine/Documents/SF_Cockpit_V2.mfproj

The project stays ONE file. Each EFIS gets its own profile inside it (an entry
of ConfigFiles, labelled "SF GSV2 EFIS L" / "SF GSV2 EFIS R"), next to the FCU
profile that build_fcu.py writes; one RUN runs them all (Connector 11.4).
A second run replaces this script's configs (GUIDs derived from side + name)
and leaves every other config in the profile alone. Close the project in the
Connector before running it, or the Connector saves its own copy over it.

The Fenix variables and commands are V1's (rmp_v5.mfproj, board "SF FCU"),
which worked in the sim: EFIS1 = captain = EFIS L, EFIS2 = F/O = EFIS R.
What changed for V2:
  * inputs come from the 74HC165 chain (`InputShifter:n`, pins as in
    docs/mobiflight_config.md, EFIS section);
  * hPa/inHg is a Hall sensor on one input (press = hPa, release = inHg)
    instead of two lever throws;
  * annunciators are TLC5927 outputs and light on ANN LT TEST as well;
  * each EFIS has its own custom device SF_GSV2_EFIS, message IDs 0-3 and
    20-22 (Firmware/README.md), instead of a share of V1's FCU device;
  * two PWM channels, integral lighting and annunciator dimmer, on the same
    sim variables as the FCU (docs/architecture.md, lighting channels).

Both boards carry the same device names; the Connector tells them apart by
the board name and serial. Rename the boards to the CONTROLLERS names below.
A serial not known yet is written as "SN-", never "": the Connector (11.4.3,
ControllerAutoBinder) binds by name only when the serial prefix matches too.
With "" the profile stays unbound and its outputs are dropped without an
error, while the board's inputs still show in the log (2026-12-15).
"""
import json
import os
import shutil
import sys
import uuid
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_fcu import LT_TEST, NS, action, num, profile, transform  # noqa: E402

CONTROLLERS = {
    "L": {"Name": "SF GSV2 EFIS L", "Serial": "SN-"},  # not known yet: bound by name
    "R": {"Name": "SF GSV2 EFIS R", "Serial": "SN-50552078A8AD471C"},
}
SIM = {"L": "EFIS1", "R": "EFIS2"}  # Fenix: EFIS1 captain side, EFIS2 F/O side

# Device names on each board (the same on both)
ISR = "InputShifter"      # input shift register, 74HC165, 4 modules
ENC = "EFIS_BARO_ENC"     # encoder GP2/GP3
ANN = "EFIS_ANN"          # output shift register, TLC5927, 2 modules
OLED = "SF GSV2 EFIS"     # custom device SF_GSV2_EFIS, keeps the default name the Connector gives it
INTEG = "EFIS_INTEG"      # PWM output GP10
ANN_DIM = "EFIS_ANN_DIM"  # PWM output GP11


class Efis:
    def __init__(self, side):
        self.side = side
        self.ctrl = CONTROLLERS[side]
        self.sim = SIM[side]
        self.tag = f"EFIS {side}"

    def gid(self, name):
        return str(uuid.uuid5(NS, f"efis{self.side}:" + name))

    def button(self, name, pin, press, release=None):
        b = {"onPress": action(press)}
        if release:
            b["onRelease"] = action(release)
        b.update({"LongReleaseDelay": 350, "HoldDelay": 350, "RepeatDelay": 0})
        return {"button": b, "Device": {"Type": "Button", "Name": f"{ISR}:{pin}"},
                "GUID": self.gid(name), "Active": True, "Name": name,
                "Type": "InputConfigItem", "Controller": dict(self.ctrl)}

    def encoder(self, name, var):
        dec = action(f"(L:{var}) -- (>L:{var})")
        inc = action(f"(L:{var}) ++ (>L:{var})")
        return {"encoder": {"onLeft": dec, "onLeftFast": dec, "onRight": inc, "onRightFast": inc},
                "Device": {"Type": "Encoder", "Name": ENC},
                "GUID": self.gid(name), "Active": True, "Name": name,
                "Type": "InputConfigItem", "Controller": dict(self.ctrl)}

    def output(self, name, source, device, device_type, test, modifiers=None):
        item = {"Source": {"SimConnectValue": {"UUID": str(uuid.uuid5(NS, f"src:efis{self.side}:" + name)),
                                               "Value": source, "VarType": 2},
                           "Type": "SimConnectSource"},
                "TestValue": test, "Device": device, "DeviceType": device_type,
                "DeviceName": device["Name"], "GUID": self.gid(name), "Active": True,
                "Name": name, "Type": "OutputConfigItem", "Controller": dict(self.ctrl)}
        if modifiers:
            item["Modifiers"] = {"Items": modifiers}
        return item

    def custom(self, name, msg, source, test, modifiers=None):
        dev = {"Name": OLED, "CustomName": OLED, "MessageType": msg, "Value": "$",
               "Type": "CustomDevice"}
        return self.output(name, source, dev, "CustomDevice", test, modifiers)

    def tlc(self, name, pin, var):
        dev = {"Name": ANN, "Pin": f"Output {pin}", "Address": ANN, "Brightness": 255,
               "PWM": False, "Type": "ShiftRegister"}
        return self.output(name, f"(L:{var}) {LT_TEST} or", dev, "ShiftRegister", num(1))

    def pwm(self, name, device, source):
        dev = {"Name": device, "Pin": device, "Brightness": 255, "PwmMode": True, "Type": "Output"}
        # As the FCU (build_fcu.pwm): squared like Fenix, clamped to 1 so the
        # byte never wraps round to dim.
        return self.output(name, source, dev, "Output", num(1),
                           [transform("Round(Min($,1)*Min($,1)*255,0)")])

    def items(self):
        t, e = self.tag, self.sim
        out = []
        # --- Korry, 74HC165 pins 0-6; momentary, as V1 ------------------------
        korry = ["FD", "LS", "CSTR", "WPT", "VORD", "NDB", "ARPT"]
        for pin, var in enumerate(korry):
            out.append(self.button(f"{t} {var} button", pin,
                                   f"1 (>L:S_FCU_{e}_{var})", f"0 (>L:S_FCU_{e}_{var})"))
        # --- BARO push/pull, pins 7/8 -----------------------------------------
        out.append(self.button(f"{t} BARO push", 7, f"(L:S_FCU_{e}_BARO_STD) -- (>L:S_FCU_{e}_BARO_STD)"))
        out.append(self.button(f"{t} BARO pull", 8, f"(L:S_FCU_{e}_BARO_STD) ++ (>L:S_FCU_{e}_BARO_STD)"))
        # --- hPa/inHg ring, Hall sensor on pin 9: press = hPa, release = inHg --
        out.append(self.button(f"{t} BARO hPa/inHg ring", 9,
                               f"1 (>L:S_FCU_{e}_BARO_MODE)", f"0 (>L:S_FCU_{e}_BARO_MODE)"))
        # --- ADF/VOR levers, pins 10-13: a throw closed = ADF (0) or VOR (2),
        #     both open = OFF (1) --------------------------------------------------
        for n, adf, vor in ((1, 10, 11), (2, 12, 13)):
            var = f"S_FCU_{e}_NAV{n}"
            out.append(self.button(f"{t} ADF/VOR {n} on ADF", adf, f"0 (>L:{var})", f"1 (>L:{var})"))
            out.append(self.button(f"{t} ADF/VOR {n} on VOR", vor, f"2 (>L:{var})", f"1 (>L:{var})"))
        # --- MODE rotary, pins 16-20 (positions 6-7 past PLAN not used) -------
        for k, mode in enumerate(["LS", "VOR", "NAV", "ARC", "PLAN"]):
            out.append(self.button(f"{t} ND mode {mode}", 16 + k, f"{k} (>L:S_FCU_{e}_ND_MODE)"))
        # --- RANGE rotary, pins 24-29 ------------------------------------------
        for k, rng in enumerate([10, 20, 40, 80, 160, 320]):
            out.append(self.button(f"{t} ND range {rng}", 24 + k, f"{k} (>L:S_FCU_{e}_ND_ZOOM)"))
        # --- BARO encoder -------------------------------------------------------
        out.append(self.encoder(f"{t} BARO knob", f"E_FCU_{e}_BARO"))
        # --- Display (custom device SF_GSV2_EFIS); sources and modifiers V1's --
        out += [
            self.custom(f"{t} display baro select", 0, f"(L:S_FCU_{e}_BARO_MODE)", num(1)),
            self.custom(f"{t} display baro hPa", 1, f"(L:N_FCU_{e}_BARO_HPA)",
                        {"type": 2, "Float64": 0.0, "String": "1013"},
                        [transform("Round($,0)"),
                         {"Type": "Comparison", "Operand": "<", "Value": "1000",
                          "IfValue": "'0'+$", "ElseValue": "$", "Active": True}]),
            # The firmware prints this as is and draws the dot itself, so it
            # wants 4 digits, "2992". Accept the LVar in either scale (29.92
            # or 2992): V1 sent Round($,2) padded, which only fits one of them.
            self.custom(f"{t} display baro inHg", 2, f"(L:N_FCU_{e}_BARO_INCH)", num(29.92),
                        [transform("if($<100,Round($*100,0),Round($,0))")]),
            # QNH light off = STD (2), on = QNH (1); Fenix has no QFE
            self.custom(f"{t} display baro mode", 3, f"(L:I_FCU_{e}_QNH)", num(1),
                        [{"Type": "Comparison", "Operand": "=", "Value": "0",
                          "IfValue": "'2'", "ElseValue": "'1'", "Active": True}]),
            self.custom(f"{t} display brightness", 20, "(L:A_FCU_LIGHTING_TEXT)", num(1)),
            self.custom(f"{t} display power", 21, "(L:B_FCU_POWER)", num(1)),
            self.custom(f"{t} display light test", 22, "(L:S_OH_IN_LT_ANN_LT)", num(2)),
        ]
        # --- Annunciators, TLC5927 OUT0-6 ----------------------------------------
        for pin, var in enumerate(korry):
            out.append(self.tlc(f"{t} {var} annunciator", pin, f"I_FCU_{e}_{var}"))
        # --- Lighting: the same channels as the FCU ------------------------------
        out.append(self.pwm(f"{t} integral lighting", INTEG,
                            "(L:A_FCU_LIGHTING) (L:N_FCU_LIGHTING) 0 > *"))
        out.append(self.pwm(f"{t} annunciator dimmer", ANN_DIM, "(L:N_BRIGHTNESS_ANNUNCIATORS)"))
        return out


def main(path):
    backup = path.replace(".mfproj", f".backup-{date.today().isoformat()}.mfproj")
    if not os.path.exists(backup):  # keep the first copy of the day
        shutil.copy2(path, backup)
    with open(path, encoding="utf-8-sig") as f:
        proj = json.load(f)
    for side in ("L", "R"):
        efis = Efis(side)
        new = efis.items()
        mine = {i["GUID"] for i in new}
        cfg = profile(proj, efis.ctrl["Name"])
        cfg["ConfigItems"] = [i for i in cfg["ConfigItems"] if i.get("GUID") not in mine] + new
        print(f"{len(new)} {efis.tag} configs in profile '{cfg['Label']}'")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(proj, f, indent=2, ensure_ascii=False)
    print(f"written to {path}; backup {backup}")


if __name__ == "__main__":
    main(sys.argv[1])
