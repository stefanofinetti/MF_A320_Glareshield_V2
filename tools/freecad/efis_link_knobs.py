"""Link the MODE and RANGE knobs into EFIS_L.FCStd and EFIS_R.FCStd (2026-12-16).

    "C:/Program Files/FreeCAD 26.3/bin/freecadcmd.exe" -c "exec(open('tools/freecad/efis_link_knobs.py').read())"

Run from the repository root with FreeCAD closed. Links "MODE_Knob" and "RANGE_Knob" ->
MODE_RANGE_KNOB.FCStd#ADIRS, base 0.5 in front of the face, pointer on the first position
(LS / 10, 180 deg: the knob is drawn with it at +Y, so turned 90). They go in the group that
holds BARO_Knob, if any. Rerunnable: links of those names are replaced. Colours and visibility
of everything else are kept; only the two new links get a view provider, visible.
"""
import os, re, shutil, sys, tempfile, zipfile
import FreeCAD as App
R = os.path.abspath(".")
D3 = os.path.join(R, "3D Files")
sys.path.insert(0, os.path.join(R, "tools", "freecad"))
import keep_gui, fix_visibility
V = App.Vector
KNOBS = (("MODE_Knob", 2.40, -5.90), ("RANGE_Knob", 51.95, -5.80))      # efis_panel.py MODE, RANGE

for side in ("L", "R"):
    out = os.path.join(D3, "EFIS_%s.FCStd" % side)
    xml, files = keep_gui.take(out)
    d = App.openDocument(out, True)
    k = App.openDocument(os.path.join(D3, "MODE_RANGE_KNOB.FCStd"), True)
    baro = d.getObject("BARO_Knob")
    grp = next((o for o in baro.InList if o.isDerivedFrom("App::DocumentObjectGroup") or o.TypeId == "App::Part"), None)
    for name, x, y in KNOBS:
        if d.getObject(name) is not None:
            d.removeObject(name)
        lk = d.addObject("App::Link", name)
        lk.LinkedObject = k.getObject("ADIRS")
        lk.Label = name
        lk.Placement = App.Placement(V(x if side == "L" else -x, y, 0.5), App.Rotation(V(0, 0, 1), 90))
        if grp is not None:
            grp.addObject(lk)
        lk.Visibility = True
    d.recompute()
    d.save()
    App.closeDocument(d.Name); App.closeDocument(k.Name)
    xml = xml.decode("utf-8")
    for name, _, _ in KNOBS:
        if '<ViewProvider name="%s"' % name not in xml:
            n = int(re.search(r'<ViewProviderData Count="(\d+)"', xml).group(1))
            xml = xml.replace('<ViewProviderData Count="%d"' % n, '<ViewProviderData Count="%d"' % (n + 1), 1)
            xml = xml.replace("</ViewProviderData>", fix_visibility.vp_block(name, True) + "    </ViewProviderData>", 1)
    print("EFIS_%s: in group %s, view providers %d" % (side, grp.Label if grp else None, keep_gui.put(out, (xml.encode("utf-8"), files))))
