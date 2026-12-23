# MaineLAN artwork

The pine, house and water in `website/static/mark.svg` are the reference for the text editions. Keep the artwork flush left in a fixed-width font. The ASCII mark is shared by Gopher and the NomadNet gateway. The Gemini capsule uses the Unicode mark in a preformatted block with a text description.

Run `python3 identity/ansi.py` to regenerate `welcome.ans`, an ANSI version of the mark. It uses ANSI color, ASCII glyphs and CRLF line endings. It does not clear the terminal or move the cursor. Use the plain mark for callers without ANSI support.

`maine.txt` is the map of Maine from the NomadNet gateway. The BBS welcome screen uses it for now.
