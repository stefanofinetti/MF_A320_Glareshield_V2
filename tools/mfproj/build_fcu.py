"""Write the FCU V2 configs into a MobiFlight project (.mfproj, JSON).

    python tools/mfproj/build_fcu.py C:/Users/sfine/Documents/SF_Cockpit_V2.mfproj

Every config this script owns has a GUID derived from its name, so a second
run replaces them instead of adding copies; configs of other boards are left
alone. Close the project in the Connector before running it, or the Connector
saves its own copy over it.

The Fenix variables, the push/pull and Korry commands and the display
modifiers are V1's (rmp_v5.mfproj, board SN-C89-364), which worked in the sim.
What changed for V2:
  * inputs come from the 74HC165 chain (`InputShifter:n`, pins as in
    docs/mobiflight_config.md);
  * annunciators are TLC5927 outputs (output shift register) and light on
    ANN LT TEST as well;
  * the custom device has its own message IDs (Firmware/README.md);
  * two PWM channels: integral lighting and annunciator dimmer.
The device names below must match the ones given to the devices on the board
in the Connector (docs/mobiflight_config.md, "Devices to add").
"""
import json
import os
import shutil
import sys
import uuid
from datetime import date

CONTROLLER = {"Name": "SF GSV2 FCU", "Serial": "SN-50552078B0DE549C"}
NS = uuid.UUID("6f1d3c55-2b0e-4c1a-9a57-5f2c0e8e0f01")

# Device names on the board
ISR = "InputShifter"
ENC = {"SPD": "FCU_SPD_ENC", "HDG": "FCU_HDG_ENC", "ALT": "FCU_ALT_ENC", "VS": "FCU_VSPD_ENC"}
ANN = "FCU_ANN"          # output shift register, TLC5927, 2 modules
OLED = "SF GSV2 FCU"     # custom device SF_GSV2_FCU, keeps the default name the Connector gives it
INTEG = "FCU_INTEG"      # PWM output GP26
ANN_DIM = "FCU_ANN_DIM"  # PWM output GP27

LT_TEST = "(L:S_OH_IN_LT_ANN_LT) 2 =="


def gid(name):
    return str(uuid.uuid5(NS, "fcu:" + name))


def action(cmd):
    return {"Command": cmd, "PresetId": str(uuid.uuid5(NS, "preset:" + cmd)),
            "Type": "MSFS2020CustomInputAction"}


def button(name, pin, press, release=None):
    b = {"onPress": action(press)}
    if release:
        b["onRelease"] = action(release)
    b.update({"LongReleaseDelay": 350, "HoldDelay": 350, "RepeatDelay": 0})
    return {"button": b, "Device": {"Type": "Button", "Name": f"{ISR}:{pin}"},
            "GUID": gid(name), "Active": True, "Name": name,
            "Type": "InputConfigItem", "Controller": dict(CONTROLLER)}


def encoder(name, device, var):
    dec = action(f"(L:{var}) -- (>L:{var})")
    inc = action(f"(L:{var}) ++ (>L:{var})")
    return {"encoder": {"onLeft": dec, "onLeftFast": dec, "onRight": inc, "onRightFast": inc},
            "Device": {"Type": "Encoder", "Name": device},
            "GUID": gid(name), "Active": True, "Name": name,
            "Type": "InputConfigItem", "Controller": dict(CONTROLLER)}


def output(name, source, device, device_type, test, modifiers=None):
    item = {"Source": {"SimConnectValue": {"UUID": str(uuid.uuid5(NS, "src:" + name)),
                                           "Value": source, "VarType": 2},
                       "Type": "SimConnectSource"},
            "TestValue": test, "Device": device, "DeviceType": device_type,
            "DeviceName": device["Name"], "GUID": gid(name), "Active": True,
            "Name": name, "Type": "OutputConfigItem", "Controller": dict(CONTROLLER)}
    if modifiers:
        item["Modifiers"] = {"Items": modifiers}
    return item


def num(v):
    return {"type": 1, "Float64": float(v)}


def custom(name, msg, source, test, modifiers=None):
    dev = {"Name": OLED, "CustomName": OLED, "MessageType": msg, "Value": "$",
           "Type": "CustomDevice"}
    return output(name, source, dev, "CustomDevice", test, modifiers)


def tlc(name, pin, var):
    dev = {"Name": ANN, "Pin": f"Output {pin}", "Address": ANN, "Brightness": 255,
           "PWM": False, "Type": "ShiftRegister"}
    return output(name, f"(L:{var}) {LT_TEST} or", dev, "ShiftRegister", num(1))


def pwm(name, device, source):
    dev = {"Name": device, "Pin": device, "Brightness": 255, "PwmMode": True, "Type": "Output"}
    # Fenix squares the lit level (docs/architecture.md, lighting channels).
    # Clamp to 1 first: the PWM value is a byte, and anything above 255 wraps
    # round to dim (seen 2026-12-08: N_FCU_LIGHTING passes 1 at half travel).
    return output(name, source, dev, "Output", num(1),
                  [{"Type": "Transformation", "Expression": "Round(Min($,1)*Min($,1)*255,0)", "Active": True}])


def transform(expr):
    return {"Type": "Transformation", "Expression": expr, "Active": True}


