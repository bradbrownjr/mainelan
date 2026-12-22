# MaineLAN on Gemini

Build the reading edition from the public Hugo Markdown. Use Python 3.10 or newer with markdown-it-py and PyYAML, as for the eepsite. From the repository root run

```sh
out=$(mktemp -d)
python3 gemini/build.py "$out/capsule"
python3 -m unittest discover -s tests
```

The output directory must be new and outside the checkout. The builder reads the introduction and five named guides, including the bulletin in `gopher-gemini.md`. It works offline. It omits the photo section, keeps connection examples preformatted, and labels Web links. Status links to the current Web report so readers never see a stale snapshot.

## Review and publish

Serve the generated directory with a Gemini server. In a client, check all five guides, the return links and the line breaks in the Reticulum configuration. Verify the I2P address is copyable. Keep third-party directories and visitor data out of this edition.

Agate uses one content directory per hostname when configured with multiple hostnames. Publish only the generated Gemtext files under the MaineLAN hostname. Keep certificates outside the content root. Preserve the previous directory for rollback. Updating text does not require restarting Agate.

Before announcing a release, check the TLS certificate and page contents from both sides of the firewall. Confirm any neighboring capsule still serves its original page and certificate. To roll back a content update, restore the previous directory and check the home page again.
