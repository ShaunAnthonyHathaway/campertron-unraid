# Campertron for Unraid

This repository holds the Unraid Community Applications template for [Campertron](https://github.com/ShaunAnthonyHathaway/Campertron), which watches Recreation.gov for campsites that match your searches and can notify you by email or ntfy.

- Template: [`templates/campertron.xml`](templates/campertron.xml)
- Container image: `ghcr.io/shaunanthonyhathaway/campertronconsole:latest` ([registry page](https://github.com/ShaunAnthonyHathaway/Campertron/pkgs/container/campertronconsole))
- Project: <https://github.com/ShaunAnthonyHathaway/Campertron>
- Support: <https://github.com/ShaunAnthonyHathaway/Campertron/issues>

## Status

The template has passed private-template testing on an Unraid 7.4.1 server and the Community Applications portal's pre-submission checks, but it has not been submitted to Community Applications and is not listed there.

- **Phase A**, static validation: passed. The Validate workflow runs it on every change.
- **Phase B**, contained runtime testing of the published Campertron 0.6.0 image with the template's user, folders and Post Arguments on a local Docker host, not on Unraid: passed. It ran as `--user 99:100` without problems when both folders and their existing contents were writable by UID 99 and GID 100 (see [Folder ownership](#folder-ownership)), and it found no defect in Campertron.
- **Phase C**, private-template testing on an Unraid 7.4.1 server: passed (see [Tested on Unraid 7.4.1](#tested-on-unraid-741)).
- **Community Applications portal:** Validate passed all four checks and Scan passed all seven checks, with no warnings or errors (see [For maintainers](#for-maintainers)).
- **Phases D and E** are still pending. They cover Campertron's database and Monitoring lock on Unraid's appdata path, a FUSE filesystem, which are not tested yet, then Export and Import, restarts, image updates, recreation and reinstallation. The submission comes only after them, with the maintainer's separate approval.

Until the template is listed, Campertron's [Docker guide](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/docker.md) is the way to run Campertron on Unraid.

### Tested on Unraid 7.4.1

Phase C installed the template as a private user template on one Unraid 7.4.1 server, under a test name with a host port and an appdata folder of its own, then removed everything it created. It used the template from before its Overview was shortened; nothing else in the template has changed since.

- Unraid's standard user-template mechanism worked without Developer Mode, and the template, its icon and its installation form rendered correctly.
- Unraid placed Extra Parameters `--user 99:100` before the image, where it set the container's user, and Post Arguments `--web` after the image, where it became Campertron's argument.
- A fresh installation started without any manual ownership repair (see [Folder ownership](#folder-ownership)).
- The WebUI link used the server's LAN address and the chosen host port, and the one-time setup code appeared through Unraid's Logs action.
- Folders with an incompatible owner were refused safely, and the ownership correction under [Folder ownership](#folder-ownership) restored operation on disposable test folders.
- Phase C did not complete the setup or sign in, and ran no real search, Monitoring, campground-data refresh, Export or Import, image update, reinstallation or saved-template test.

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

Post Arguments `--web` started the web interface in Phase B's runtime tests, and in Phase C, Unraid 7.4.1 kept it after the image and Campertron ran it. `PostArgs` is not in the public, parser-backed template field reference. The portal's Validate and Scan passed without a warning, but its pre-submission review does not show `PostArgs`, `ExtraParams`, the Config entries, `WebUI`, `Project`, `Support` or `TemplateURL`, so they gave no direct evidence of how the Community Applications feed will carry them. That stays unconfirmed until the template is listed or a moderator comments on it; the template's source and its installation on Unraid 7.4.1 are correct.

## Folder ownership

The container runs as UID 99 and GID 100, set by `--user 99:100` (on Unraid, the `nobody` user and the `users` group). Both folders, and their existing contents, must be writable by UID 99 and GID 100. Otherwise Campertron stops with an error in the container log, or Monitoring does not start.

- On the tested Unraid 7.4.1 server, a fresh private-template installation created the parent folder owned by root:root and the `config` and `cache` folders owned by UID 99 and GID 100, all with mode 0755. The fresh container started without a manual `chown`. Other Unraid versions and configurations are not tested.
- Folders from a manual Docker installation, or from an earlier run as the image's own user, UID 1654, can have the wrong owner. Campertron's Docker guide runs the image as that user.

Only if Campertron's appdata folder already exists with the wrong owner, correct it:

1. Stop the container.
2. Confirm the exact path of Campertron's own appdata folder, the one that holds its `config` and `cache` folders. With the defaults it is `/mnt/user/appdata/campertron`.
3. In the Unraid terminal, run `chown -R 99:100 /mnt/user/appdata/campertron`, with your confirmed path if it differs. This changes both the `config` and `cache` folders and everything in them.
4. Start the container.

Never run it on `/mnt/user/appdata` itself or on another application's folder: it would change the owner of every application's data. On the tested server, a fresh installation did not need it. Don't make the folders world-writable, and don't run the container as root or in privileged mode instead.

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

- Static validation: `python3 -I tools/validate.py`: Phase A's checks, Phase B's findings, and the Phase C and portal status recorded here. The Validate workflow runs it on every pull request and on every push to `main`.
- The template is submitted only after Phases D and E, and only with the maintainer's explicit approval. Run the portal's Validate and Scan again after every meaningful change.
- **Portal review (2026-12-09).** The maintainer signed in to the Community Applications portal through Unraid's ordinary OpenID Connect sign-in and entered this repository's public URL. Validate checked that the repository is public, active and MIT-licensed and that the GitHub App below can read it; Scan found one Docker application, Campertron, with a pullable image and no duplicate. The review stopped at Review, step 3 of 5, without Continue to Submit: My submissions stayed at 0 of 0, no draft was stored and nothing became public.
- **GitHub App.** The portal's Validate step refused to start until the GitHub App "Unraid Community Apps", published by the GitHub organization `unraid`, was installed for this repository. Neither the portal's public help nor the milestone's audit sources disclosed this requirement. The app is installed only for `ShaunAnthonyHathaway/campertron-unraid`, with the repository permissions Contents: read and Issues: write, and it has created no issue so far. It stays installed for later re-scans, the submission and moderation; removing it may block the portal's validation or repository-health checks. Any wider permission needs its own review and approval.
- **Two-factor acknowledgement.** Community Applications' policy asks for an acknowledgement of two-factor authentication to its moderators, and the milestone's read-only audit observed the GitHub account's two-factor status. No 2FA acknowledgement appeared up to Review, step 3 of 5, and none has been given to Community Applications yet; it may come at the submission or from a moderator. Don't open Submit just to look for it.
- Each Config element's text is its value, equal to its `Default` attribute: Unraid's current WebGUI source reads the text, Phase C's installation used it, and `tools/validate.py` keeps the two equal. The portal's review does not show the Config entries.
- `icon.svg` is a byte-for-byte copy of Campertron's approved icon, and `images/campertron.png` is rendered from it. Both are written by `python3 -I tools/render-icon.py PATH/TO/Campertron/assets/icon/campertron-icon.svg`, which refuses any other source:

| | |
|---|---|
| Source | `assets/icon/campertron-icon.svg` in Campertron, unchanged since commit `65abf5ad3ef23d1fe2c9778192a9ad3c460156e1`; 1,503 bytes; SHA-256 `0aaeaebc4a5d75c88f114d6433fcf167c2ff1c47a8cbcf6de2f0c3a4a5609bdb` |
| `icon.svg` | the same bytes |
| Renderer | rsvg-convert 2.63.4: `rsvg-convert --width 512 --height 512 --format png`, then only the IHDR, IDAT and IEND chunks kept |
| `images/campertron.png` | 512 by 512, 8-bit RGBA, transparent corners; 24,999 bytes; SHA-256 `af5156a98de24651fc0cc4012161b8bad0a1260299d98f5a61d1a682d65e642f` |

## License

[MIT](LICENSE), for this repository's template, metadata, documentation and icon assets. The icon assets derive from Campertron's approved icon, which Campertron publishes under its own MIT license. Campertron itself is licensed in its own repository, and nothing here changes that.
