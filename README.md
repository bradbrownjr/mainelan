# MaineLAN

**Connecting communities with the independent Web.**

Our first online communities were dial-up bulletin boards, including The Dog House BBS in the late 1990s. I2P was our first decentralized network. Today MaineLAN helps people find one another across independent networks.

## What we're building

- **[mainelan.net](https://mainelan.net)** offers connection guides and [service status](https://mainelan.net/status/).
- **MaineLAN Gateway** connects Reticulum clients to NomadNet pages and message boards.
- **MaineLAN BBS** will use Synchronet for discussions, file libraries, chat, and door games. A web forum and traditional terminal access will give people different ways to join the same conversations.
- **The [MaineLAN eepsite](eepsite/)** is live. [Open it with an I2P browser](https://mainelan.net/i2p/). See the [desktop](previews/eep1440.jpg) and [mobile](previews/eep390.jpg) designs.
- The [Gemini edition](gemini/) is live at `gemini://gemini.mainelan.net/` with public guides and bulletins.
- The [Gopher edition](gopher/) is live at `gopher://gopher.mainelan.net/`. In NomadNet, choose **GOPHER** and then **MaineLAN**.

## Community bulletin

Read the [latest bulletin](https://mainelan.net/bulletins/) or subscribe with [RSS](https://mainelan.net/bulletins/index.xml) or [Atom](https://mainelan.net/bulletins/atom.xml). Use the [combined publishing workflow](docs/operations.md#combined-publishing) to publish one Markdown story to all five editions. Our [artwork](identity/) includes a welcome screen for the future BBS.

## Preview the website

The [Hugo site](website/) uses the Lakeside Maine design. See the [desktop](previews/home1440.jpg) and [mobile](previews/home390.jpg) previews, [earlier design studies](concepts/), or [project plan](PLAN.md).

With Hugo installed (tested with 0.131.0), run these commands from the repository root.

```sh
cd website
hugo server --bind 127.0.0.1 --port 1313 --disableLiveReload
```

Open [the local preview](http://127.0.0.1:1313/). When working remotely, forward port 1313 over SSH to the development machine. Stop the preview before building in the same output directory.

Edit pages in `website/content/`. From `website/`, run `hugo --panicOnWarning` to build the static site into `public/`. Use a fresh output directory for release and publish only the generated site. The preview does not update DNS or Caddy.

The site serves local copies of two US public-domain works. The [Naples Village and Long Lake postcard](https://commons.wikimedia.org/wiki/File:Naples_Village_%26_Long_Lake,_Naples,_ME.jpg) is an unchanged scan from around 1920 by an unknown artist. The [1888 view of Bridgton](https://commons.wikimedia.org/wiki/File:BridgtonMaineBirdsEye1888.jpg) by Lucien P. Burleigh is resized for the Web.

## Where discovery happens

The public website will explain how to join each network and reach MaineLAN's directory there. Individual NomadNet pages stay in the NomadNet directory. Eepsite listings stay on I2P. This also applies to search indexes, feeds, and other public editions of the site.

We welcome improvements to the guides. Please use fictional examples in submissions and leave destination lists, private addresses, identities, and connection logs out of public issues and pull requests.

## Operations

See the [operations guide](docs/operations.md) for deployment, rollback, monitoring, DNS and certificate checks.
