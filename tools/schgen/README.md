# schgen — first-draft schematics from a net description

`schgen.py` writes a KiCad 10 schematic from a Python description of the
circuit. Every pin gets a 5.08 mm wire ending in a net label, a GND symbol
or a no-connect flag, so connectivity is explicit and ERC can check it.

| Script | Output |
|---|---|
| `hub_circuit.py` | `Hub_Power/Hub_Power.kicad_sch` |
| `efis_circuit.py` | `EFIS_Left/EFIS_Left.kicad_sch` |
| `fcu_circuit.py` | `FCU/FCU.kicad_sch` |
| `pp_circuit.py` | `PushPull_Encoder/` (arg `encoder`) and `PushPull_Buttons/` (arg `buttons`) |
| `carrier_circuit.py` | `OLED_Carrier/OLED_Carrier.kicad_sch` |
| `carrier_circuit.py` (arg `single`) | `OLED_Carrier_1/OLED_Carrier_1.kicad_sch`, one glass for the EFIS |
| `efis_back_circuit.py` | `EFIS_Back_L/EFIS_Back_L.kicad_sch`; `EFIS_Back_R` is a copy (one board per EFIS, the same circuit) |
| `mk_cy7c65632.py` | `Hub_Power/CY7C65632.kicad_sym`, the hub chip's symbol (KiCad has none). Run before `hub_circuit.py` |

```
python hub_circuit.py  ../../Hub_Power/Hub_Power.kicad_sch ../../Hub_Power/TPS2115A.kicad_sym
python efis_circuit.py ../../EFIS_Left/EFIS_Left.kicad_sch ../../Libraries/GSV2.kicad_sym EFIS_Left
python fcu_circuit.py  ../../FCU/FCU.kicad_sch ../../Libraries/GSV2.kicad_sym
python efis_back_circuit.py ../../EFIS_Back_L/EFIS_Back_L.kicad_sch ../../Libraries/GSV2.kicad_sym
```

Run from this folder. **Regenerating overwrites the schematic**, including
any edit made in KiCad since. Once a board has been edited by hand, the
`.kicad_sch` is the source and these scripts are history.

After every run, check:
* the script's own output: `COINCIDE`, `ON WIRE` and `GND AT` lines mean a
  wire, label or GND symbol landed on another net;
* `kicad-cli sch erc`;
* the PDF, for overlapping text.
