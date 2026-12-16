"""Make a generated .FCStd open the way the user wants it (his rule, 2026-11-21): every
App::Part, every PartDesign Body and each Body's Tip visible, the links of an assembly
visible, every other feature and sketch hidden. Plain Python on the zip, no FreeCAD.

FreeCADCmd saves no GuiDocument.xml, so FreeCAD opens a new file with everything off;
and once he saves it that way, keep_gui.put() brought the "off" back on every run. This
writes the Visibility of each object into GuiDocument.xml (creating it when missing) and
changes nothing else: his colours and transparencies stay.

    python tools/freecad/fix_visibility.py "3D Files/Panel_*.FCStd" ...
"""
import glob, os, re, shutil, sys, tempfile, zipfile
import xml.etree.ElementTree as ET


def plan(doc_xml):
    """(show, hide): object names from Document.xml."""
    root = ET.fromstring(doc_xml)
    types = {o.get("name"): o.get("type") for o in root.find("Objects") if o.tag == "Object" and o.get("type")}
    show, hide = set(), set()
    data = root.find("ObjectData")
    tips = {}
    for o in data:
        if o.tag != "Object":
            continue
        name = o.get("name")
        props = o.find("Properties")
        if props is None:
            continue
        for p in props:
            if p.get("name") == "Tip" and types.get(name) == "PartDesign::Body":
                ln = p.find("Link")
                if ln is not None and ln.get("value"):
                    tips[name] = ln.get("value")
    for name, t in types.items():
        if t in ("App::Part", "PartDesign::Body", "App::Link"):
            show.add(name)
        elif t.startswith(("App::Origin", "App::Line", "App::Plane", "App::Point")):
            continue                                   # FreeCAD keeps these hidden itself
        else:
            hide.add(name)
    for body, tip in tips.items():
        show.add(tip); hide.discard(tip)
    return show, hide


VIS = re.compile(r'(<Property name="Visibility" type="App::PropertyBool"[^>]*>\s*<Bool value=")(true|false)(")')


def vp_block(name, on):
    return ('        <ViewProvider name="%s" expanded="0">\n'
            '            <Properties Count="1" TransientCount="0">\n'
            '                <Property name="Visibility" type="App::PropertyBool" status="1">\n'
            '                    <Bool value="%s"/>\n'
            '                </Property>\n'
            '            </Properties>\n'
            '        </ViewProvider>\n') % (name, "true" if on else "false")


def fix(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        doc = z.read("Document.xml")
        gui = z.read("GuiDocument.xml").decode("utf-8") if "GuiDocument.xml" in names else None
    show, hide = plan(doc)
    if gui is None:
        gui = ("<?xml version='1.0' encoding='utf-8'?>\n<Document SchemaVersion=\"1\">\n"
               "    <ViewProviderData Count=\"0\">\n    </ViewProviderData>\n"
               "    <Camera settings=\"\"/>\n</Document>\n")
    if "<Camera" not in gui:          # FreeCAD reads a Camera element after the view providers
        gui = gui.replace("</Document>", '    <Camera settings=""/>\n</Document>', 1)
    added = changed = 0
    for name in sorted(show | hide):
        on = name in show
        m = re.search(r'<ViewProvider name="%s"[ >].*?</ViewProvider>\n?' % re.escape(name), gui, re.S)
        if m:
            vp = m.group(0)
            if VIS.search(vp):
                new = VIS.sub(lambda q: q.group(1) + ("true" if on else "false") + q.group(3), vp)
            else:                                  # a view provider without Visibility: add it
                new = re.sub(r'(<Properties Count=")(\d+)(")', lambda q: q.group(1) + str(int(q.group(2)) + 1) + q.group(3), vp, 1)
                new = new.replace("</Properties>", '    <Property name="Visibility" type="App::PropertyBool" status="1">\n'
                                  '                    <Bool value="%s"/>\n                </Property>\n            </Properties>'
                                  % ("true" if on else "false"), 1)
            if new != vp:
                gui = gui.replace(vp, new, 1); changed += 1
        else:
            cnt = re.search(r'<ViewProviderData Count="(\d+)">', gui)
            gui = gui.replace(cnt.group(0), '<ViewProviderData Count="%d">' % (int(cnt.group(1)) + 1), 1)
            gui = gui.replace("    </ViewProviderData>", vp_block(name, on) + "    </ViewProviderData>", 1)
            added += 1
    fd, tmp = tempfile.mkstemp(suffix=".FCStd", dir=os.path.dirname(path))
    os.close(fd)
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        wrote = False
        for item in src.infolist():
            if item.filename == "GuiDocument.xml":
                dst.writestr(item, gui.encode("utf-8")); wrote = True
            else:
                dst.writestr(item, src.read(item.filename))
        if not wrote:
            dst.writestr("GuiDocument.xml", gui.encode("utf-8"))
    shutil.move(tmp, path)
    return len(show), len(hide), changed, added


def check(path):
    """Visibility of every Part / Body / Tip as FreeCAD will read it: (name, on) pairs."""
    with zipfile.ZipFile(path) as z:
        doc = z.read("Document.xml"); gui = z.read("GuiDocument.xml").decode("utf-8")
    show, hide = plan(doc)
    bad = []
    for name in show | hide:
        m = re.search(r'<ViewProvider name="%s"[ >].*?</ViewProvider>' % re.escape(name), gui, re.S)
        v = VIS.search(m.group(0)).group(2) == "true" if m and VIS.search(m.group(0)) else None
        if v != (name in show):
            bad.append(name)
    return bad


if __name__ == "__main__":
    files = [f for a in sys.argv[1:] for f in sorted(glob.glob(a))]
    for f in files:
        s, h, c, a = fix(f)
        print("%-28s shown %3d hidden %3d  changed %3d added %3d  bad after: %s" % (os.path.basename(f), s, h, c, a, check(f) or "none"))