def items():
    out = []
    # --- Inputs: 74HC165 chain, pins as docs/mobiflight_config.md -------------
    toggles = [(0, "LOC"), (1, "AP1"), (2, "AP2"), (3, "ATHR"), (4, "EXPED"), (5, "APPR"),
               (6, "SPD_MACH"), (7, "HDGVS_TRKFPA"), (8, "METRIC_ALT")]
    for pin, var in toggles:
        cmd = f"(L:S_FCU_{var}) ++ (>L:S_FCU_{var})"
        out.append(button(f"FCU {var} button", pin, cmd, cmd))
    pushpull = [(9, 10, "SPD", "SPEED"), (11, 12, "HDG", "HEADING"),
                (13, 14, "ALT", "ALTITUDE"), (15, 16, "VS", "VERTICAL_SPEED")]
    for push, pull, label, var in pushpull:
        out.append(button(f"FCU {label} push", push, f"(L:S_FCU_{var}) -- (>L:S_FCU_{var})"))
        out.append(button(f"FCU {label} pull", pull, f"(L:S_FCU_{var}) ++ (>L:S_FCU_{var})"))
    # Hall sensor: press = ring on 100, release = 1000
    out.append(button("FCU ALT 100/1000 ring", 17,
                      "0 (>L:S_FCU_ALTITUDE_SCALE)", "1 (>L:S_FCU_ALTITUDE_SCALE)"))
    # --- Encoders ---------------------------------------------------------------
    for label, var in [("SPD", "SPEED"), ("HDG", "HEADING"), ("ALT", "ALTITUDE"), ("VS", "VS")]:
        out.append(encoder(f"FCU {label} knob", ENC[label], f"E_FCU_{var}"))
    # --- Displays (custom device, V2 message IDs) -------------------------------
    out += [
        custom("FCU display SPD value", 0, "(L:N_FCU_SPEED)", num(250),
               [transform("Round($,2)"),
                {"Type": "Padding", "Character": "0", "Length": 3, "Direction": "Left",
                 "Active": True}]),
        custom("FCU display SPD managed", 1, "(L:I_FCU_SPEED_MANAGED)", num(0)),
        custom("FCU display SPD/MACH", 2, "(L:B_FCU_SPEED_MACH)", num(0)),
        custom("FCU display HDG value", 3, "(L:N_FCU_HEADING)", {"type": 2, "Float64": 0.0, "String": "145"}),
        custom("FCU display HDG managed", 4, "(L:I_FCU_HEADING_MANAGED)", num(0)),
        custom("FCU display TRK mode", 5, "(L:B_FCU_TRACK_FPA_MODE)", num(0)),
        custom("FCU display ALT value", 6, "(L:N_FCU_ALTITUDE)", num(15000)),
        custom("FCU display ALT managed", 7, "(L:I_FCU_ALTITUDE_MANAGED)", num(1)),
        custom("FCU display VS value", 8, "(L:N_FCU_VS)", num(1500)),
        custom("FCU display FPA value", 9, "(L:N_FCU_VS)", num(1), [transform("Round($,2)")]),
        custom("FCU display VS dashed", 10, "(L:B_FCU_VERTICALSPEED_DASHED)", num(0)),
        custom("FCU display brightness", 20, "(L:A_FCU_LIGHTING_TEXT)", num(1)),
        custom("FCU display power", 21, "(L:B_FCU_POWER)", num(1)),
        custom("FCU display light test", 22, "(L:S_OH_IN_LT_ANN_LT)", num(2)),
    ]
    # --- Annunciators, TLC5927 OUT0-5 -------------------------------------------
    for pin, var in enumerate(["LOC", "AP1", "AP2", "ATHR", "EXPED", "APPR"]):
        out.append(tlc(f"FCU {var} annunciator", pin, f"I_FCU_{var}"))
    # --- Lighting ---------------------------------------------------------------
    # The knob (A_, 0..1 over the whole travel) gated by the lit flag (N_ > 0,
    # so it is dark when the aircraft is unpowered). N_ itself runs past 1
    # and reaches it at half travel, so it cannot be the level.
    out.append(pwm("FCU integral lighting", INTEG,
                   "(L:A_FCU_LIGHTING) (L:N_FCU_LIGHTING) 0 > *"))
    out.append(pwm("FCU annunciator dimmer", ANN_DIM, "(L:N_BRIGHTNESS_ANNUNCIATORS)"))
    return out


PROFILE = "SF GSV2 FCU"


def profile(proj, label):
    """The project's profile with this label: one entry of ConfigFiles, each
    with its own inputs and outputs, all run by one RUN (Connector 11.4).
    Other profiles (the EFIS) are left untouched."""
    for cfg in proj["ConfigFiles"]:
        if cfg.get("Label") == label:
            return cfg
    cfg = {"Label": label, "ReferenceOnly": False, "EmbedContent": True, "ConfigItems": []}
    proj["ConfigFiles"].append(cfg)
    return cfg


def main(path):
    backup = path.replace(".mfproj", f".backup-{date.today().isoformat()}.mfproj")
    if not os.path.exists(backup):  # keep the first copy of the day
        shutil.copy2(path, backup)
    with open(path, encoding="utf-8-sig") as f:
        proj = json.load(f)
    new = items()
    mine = {i["GUID"] for i in new}
    cfg = profile(proj, PROFILE)
    cfg["ConfigItems"] = [i for i in cfg["ConfigItems"] if i.get("GUID") not in mine] + new
    with open(path, "w", encoding="utf-8") as f:
        json.dump(proj, f, indent=2, ensure_ascii=False)
    print(f"{len(new)} FCU configs written to {path}; backup {backup}")


if __name__ == "__main__":
    main(sys.argv[1])
