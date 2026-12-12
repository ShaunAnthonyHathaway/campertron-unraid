# Campertron for Unraid

[Campertron](https://github.com/ShaunAnthonyHathaway/Campertron) watches Recreation.gov for campsites that match your searches and can notify you by email or ntfy when one becomes available. You set it up and use it in its web interface. This repository holds its Unraid template, [`templates/campertron.xml`](templates/campertron.xml).

Campertron is not affiliated with or endorsed by Recreation.gov.

## Installation

Campertron is not yet listed in Unraid's Community Applications, so you can't install it from the **Apps** tab yet. Until it is, install the template as a private template:

1. Open Unraid's terminal and download the template:

   ```sh
   curl -fsSL --create-dirs -o /boot/config/plugins/dockerMan/templates-user/campertron.xml https://raw.githubusercontent.com/ShaunAnthonyHathaway/campertron-unraid/main/templates/campertron.xml
   ```

2. On the **Docker** tab, choose **Add Container**, then choose **campertron** from the user templates under **Template**.
3. Check the settings (see [Default configuration](#default-configuration)), choose **Remove** beside **Beam receiving** if you don't want it, and choose **Apply**.

You can also add the container yourself with the same settings, as Campertron's [Docker guide](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/docker.md#unraid) describes.

## Default configuration

| Setting | Default | What it is for |
|---|---|---|
| Image | `ghcr.io/shaunanthonyhathaway/campertronconsole:latest` | The published Campertron image. |
| Web UI port | TCP 8790 | Required. Campertron's web interface, opened by the container's **WebUI** link. |
| Beam receiving | TCP 8791 | Optional. Lets another Campertron on your home network send its settings to this one. Not needed for normal use. |
| Settings folder | `/mnt/user/appdata/campertron/config`, mapped to `/config` | Your settings, searches, notification history, the web interface's password record and the campground data. Back it up. |
| Cache folder | `/mnt/user/appdata/campertron/cache`, mapped to `/cache` | A persistent cache that searches and Monitoring use all the time; a campground-data refresh also stages its files here and needs about 1.15 GB free. |
| Container user | `--user 99:100` in **Extra Parameters** | The container runs as UID 99 and GID 100: Unraid's `nobody` user and `users` group. |
| Post Arguments | `--web` | Starts Campertron's web interface. |
| Network | bridge | |

## First start

1. When you choose **Apply**, Unraid creates and starts the container.
2. On the **Docker** tab, click Campertron's icon and choose **Logs**. Find the line `Web UI setup code: >>> XXXX-XXXX-XXXX <<<`. The code works once, for 30 minutes.
3. Click the icon again and choose **WebUI**.
4. Enter the setup code, choose a password of 10 to 128 characters and type it twice, then sign in.

If the code has expired, choose **Write a new setup code to the console** on the page, or restart the container, and read the new code in the log.

## Important notes

- **Keep Campertron on your trusted home network.** The web interface uses plain HTTP. Never forward port 8790 or 8791 from your router.
- **Beam receiving.** The port mapping only makes a receiver reachable; it starts nothing. A receiver listens only while you use **Receive settings by Beam** in the web interface: for one transfer, at most 10 minutes, with a one-use pairing code, and nothing changes until you review what arrived and confirm it. The sender types the Unraid server's address and the host port, 8791 unless you changed it; if you changed it, type the same host port on the receive page. Sending by Beam, and Export and Import in the browser, need no port.
- **Leaving Beam out.** Choose **Remove** beside **Beam receiving** on the installation form, or later under **Edit**. Clearing the field is not enough: Unraid then uses the default, 8791. Without the mapping, other computers can't reach a receiver, and everything else works as usual.
- **Back up your settings.** The Settings folder holds everything Campertron keeps: include it in your appdata backups. **Export** in the web interface also writes your settings and searches to one file.
- **Email and ntfy.** The template has no password or token variables: set up email and ntfy notifications in the web interface.
- **Writable appdata.** Both folders and their existing contents must be writable by UID 99 and GID 100. Otherwise Campertron stops with an error in the container log, or Monitoring does not start.

### Folder ownership

Only if Campertron's own appdata folder already exists with the wrong owner, for example from an earlier manual installation that ran as the image's own user, correct it:

1. Stop the container.
2. Confirm the exact path of Campertron's own appdata folder, the one that holds `config` and `cache`. With the defaults it is `/mnt/user/appdata/campertron`.
3. In Unraid's terminal, run `chown -R 99:100 /mnt/user/appdata/campertron`, with your path if it differs.
4. Start the container.

Never run it on `/mnt/user/appdata` itself or on another application's folder: it would change the owner of every application's data. Don't make the folders world-writable, and don't run the container as root or in privileged mode instead.

## Updates

The template uses the moving `latest` tag, which only moves forward to a newer stable Campertron release. When one is published, **Check for Updates** on the **Docker** tab offers an update for Campertron; applying it downloads the new image and recreates the container with your saved settings, and your Settings and Cache folders are kept.

A change to this template reaches only new installations, never an existing one, because each container keeps its own saved settings. To add a new default to an existing container, such as the Beam receiving port, edit the container yourself.

## Support

Report a problem at [Campertron's issues](https://github.com/ShaunAnthonyHathaway/Campertron/issues) and say that it is about the Unraid template. Campertron's guides cover the [web interface](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/web-ui.md), [Export, Import and Beam](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/transfer.md) and [Docker](https://github.com/ShaunAnthonyHathaway/Campertron/blob/master/docs/docker.md). Maintainers' notes are in [docs/maintainers.md](docs/maintainers.md).

## License

This repository's template, documentation and icons are licensed under the [MIT License](LICENSE); Campertron itself is licensed in its own repository.
