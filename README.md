# Campertron for Unraid

This repository holds the Unraid Community Applications template for [Campertron](https://github.com/ShaunAnthonyHathaway/Campertron), which watches Recreation.gov for campsites that match your searches and can notify you by email or ntfy.

- Template: [`templates/campertron.xml`](templates/campertron.xml)
- Container image: `ghcr.io/shaunanthonyhathaway/campertronconsole:latest` ([registry page](https://github.com/ShaunAnthonyHathaway/Campertron/pkgs/container/campertronconsole))
- Project: <https://github.com/ShaunAnthonyHathaway/Campertron>
- Support: <https://github.com/ShaunAnthonyHathaway/Campertron/issues>

## Status

The template is written and passes this repository's static checks only.

- It has not been submitted to Community Applications and is not listed there.
- Runtime testing is still pending: the container has not yet been run with these settings, and the container user `--user 99:100` stays provisional until it has been.
- Testing on an Unraid server is still pending.
- Community Applications' Validate and Scan have not been run yet.

Until then, Campertron's [Docker guide](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/docker.md) is the way to run Campertron on Unraid.

## Planned installation defaults

| Setting | Default |
|---|---|
| Image | `ghcr.io/shaunanthonyhathaway/campertronconsole:latest` |
| Post Arguments | `--web`: the container runs Campertron's web interface |
| Network | bridge |
| Extra Parameters | `--user 99:100` (provisional) |
| Web UI port | TCP 8790, opened by the WebUI link `http://[IP]:[PORT:8790]/` |
| Settings folder | `/mnt/user/appdata/campertron/config` mapped to `/config`, read-write |
| Cache folder | `/mnt/user/appdata/campertron/cache` mapped to `/cache`, read-write |

The Settings folder keeps your settings, searches, notification history, the web interface's password record and keys, and the campground data: back it up. The Cache folder holds a refresh's temporary data and needs about 1.15 GB free while a refresh runs.

## Image updates and template changes

These are two separate mechanisms.

- **Image updates.** The template uses the moving `latest` tag, which only ever moves forward to a newer stable Campertron release. When Unraid checks for updates (Check for Updates, or the schedule of its Docker update notification), it compares the installed image's digest with `latest`'s and offers an update when they differ. Applying it pulls the new image and recreates the container from your own saved settings.
- **Template changes.** Each Unraid installation keeps its own saved template settings. A later change to the files in this repository reaches only new installations, never an existing one. To pick up a changed default, edit the container's settings yourself or reinstall it.

## Security

- The web interface uses plain HTTP. Keep it on your trusted home network and never forward its port from your router.
- On first start, the container log shows a one-time setup code. Open the WebUI, enter the code and choose a password.
- Secrets are intentionally omitted from the template: it has no password or token variables. Keep the SMTP password or the ntfy token in a file in the Settings folder and enter that file's path, under `/config`, in the web interface's settings. Campertron reads a password or token variable even when it is empty, which is what a blank Unraid field passes, so an empty one would stop the monitoring from starting unless a file is set.
- Receiving settings by Beam is not configured: it needs an extra port that the template does not add. Sending by Beam needs no port, and Export and Import in the web interface need none either.

## Reporting a problem

Report a problem with this template at [Campertron's issues](https://github.com/ShaunAnthonyHathaway/Campertron/issues), and say that it is about the Unraid template.

## For maintainers

- Static validation (Phase A): `python3 -I tools/validate.py`. The Validate workflow runs it on every pull request and on every push to `main`.
- The template is submitted only after runtime testing, testing on Unraid, and Validate and Scan, and only with the maintainer's explicit approval.
- `icon.svg` is a byte-for-byte copy of Campertron's approved icon, and `images/campertron.png` is rendered from it. Both are written by `python3 -I tools/render-icon.py PATH/TO/Campertron/assets/icon/campertron-icon.svg`, which refuses any other source:

| | |
|---|---|
| Source | `assets/icon/campertron-icon.svg` in Campertron, unchanged since commit `65abf5ad3ef23d1fe2c9778192a9ad3c460156e1`; 1,503 bytes; SHA-256 `0aaeaebc4a5d75c88f114d6433fcf167c2ff1c47a8cbcf6de2f0c3a4a5609bdb` |
| `icon.svg` | the same bytes |
| Renderer | rsvg-convert 2.63.4: `rsvg-convert --width 512 --height 512 --format png`, then only the IHDR, IDAT and IEND chunks kept |
| `images/campertron.png` | 512 by 512, 8-bit RGBA, transparent corners; 24,999 bytes; SHA-256 `af5156a98de24651fc0cc4012161b8bad0a1260299d98f5a61d1a682d65e642f` |

## License

[MIT](LICENSE), for this repository's template, metadata, documentation and icon assets. The icon assets derive from Campertron's approved icon, which Campertron publishes under its own MIT license. Campertron itself is licensed in its own repository, and nothing here changes that.
