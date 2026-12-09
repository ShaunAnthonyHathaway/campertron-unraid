# Campertron for Unraid

This repository holds the Unraid Community Applications template for [Campertron](https://github.com/ShaunAnthonyHathaway/Campertron), which watches Recreation.gov for campsites that match your searches and can notify you by email or ntfy.

- Template: [`templates/campertron.xml`](templates/campertron.xml)
- Container image: `ghcr.io/shaunanthonyhathaway/campertronconsole:latest` ([registry page](https://github.com/ShaunAnthonyHathaway/Campertron/pkgs/container/campertronconsole))
- Project: <https://github.com/ShaunAnthonyHathaway/Campertron>
- Support: <https://github.com/ShaunAnthonyHathaway/Campertron/issues>

## Status

The template passes this repository's static checks. It is not ready for submission yet.

- It has not been submitted to Community Applications and is not listed there.
- Runtime testing (Phase B) ran the published Campertron 0.6.0 image with the template's user, folders and Post Arguments on a local Docker host, not on Unraid. It ran as `--user 99:100` without problems when both folders and their existing contents were writable by UID 99 and GID 100 (see [Folder ownership](#folder-ownership)), and it found no defect in Campertron.
- Testing on an Unraid server is still pending (Phase C and later). How Unraid 7.4.1 creates the two folders, and SQLite and the Monitoring lock on Unraid's appdata path, which is a FUSE filesystem, are not tested yet.
- Community Applications' Validate and Scan have not been run yet.

Until then, Campertron's [Docker guide](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/docker.md) is the way to run Campertron on Unraid.

## Planned installation defaults

| Setting | Default |
|---|---|
| Image | `ghcr.io/shaunanthonyhathaway/campertronconsole:latest` |
| Post Arguments | `--web`: the container runs Campertron's web interface |
| Network | bridge |
| Extra Parameters | `--user 99:100`: the container runs as UID 99 and GID 100 |
| Web UI port | TCP 8790, opened by the WebUI link `http://[IP]:[PORT:8790]/` |
| Settings folder | `/mnt/user/appdata/campertron/config` mapped to `/config`, read-write |
| Cache folder | `/mnt/user/appdata/campertron/cache` mapped to `/cache`, read-write |

The Settings folder keeps your settings, searches, notification history, the web interface's password record and keys, and the campground data: back it up.

The Cache folder is its own persistent mapping, separate from the Settings folder. Searches and Monitoring write cached campground and campsite responses to it, and a refresh of the campground data stages its temporary files there and needs about 1.15 GB free while it runs. Both folders must stay writable.

Post Arguments `--web` started the web interface in the runtime tests. Whether Community Applications accepts `PostArgs` is still open: the field is not listed in the public, parser-backed template field reference, so Validate and Scan will decide.

## Folder ownership

The container runs as UID 99 and GID 100, set by `--user 99:100` (on Unraid, the `nobody` user and the `users` group). Both folders, and their existing contents, must be writable by UID 99 and GID 100. Otherwise Campertron stops with an error in the container log, or Monitoring does not start.

- A new installation is expected to have Unraid create both folders owned by UID 99 and GID 100, but Unraid 7.4.1's actual behavior is not verified yet (Phase C).
- Folders from a manual Docker installation, or from an earlier run as the image's own user, UID 1654, can have the wrong owner. Campertron's Docker guide runs the image as that user.

Only if Campertron's appdata folder already exists with the wrong owner, correct it:

1. Stop the container.
2. Confirm the exact path of Campertron's own appdata folder, the one that holds its `config` and `cache` folders. With the defaults it is `/mnt/user/appdata/campertron`.
3. In the Unraid terminal, run `chown -R 99:100 /mnt/user/appdata/campertron`, with your confirmed path if it differs. This changes both the `config` and `cache` folders and everything in them.
4. Start the container.

Never run it on `/mnt/user/appdata` itself or on another application's folder: it would change the owner of every application's data. A new installation is not expected to need it. Don't make the folders world-writable, and don't run the container as root or in privileged mode instead.

## Image updates and template changes

These are two separate mechanisms.

- **Image updates.** The template uses the moving `latest` tag, which only ever moves forward to a newer stable Campertron release. When Unraid checks for updates (Check for Updates, or the schedule of its Docker update notification), it compares the installed image's digest with `latest`'s and offers an update when they differ. Applying it pulls the new image and recreates the container from your own saved settings.
- **Template changes.** Each Unraid installation keeps its own saved template settings. A later change to the files in this repository reaches only new installations, never an existing one. To pick up a changed default, edit the container's settings yourself or reinstall it.

## Security

- The web interface uses plain HTTP. Keep it on your trusted home network and never forward its port from your router.
- On first start, the container log shows a one-time setup code. Open the WebUI, enter the code and choose a password.
- Secrets are intentionally omitted from the template: it defines no password or token variables. Keep the SMTP password or the ntfy token in a file in the Settings folder and enter that file's path, under `/config`, in the web interface's settings.
- A configured password or token file (`smtpPasswordFile` in `Email.yaml`, `tokenFile` in `Ntfy.yaml`) is read before the `CAMPERTRON_EMAIL_PASSWORD` or `CAMPERTRON_NTFY_TOKEN` variable, so an empty variable does not shadow it. Without a configured file, Campertron uses the variable even when it is empty, which is what a blank Unraid field passes: an empty `CAMPERTRON_EMAIL_PASSWORD` prevents the fallback to `smtpPassword`, the password saved in `Email.yaml`, and an empty `CAMPERTRON_NTFY_TOKEN` replaces the normal state of sending without a token. Either way the test email or notification is refused and Monitoring does not start. This is one reason the template defines no secret variable.
- Receiving settings by Beam is not configured: it needs an extra port that the template does not add. Sending by Beam needs no port, and Export and Import in the web interface need none either.

## Reporting a problem

Report a problem with this template at [Campertron's issues](https://github.com/ShaunAnthonyHathaway/Campertron/issues), and say that it is about the Unraid template.

## For maintainers

- Static validation: `python3 -I tools/validate.py`, Phase A's checks and Phase B's findings. The Validate workflow runs it on every pull request and on every push to `main`.
- The template is submitted only after testing on Unraid, and Validate and Scan, and only with the maintainer's explicit approval.
- Each Config element's text is its value, equal to its `Default` attribute: Unraid's current WebGUI source reads the text, `tools/validate.py` keeps the two equal, and Validate and Scan are the later portal-level check.
- `icon.svg` is a byte-for-byte copy of Campertron's approved icon, and `images/campertron.png` is rendered from it. Both are written by `python3 -I tools/render-icon.py PATH/TO/Campertron/assets/icon/campertron-icon.svg`, which refuses any other source:

| | |
|---|---|
| Source | `assets/icon/campertron-icon.svg` in Campertron, unchanged since commit `65abf5ad3ef23d1fe2c9778192a9ad3c460156e1`; 1,503 bytes; SHA-256 `0aaeaebc4a5d75c88f114d6433fcf167c2ff1c47a8cbcf6de2f0c3a4a5609bdb` |
| `icon.svg` | the same bytes |
| Renderer | rsvg-convert 2.63.4: `rsvg-convert --width 512 --height 512 --format png`, then only the IHDR, IDAT and IEND chunks kept |
| `images/campertron.png` | 512 by 512, 8-bit RGBA, transparent corners; 24,999 bytes; SHA-256 `af5156a98de24651fc0cc4012161b8bad0a1260299d98f5a61d1a682d65e642f` |

## License

[MIT](LICENSE), for this repository's template, metadata, documentation and icon assets. The icon assets derive from Campertron's approved icon, which Campertron publishes under its own MIT license. Campertron itself is licensed in its own repository, and nothing here changes that.
