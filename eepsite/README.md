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

### Isolated server test on a staging router

The production listener already occupies this port. Use a separate staging router for this trial. The checked-in Caddyfile binds only to loopback in the router’s network namespace. For a temporary test on the Docker host, set SITE to the absolute path of the generated files. Run this from the directory containing the Caddyfile with the existing local Caddy image and the router named i2p.

```sh
docker run --rm --name mainelan-i2p-trial --network container:i2p \
  --read-only --tmpfs /config --tmpfs /data \
  --cap-drop=ALL --cap-add=NET_BIND_SERVICE --security-opt=no-new-privileges \
  -v "$PWD/Caddyfile:/etc/caddy/Caddyfile:ro" -v "${SITE:?}:/srv:ro" caddy:latest
```

From another host shell, check the listener and page from inside the router’s network namespace.

```sh
pid=$(docker inspect -f '{{.State.Pid}}' i2p)
nsenter -t "$pid" -n ss -lnt | grep 18098
nsenter -t "$pid" -n curl -fsS http://127.0.0.1:18098/ | cmp - "$SITE/index.html"
```

Expect a single listener on 127.0.0.1 and no output from cmp. Confirm direct connections to port 18098 fail via the Docker bridge and LAN address. Stop the temporary server when finished. For a permanent installation, recreate the companion container whenever the router container is replaced so they continue sharing a network namespace. Keep the tunnel target on loopback and leave the web port unpublished.
