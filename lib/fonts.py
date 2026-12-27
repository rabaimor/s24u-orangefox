"""Your own font in OrangeFox's menu, beside its seven, and the one it starts with.

The build may run no Python, so everything is made beforehand: a folder that
lies over the recovery's own, copied in by device/own-font.sh. Without a FONT it
holds OrangeFox's own files, so an earlier font of yours goes again.

A font shows as <key>-Regular.ttf and <key>-Medium.ttf, or as <key>.ttf when it
has one weight; so OrangeFox's own script, which writes your choice, finds it."""
import collections
import os
import re
import shutil
import struct

from common import Stop, once, read, write

THEME = "bootable/recovery/gui/theme"
MENU, LIST, START = "pages/customization.xml", "resources/images.xml", "themes/font.xml"
Font = collections.namedtuple("Font", "file name weight italic colour fixed")


def look(path):
    """What a font file says about itself"""
    b = read(path)
    try:
        if b[:4] not in (b"\0\1\0\0", b"OTTO", b"true"):
            raise ValueError("not a TrueType or OpenType font")
        t = {}
        for i in range(struct.unpack_from(">H", b, 4)[0]):
            tag, _, at, size = struct.unpack_from(">4sIII", b, 12 + 16 * i)
            t[tag] = b[at:at + size]
        names, (_, count, texts) = {}, struct.unpack_from(">HHH", t[b"name"], 0)
        for i in range(count):
            platform, _, _, kind, size, at = struct.unpack_from(">6H", t[b"name"], 6 + 12 * i)
            names.setdefault(kind, t[b"name"][texts + at:texts + at + size].decode("latin-1" if platform == 1 else "utf-16-be"))
        os2 = t[b"OS/2"]
        return Font(path, names.get(16) or names[1], struct.unpack_from(">H", os2, 4)[0], bool(struct.unpack_from(">H", os2, 62)[0] & 1),
                    any(x in t for x in (b"CBDT", b"COLR", b"sbix")), bool(struct.unpack_from(">I", t[b"post"], 12)[0]))
    except (struct.error, KeyError, ValueError, UnicodeDecodeError) as e:
        raise Stop(f"{path}: no font this can read: {e!r}") from e


def pick(folder):
    """The regular and the medium weight; the second is None when there is one alone."""
    names = sorted(n for n in os.listdir(folder) if n.lower().endswith(".ttf")) if os.path.isdir(folder) else []
    fonts = [f for f in (look(os.path.join(folder, n)) for n in names) if not f.italic and not f.colour]
    if not fonts:
        raise Stop(f"FONT={folder}: no upright .ttf in there")
    regular = min(fonts, key=lambda f: abs(f.weight - 400))
    rest = [f for f in fonts if f.weight != regular.weight]
    return regular, min(rest, key=lambda f: (abs(f.weight - 500), -f.weight)) if rest else None


def overlay(cfg, source, folder):
    """Makes the folder. Returns what the checks need: path in the ramdisk -> content"""
    theme = os.path.join(source, THEME, "portrait_hdpi")
    text = {n: read(os.path.join(theme, n)).decode() for n in (MENU, LIST, START)}
    out = {}
    if cfg["FONT"]:
        regular, medium = pick(cfg["FONT"])
        name = cfg["FONT_NAME"] or regular.name
        key = re.sub(r"[^A-Za-z0-9]", "", name)
        if not key or not re.fullmatch(r"[A-Za-z0-9 ._-]+", name):
            raise Stop(f"FONT_NAME: letters, digits, spaces, . - and _ alone, not {name!r}")
        if any(n.split(".")[0].split("-")[0].lower() == key.lower() for n in os.listdir(os.path.join(source, THEME, "common/fonts"))):
            raise Stop(f"FONT_NAME: OrangeFox has a {name} already")
        reg, med = (key + "-Regular.ttf", key + "-Medium.ttf") if medium else (key + ".ttf",) * 2
        out[reg] = read(regular.file)
        if medium:
            out[med] = read(medium.file)
        text = _name(text, name, key, reg, med, regular.fixed)
        print(f"   {name}: {os.path.basename(regular.file)}" + (f" and {os.path.basename(medium.file)}" if medium else ", one weight")
              + (", for the terminal too" if regular.fixed else ""))
    else:
        print("   OrangeFox's own fonts")
    out = {"twres/fonts/" + n: b for n, b in out.items()} | {"twres/" + n: t.encode() for n, t in text.items()}
    shutil.rmtree(folder, ignore_errors=True)
    for n, b in out.items():
        write(os.path.join(folder, n), b)
    # What is OrangeFox's own; every other font in the ramdisk is an earlier one of yours.
    own = sorted(n for d in ("common", "extra-languages") for n in os.listdir(os.path.join(source, THEME, d, "fonts")))
    write(os.path.join(folder, "fonts.txt"), "\n".join(own) + "\n")
    return out


def _name(text, name, key, reg, med, fixed):
    # The list: a line that opens it, and the terminal's font when yours is of one width.
    line = '<font name="font7" filename="InterDisplay-Regular.ttf" size="42"/>'
    text[LIST] = once(text[LIST], line, line + f'\n\t\t<font name="font8" filename="{reg}" size="42"/>', LIST)
    if fixed:
        text[LIST] = once(text[LIST], '<font name="fixed" filename="FiraCode-Regular.ttf"', f'<font name="fixed" filename="{reg}"', LIST)

    # The menu: one more line under the seventh, for the first font and for the second.
    menu, n = re.subn(r'([ \t]*)<listbox>(?:(?!</listbox>).)*resource="font7"(?:(?!</listbox>).)*</listbox>\n',
                      lambda m: m.group(0) + "\t\t\t\n" + once(once(once(m.group(0), "%row5_1_y%", "%row5_2a_y%", MENU), '"font7"', '"font8"', MENU),
                                                              '<listitem name="Inter Display">InterDisplay</listitem>',
                                                              f'<listitem name="{name}">{key}</listitem>', MENU), text[MENU], flags=re.S)
    if n != 2:
        raise Stop(f"{MENU}: OrangeFox changed its font menu, {n} places instead of 2")
    # A choice equal to the start's is not written down but erased: with your font at the start, that means yours.
    menu = once(menu, "'%theme_font_tmp%' = 'Roboto'", f"'%theme_font_tmp%' = '{key}'", MENU)
    text[MENU] = once(menu, "'%theme_sec_font_tmp%' = 'GoogleSans'", f"'%theme_sec_font_tmp%' = '{key}'", MENU)

    # What the recovery starts with.
    t = text[START]
    if not re.search(r'"Roboto-Regular\.ttf"', t) or not re.search(r'"GoogleSans-Medium\.ttf"', t):
        raise Stop(f"{START}: OrangeFox changed the fonts it starts with")
    t = re.sub(r'"(?:Roboto|GoogleSans)-Regular\.ttf"', f'"{reg}"', t)
    t = re.sub(r'"(?:Roboto|GoogleSans)-Medium\.ttf"', f'"{med}"', t)
    t = once(t, '<variable name="theme_font" value="InterDisplay"/>', f'<variable name="theme_font" value="{key}"/>', START)
    t = once(t, '<variable name="theme_sec_font" value="InterDisplay"/>', f'<variable name="theme_sec_font" value="{key}"/>', START)
    text[START] = once(t, '<variable name="theme_font_weight" value="2"/>', '<variable name="theme_font_weight" value="0"/>', START)
    return text
