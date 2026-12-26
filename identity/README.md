# MaineLAN artwork

The pine, house and water in `website/static/mark.svg` are the reference for the text editions. Keep the artwork flush left in a fixed-width font. The website and I2P edition use the SVG.

Run `python3 identity/ansi.py` to regenerate `welcome.ans`, an ANSI version of the mark. It uses ANSI color, ASCII glyphs and CRLF line endings. It does not clear the terminal or move the cursor. Use the plain mark for callers without ANSI support.

`maine.txt` is the map of Maine from the NomadNet gateway, and the Gopher menu shows it. `banner.txt` sets the name beside the map for the Gemini home page. The BBS shows the map under About this BBS.

`lakehouse.txt` is a small house on a lake with a pine behind it. It goes on the About page and the plain version of the BBS login screen. Gopher, Gemini and the NomadNet gateway set it above the text, since their readers choose the line width. The BBS sets a color version to the right of the text. Each letter in `lakehouse-pixels.txt` is one of its pixels, and `bbs/pages.py` lists the colors.
