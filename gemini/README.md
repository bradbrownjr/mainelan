# MaineLAN on Gemini

Build the reading edition from the public Hugo Markdown. Use Python 3.10 or newer with markdown-it-py and PyYAML, as for the eepsite. From the repository root run

```sh
out=$(mktemp -d)
python3 gemini/build.py "$out/capsule"
python3 -m unittest discover -s tests
```

The output directory must be new and outside the checkout. The builder reads the introduction and guides, including the bulletin in `gopher-gemini.md`. It works offline. About shares the public history and adds local image links. Service status uses a Gemtext template. Guide links stay in the capsule. The separate directory links to other Gemini sites. Third-party software addresses appear as plain text. Readers can choose to load the two credited JPEGs on About.

## Review and publish

Serve the generated directory with a Gemini server. In a client, check the bulletin and guides, the return links and the line breaks in the Reticulum configuration. Verify the I2P address is copyable. Keep third-party directories and visitor data out of this edition.

Agate uses one content directory per hostname when configured with multiple hostnames. Publish the generated Gemtext and JPEG files under the MaineLAN hostname. Save the generated `status.gmi` as `gemini-status-template` beside the existing eepsite status template outside the served directories. The installed release helper renders both from the same scheduled snapshot. Keep the previous live status until the next refresh. Keep certificates outside the content root. Preserve the previous directory for rollback. Updating text does not require restarting Agate.

Before announcing a release, check the TLS certificate and page contents from both sides of the firewall. Confirm any neighboring capsule still serves its original page and certificate. To roll back a content update, restore the previous directory and check the home page again.
