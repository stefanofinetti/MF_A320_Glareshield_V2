"""Keep the GUI settings (colours, materials, transparency, visibility) of an .FCStd that a
script rewrites.

FreeCADCmd has no GUI, so a document it saves has no GuiDocument.xml and FreeCAD opens it
with default colours. A generator calls take() before it overwrites the file and put()
after saving: the old GuiDocument.xml and the files it points to (ShapeAppearance,
DiffuseColor, ...) go back into the new file. View providers are matched by object Name,
which the generators keep stable; new objects get FreeCAD's defaults.
"""
import os
import re
import shutil
import tempfile
import zipfile


def take(path):
    """The GUI part of an existing .FCStd, or None if it has none."""
    if not os.path.exists(path):
        return None
    with zipfile.ZipFile(path) as z:
        if "GuiDocument.xml" not in z.namelist():
            return None
        xml = z.read("GuiDocument.xml")
        # FreeCAD reads these files in the order GuiDocument.xml names them, from a stream:
        # any other order and it skips them (colours lost, while inline values survive)
        order = list(dict.fromkeys(n.decode() for n in re.findall(rb'file="([^"]+)"', xml)))
        files = {n: z.read(n) for n in order if n in z.namelist()}
        thumb = "thumbnails/Thumbnail.png"
        if thumb in z.namelist():
            files = {thumb: z.read(thumb), **files}
    return xml, files


def put(path, gui):
    """Write `gui` (from take) into the .FCStd at `path`, replacing any GUI part it has."""
    if not gui:
        return 0
    xml, files = gui
    fd, tmp = tempfile.mkstemp(suffix=".FCStd", dir=os.path.dirname(path))
    os.close(fd)
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        # the layout of a GUI save: the document's files, GuiDocument.xml, the thumbnail,
        # then the GUI files in the order GuiDocument.xml names them
        for item in src.infolist():
            if item.filename != "GuiDocument.xml" and item.filename not in files:
                dst.writestr(item, src.read(item.filename))
        dst.writestr("GuiDocument.xml", xml)
        for n, data in files.items():       # dicts keep insertion order: thumbnail, then as named
            dst.writestr(n, data)
    shutil.move(tmp, path)
    return len(re.findall(rb"<ViewProvider ", xml))


def take_links(path):
    """The App::Link objects of an existing .FCStd that point into other files, as
    (name, label, file, object, placement) with placement (x, y, z, q0, q1, q2, q3).
    A generator that rebuilds the file from scratch calls this first and put_links()
    on the new document, so links the user added (a PCB, the spacers) survive."""
    if not os.path.exists(path):
        return []
    with zipfile.ZipFile(path) as z:
        xml = z.read("Document.xml").decode("utf-8")
    names = re.findall(r'<Object type="App::Link" name="([^"]+)"', xml)
    out = []
    for n in names:
        m = re.search(r'<Object name="%s"[^>]*>(.*?)</Object>' % re.escape(n), xml, re.S)
        if not m:
            continue
        body = m.group(1)
        x = re.search(r'<XLink file="([^"]+)"[^>]*name="([^"]+)"', body)
        if not x:
            continue
        lab = re.search(r'name="Label"[^>]*>\s*<String value="([^"]*)"', body)
        p = re.search(r'name="Placement"[^>]*>\s*<PropertyPlacement ([^/]*)/>', body)
        v = dict(re.findall(r'(\w+)="([^"]*)"', p.group(1))) if p else {}
        pl = tuple(float(v.get(k, d)) for k, d in (("Px", 0), ("Py", 0), ("Pz", 0), ("Q0", 0), ("Q1", 0), ("Q2", 0), ("Q3", 1)))
        out.append((n, lab.group(1) if lab else n, x.group(1), x.group(2), pl))
    return out


def put_links(doc, links, folder):
    """Recreate links from take_links() in `doc`; linked files are opened from `folder`."""
    import FreeCAD as App
    made = 0
    for name, label, f, obj, pl in links:
        p = os.path.join(folder, f)
        if not os.path.exists(p):
            print("  link %s: %s not found, dropped" % (name, f))
            continue
        src = next((d for d in App.listDocuments().values() if os.path.normcase(os.path.abspath(d.FileName)) == os.path.normcase(os.path.abspath(p))), None) \
            or App.openDocument(p)
        target = src.getObject(obj)
        if target is None:
            print("  link %s: no %s in %s, dropped" % (name, obj, f))
            continue
        old = doc.getObject(name)
        if old is not None:
            doc.removeObject(name)
        lk = doc.addObject("App::Link", name)
        lk.LinkedObject = target
        lk.Label = label
        lk.Placement = App.Placement(App.Vector(*pl[:3]), App.Rotation(*pl[3:]))
        made += 1
    return made
