---
title: Reticulum & NomadNet
linkTitle: Reticulum
weight: 3
kicker: What it is and how to join
status: Messages and pages, with or without the Internet
description: What Reticulum and NomadNet are, and how to connect to MaineLAN.
---
[Reticulum](https://reticulum.network/) is a way to build a network that doesn’t depend on the Internet. It can run over LoRa radios, WiFi or an ordinary Internet connection. People use it to send messages and read pages.

Traffic between devices is encrypted. Your address comes from a key made on your own device, so there is no account to sign up for.

## What the names mean

- **Reticulum** is the network that carries everything.
- **[NomadNet](https://github.com/markqvist/NomadNet)** is a text program for messages and pages. A computer that hosts pages is called a node.
- **[MeshChat](https://github.com/liamcottle/reticulum-meshchat)** sends messages and opens pages from a browser window, and adds files and voice calls.
- **[LXMF](https://github.com/markqvist/LXMF)** is the message format both programs use, so their users can write to each other.
- **MaineLAN Gateway** is our way in. It has message boards and a directory of other nodes.

You only need NomadNet or MeshChat to begin. The steps below connect over the Internet, so you don’t need a radio.

The developers call NomadNet and LXMF beta software, and say LXMF hasn’t had an outside security audit.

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

Look for **MaineLAN Gateway** at the top of the page. Open **NODES** and choose a category. You can return to the gateway using the address above.

## If a page won’t load

- **No gateway page?** Check that the TCP interface is connected. If several apps share Reticulum, confirm you updated the configuration used by the running instance.
- **You see an announcement but the page times out?** An announcement can outlast a working route. Give the client time to find a path, then try the gateway address again.
- **The gateway works but a distant page fails?** Try a second destination. The first node or its route may be temporarily unavailable.

See the [Reticulum interface guide](https://reticulum.network/manual/interfaces.html) for more connection options.
