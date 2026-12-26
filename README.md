# Jexflow for Kodi

`script.module.jexflow` is a Kodi module add-on that exposes the Jexflow Python
library for use by other Kodi add-ons. The build downloads the pinned Jexflow
release from [its source repository](https://github.com/detobel36/Jexflow), then
bundles it with its portable Python dependencies. Jexflow's source code is not
duplicated in this repository.

The Jexflow release tag is pinned in `jexflow-version.txt`. For a GitHub
release, the Kodi add-on version and ZIP filename are taken from the release
tag (`vX.Y.Z` becomes `X.Y.Z`) and applied to the packaged `addon.xml`.
`addon.xml`'s checked-in version is used only for local builds.

## Compatibility

- **Python 3.8–3.14**. Python 3.8 is the minimum version; a newer version is
  not required. Python 3.15 is not yet supported by the bundled
  `elementpath` dependency.
- Kodi using the `xbmc.python` 3.0.0 API.
- Jexflow's Python dependencies (`httpx`, `htmlement`, `elementpath`,
  `jsonschema`, and their transitive dependencies) are bundled in the ZIP.
  No Python dependencies outside Kodi — including `lxml` — are required.

## Install in Kodi

1. Download `script.module.jexflow-<version>.zip` from the project's GitHub
   release. Do not unzip it. If Kodi is on another device, copy the ZIP to a
   location that device can access, such as a USB drive or network share.
2. In Kodi, open **Settings** (the gear icon) → **System** → **Add-ons** and
   enable **Unknown sources** if it is not already enabled. Confirm the
   warning, if prompted.
3. Go back to the Kodi home screen and open **Add-ons**.
4. Select the **Add-on browser** (the open-box icon), then choose **Install
   from zip file**.
5. Browse to the downloaded ZIP, select it, and wait for Kodi to confirm that
   the add-on was installed.

This is a dependency module, not a user-facing add-on. If you are installing
another Kodi add-on that declares `script.module.jexflow` as a dependency,
Kodi can install this module automatically from the same add-on repository;
you do not need to install the ZIP separately.

## Build the installable ZIP

Use Python 3.8–3.14 and pip, then run these commands from this directory. For
example, on Linux or macOS:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade "pip<25"
python build.py
```

The resulting `dist/script.module.jexflow-<version>.zip` (where `<version>` is
the version in `addon.xml`) can be installed in Kodi using the steps above. The
build script downloads the pinned Jexflow wheel from
GitHub and bundles the dependencies listed in `requirements-bundle.txt`; pip
does not need to be installed in Kodi. A network connection is required when
building.

## Use from another Kodi add-on

Declare this module as a dependency in the add-on's `addon.xml`:

```xml
<requires>
  <import addon="xbmc.python" version="3.0.0" />
  <import addon="script.module.jexflow" version="0.0.3" />
</requires>
```

Then use the usual API:

```python
import xbmcvfs
from jexflow import Scraper

config_path = xbmcvfs.translatePath(
    "special://profile/addon_data/my.addon/scraper.json"
)
scraper = Scraper(config_path)
results = scraper.run()
```

## Tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python build.py
```

## GitHub releases

The `Release` workflow builds the ZIP and automatically attaches it to every
GitHub release. The repository can also be published as a Kodi repository by
serving the ZIP and its `addon.xml`.

## License

Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International
(CC BY-NC-SA 4.0). See [LICENSE.md](LICENSE.md).
