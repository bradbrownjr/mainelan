---
title: Reticulum & NomadNet
linkTitle: Connect
weight: 1
kicker: Connection guide
status: Start here
description: Connect to MaineLAN over Reticulum and open the community directory in NomadNet or MeshChat.
---
Reticulum carries messages and pages between devices. MaineLAN Gateway gives your device a route into that network. To read pages, use [NomadNet](https://github.com/markqvist/NomadNet) or [MeshChat](https://github.com/liamcottle/reticulum-meshchat).

## 1. Add MaineLAN to Reticulum

If you already have a working Reticulum connection, try step 2 first. In a client that manages its own interfaces, add an enabled **TCP client** named MaineLAN Gateway. Set the host to **gateway.mainelan.net** and the port to **4242**.

If you manage the Reticulum configuration file yourself, add this block under the existing `[interfaces]` heading. Keep your other interfaces and restart the Reticulum instance that reads the file.

```
[[MaineLAN Gateway]]
  type = TCPClientInterface
  enabled = yes
  target_host = gateway.mainelan.net
  target_port = 4242
```

## 2. Open the gateway

- **NomadNet** — Select **Network**, press **Tab** to focus the browser, then press **Ctrl+U**.
- **MeshChat** — Open the Nomad Network section and select **Open a Nomadnet URL**.

Paste the entire address below, including the page path, and press **Enter**. This address works inside a NomadNet browser.

```
5e2d91eae6e8a721f7f4bed26846aa50:/page/index.mu
```

## 3. Find another community

Look for **MaineLAN Gateway** at the top of the page. Open **NODES** and choose a category. Try a link that catches your eye. You can return to the gateway using the address above.

## If a page won’t load

- **No gateway page?** Check that the TCP interface is connected. If several apps share Reticulum, confirm you updated the configuration used by the running instance.
- **You see an announcement but the page times out?** An announcement can outlast a working route. Give the client time to find a path, then try the gateway address again.
- **The gateway works but a distant page fails?** Try a second destination. The first node or its route may be temporarily unavailable.

See the [Reticulum interface guide](https://reticulum.network/manual/interfaces.html) for more connection options.
