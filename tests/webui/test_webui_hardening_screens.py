"""RC1 hardening part 2 of the web GUI: screens, guides and documents
(change-a4efecdd; prompt-a4efecdd P1 to P9, P11 and P12; P10 is in
tests/engine/test_propagate_merge_blobs.py).

The screens and chat.js run under Node with the stub DOM of
test_webui_c2_remediation.py. The positions of P1 are measured in the
headless smoke; the test here checks the layout rules they follow from.
"""

from __future__ import annotations

import re

from webui_support import REPO

STATIC = REPO / "ai" / "webui" / "static"


# --- P1 (FR-01): the drawer lies in the message area, above the composer ---

def test_p1_the_drawer_is_placed_in_the_message_area():
    chat = (STATIC / "chat.js").read_text(encoding="utf-8")
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    assert "area.append(msgs);" in chat and "main.append(bar, notices, area, composer);" in chat
    assert re.search(r"createSettings\(\{\s*get, post, host: area,", chat)
    assert re.search(r"^\.carea\{position:relative;flex:1 1 auto;[^}]*min-height:0\}", css, re.M)
    assert re.search(r"^\.composer\{[^}]*flex:none\}", css, re.M)
    # an open drawer keeps a low stacked region as high as it and the composer need
    assert re.search(r"^body\.stack aside:not\(\.collapsed\):has\(\.cdrawer:not\(\[hidden\]\)\)\{min-height:min\(", css, re.M)
