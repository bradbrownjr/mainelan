# MaineLAN on Gopher

Use a Gopher client to visit `gopher://gopher.mainelan.net/`. On MaineLAN Gateway in NomadNet, choose **GOPHER** and then **MaineLAN**.

Build from the repository root with the same Python dependencies as Gemini. The build is offline.

```sh
out=$(mktemp -d)
python3 gopher/build.py "$out/public"
python3 -m unittest discover -s tests
```

The public directory contains a Gophernicus menu and seven ASCII text files. Only the public guides, bulletin and service checks belong here. The adjacent `public.json` is a separate template for the local NomadNet edition. Keep it outside the public directory.

## Publishing

Save the current menu, text files and mirror template outside the served tree. Publish the text files first and the menu last, with no execute bits. Install the JSON as `gopher-template.json` beside the existing status templates. The scheduled release helper writes the timestamped status file and the local `gopher.json` for rns-apps from the same check results. No extra network checks are needed.

The NomadNet browser reads the local edition by exact item key. This lets the gateway serve its own guides without allowing requests to private network addresses. A successful mirror check only verifies the local copy. Check the public menu and selectors separately from outside the LAN.

After a release, compare the public files with the build, check the status timestamp and open the menu from NomadNet. To roll back, restore the previous files and matching template. For the original sample menu, disable the template first and retire the generated mirror and seven text files before restoring the menu.
