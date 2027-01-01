---
title: I2P & eepsites
linkTitle: I2P
weight: 2
kicker: What it is and how to join
status: A private network inside the Internet
description: What I2P is, what it hides, and how to open MaineLAN’s eepsite.
---
[I2P](https://i2p.net/en/), the Invisible Internet Project, is a private network that runs over your ordinary Internet connection. People use it to publish and read websites without showing each other where they are. A website inside I2P is called an eepsite.

MaineLAN’s eepsite has our guides and bulletins, plus a directory of other eepsites to visit.

## How it works

You run a free program called an I2P router. It’s software on your computer, separate from the router that runs your WiFi.

Your I2P router sends your traffic through several other people’s routers, wrapped in layers of encryption. Each one can remove only its own layer, which tells it where to send the traffic next. An eepsite doesn’t learn your IP address, and you don’t learn the eepsite’s.

Your router also passes along encrypted traffic for other people. You can set how much bandwidth it shares.

## What it doesn’t do

- I2P is for sites and services inside I2P. It isn’t set up for browsing the regular Web anonymously.
- It doesn’t hide that you run it. Other I2P routers can see your IP address.
- It can’t protect details you give away yourself, such as your name in a post.
- Pages load more slowly than on the Web, because of the extra stops.

The project’s [questions and answers](https://i2p.net/en/docs/overview/faq) cover its limits in more depth.

## Set up I2P

1. Choose an [I2P installation for your device](https://i2p.net/en/downloads/) and start the router.
2. On a desktop using the Java I2P router, open the [local router console](http://127.0.0.1:7657/). Allow time for the router to find peers and build tunnels.
3. Use the browser profile supplied by your installation or follow the [browser setup guide](https://i2p.net/en/docs/guides/browser-config/). Then open MaineLAN with the address below. Pages may be slow to open when the router has just started.

## Open MaineLAN on I2P

Copy this whole address into a browser configured for I2P. You can use it without an address book entry.

```
http://uujrwqrq2dm4lqzsqtcjrjmrmvlohnu7tntenhum5vwsywo4xrxa.b32.i2p/
```

Bookmark the page once it loads. Choose **Directory** to browse listings or **Help** to learn how to save a short name. We keep the listings inside I2P.

## When a name won’t open

Your I2P address book connects friendly names to destinations. If a name is missing, try the site operator’s longer `.b32.i2p` address. If that works, check your address book before changing your router settings.
