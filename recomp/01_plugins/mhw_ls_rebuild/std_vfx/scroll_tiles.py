"""Install the shared HUD into the isolated ordinary Long Sword build."""
from pathlib import Path
import shutil
import sys


def install(inputs: Path, common: Path, patch, frost=None):
    shared = Path(__file__).resolve().parents[2] / "rise_shared_wire"
    sys.path.insert(0, str(shared.parent))
    from rise_shared_wire.scroll_tiles import write_tiles
    src = (inputs / "ls_common/ls_scroll_hud_data.h").read_text(encoding="utf8")
    write_tiles(src, common / "std_scroll_tiles.h", frost)
    for name in ("hud_editor.inc", "hint_settings.inc", "scroll_hud.inc"):
        shutil.copy2(shared / name, common / name)
    style = (common / "style.c").read_text(encoding="utf8")
    start = style.index('#include "radial_editor.inc"')
    end = style.index('#ifdef RISE_LS_ITEMS\n#include "rise_item_runtime.inc"', start)
    patch("../../shared-items/style.c", [(style[start:end],
        '#include "hud_editor.inc"\n#include "hint_settings.inc"\n'
        '#include "book_menu.inc"\n#include "scroll_hud.inc"\n')])
