# MaineLAN on I2P

This edition shares the Lakeside artwork and CSS. It has its own navigation, directory and help page. No scripts, external fonts, remote images or automated checks are included. The public Hugo deployment only archives `website/`.

## Private preview

From the repository root, use Python 3.11 or later.

```sh
work=$(mktemp -d)
python3 eepsite/build.py "$work/site"
python3 -m http.server 1314 --bind 127.0.0.1 --directory "$work/site"
```

Open [the preview](http://127.0.0.1:1314/). The default directory is empty. Use only the empty version for public screenshots. Keep the input and generated edition outside Git and the public web root.

## Adding a listing

With the operator’s agreement, store a JSON array in a private file. Each entry has three nonempty strings named `name`, `host` and `description`. Use a bare I2P hostname without a scheme, port or path. Check ownership and the address manually before adding an entry. The builder checks syntax only and makes no network requests.

```sh
python3 eepsite/build.py "$work/review" --directory "$HOME/.config/mainelan/eepsites.json"
```

Review changes using a browser configured for I2P. Serve only the generated directory. Do not copy raw inputs, router files or keys into it. A private build location does not restrict who can read the content once published over I2P.

## Before launch

Use a dedicated web listener reachable only by the I2P router. Preserve the existing tunnel key. Verify isolation from LAN and Internet HTTP listeners. Check the homepage, artwork, directory, and help page from an independent I2P client using the Base32 address. Only then add MaineLAN’s own address to the public connection guide. Keep listings and any future address book subscription inside I2P.
