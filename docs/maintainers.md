# Maintainer record

This file keeps the template's validation history, the evidence behind its defaults and the gates still ahead. The [README](../README.md) is for people installing Campertron; everything here is for maintaining the template. The milestone's plan and decisions are kept in Campertron's `docs/ai-context/unraid-ca-plan.md`, which this repository never changes.

## Status

The template has passed private-template testing on an Unraid 7.4.1 server and the Community Applications portal's pre-submission checks, but it has not been submitted to Community Applications and is not listed there.

- **Phase A**, static validation: passed. The Validate workflow runs it on every change.
- **Phase B**, contained runtime testing of the published Campertron 0.6.0 image with the template's user, folders and Post Arguments on a local Docker host, not on Unraid: passed. It ran as `--user 99:100` without problems when both folders and their existing contents were writable by UID 99 and GID 100, and it found no defect in Campertron.
- **Phase C**, private-template testing on an Unraid 7.4.1 server: passed (see [Phase C on Unraid 7.4.1](#phase-c-on-unraid-741)).
- **Community Applications portal:** Validate passed all four checks and Scan passed all seven checks, with no warnings or errors, on 2026-12-09 and again on the G11 template on 2026-12-12 (see [Portal review](#portal-review)).
- **G11**, the optional Beam receiving port for the published Campertron 0.6.1 (see [G11](#g11-optional-beam-receiving-port)): its static validation, its contained local runtime checks, the portal's Validate and Scan and its private-template installation on an Unraid 7.4.1 server, with the Beam entry and with it removed, passed (see [G11 on Unraid 7.4.1](#g11-on-unraid-741)).
- **Phases D and E** are still pending. They cover Campertron's database and Monitoring lock on Unraid's appdata path, a FUSE filesystem, which are not tested yet, then Export and Import, a Beam receive and send through the template's port, restarts, image updates, recreation and reinstallation. The submission comes only after them, with the maintainer's separate approval.

## Phase C on Unraid 7.4.1

Phase C installed the template as a private user template on one Unraid 7.4.1 server, under a test name with a host port and an appdata folder of its own, then removed everything it created. It used the template from before its Overview was shortened and before G11 added the Beam receiving port.

- Unraid's standard user-template mechanism worked without Developer Mode, and the template, its icon and its installation form rendered correctly.
- Unraid placed Extra Parameters `--user 99:100` before the image, where it set the container's user, and Post Arguments `--web` after the image, where it became Campertron's argument.
- A fresh installation started without any manual ownership repair (see [Folder ownership](#folder-ownership)).
- The WebUI link used the server's LAN address and the chosen host port, and the one-time setup code appeared through Unraid's Logs action.
- Folders with an incompatible owner were refused safely, and the README's ownership correction restored operation on disposable test folders.
- Phase C did not complete the setup or sign in, and ran no real search, Monitoring, campground-data refresh, Export or Import, image update, reinstallation or saved-template test.

## Folder ownership

The container runs as UID 99 and GID 100, set by `--user 99:100`. Both folders and their existing contents must be writable by UID 99 and GID 100; the README gives the one safe correction.

- On the tested Unraid 7.4.1 server, a fresh private-template installation created the parent folder owned by root:root and the `config` and `cache` folders owned by UID 99 and GID 100, all with mode 0755. The fresh container started without a manual `chown`. Other Unraid versions and configurations are not tested.
- Folders from a manual Docker installation, or from an earlier run as the image's own user, UID 1654, can have the wrong owner. Campertron's Docker guide runs the image as that user.

## Post Arguments

Post Arguments `--web` started the web interface in Phase B's runtime tests, and in Phase C, Unraid 7.4.1 kept it after the image and Campertron ran it. `PostArgs` is not in the public, parser-backed template field reference. The portal's Validate and Scan passed without a warning, but its pre-submission review does not show `PostArgs`, `ExtraParams`, the Config entries, `WebUI`, `Project`, `Support` or `TemplateURL`, so they gave no direct evidence of how the Community Applications feed will carry them. That stays unconfirmed until the template is listed or a moderator comments on it; the template's source and its installation on Unraid 7.4.1 are correct.

## Image updates and template changes

These are two separate mechanisms.

- **Image updates.** The template uses the moving `latest` tag, which only ever moves forward to a newer stable Campertron release. When Unraid checks for updates (Check for Updates, or the schedule of its Docker update notification), it compares the installed image's digest with `latest`'s and offers an update when they differ. Applying it pulls the new image and recreates the container from the installation's own saved settings.
- **Template changes.** Each Unraid installation keeps its own saved template settings. A later change to the files in this repository reaches only new installations, never an existing one, so every default must be right before the submission.

## Secrets

- Secrets are intentionally omitted from the template: it defines no password or token variables. The SMTP password or the ntfy token is entered in the web interface, or kept in a file in the Settings folder whose path, under `/config`, is entered there.
- A configured password or token file (`smtpPasswordFile` in `Email.yaml`, `tokenFile` in `Ntfy.yaml`) is read before the `CAMPERTRON_EMAIL_PASSWORD` or `CAMPERTRON_NTFY_TOKEN` variable, so an empty variable does not shadow it. Without a configured file, Campertron uses the variable even when it is empty, which is what a blank Unraid field passes: an empty `CAMPERTRON_EMAIL_PASSWORD` prevents the fallback to `smtpPassword`, the password saved in `Email.yaml`, and an empty `CAMPERTRON_NTFY_TOKEN` replaces the normal state of sending without a token. Either way the test email or notification is refused and Monitoring does not start. This is one reason the template defines no secret variable.

## Portal review

- **Portal review (2026-12-09).** The maintainer signed in to the Community Applications portal through Unraid's ordinary OpenID Connect sign-in and entered this repository's public URL. Validate checked that the repository is public, active and MIT-licensed and that the GitHub App below can read it; Scan found one Docker application, Campertron, with a pullable image and no duplicate. The review stopped at Review, step 3 of 5, without Continue to Submit: My submissions stayed at 0 of 0, no draft was stored and nothing became public.
- **Portal re-run on the G11 template (2026-12-12).** With the maintainer's separate approval, and after the maintainer signed in again through the same OpenID Connect sign-in because the earlier session had expired, the repository's public URL was entered. Validate passed its four checks again on branch `main`: public, active, MIT License, and the GitHub App installed for this repository with Contents read and Issues write access. Scan passed all seven checks again, with no warnings or errors, no duplicate and no existing profile repository: one Docker application, Campertron, `ghcr.io/shaunanthonyhathaway/campertronconsole:latest`, pullable, category `Tools:Utilities`, its overview the approved Overview's first 300 characters and its profile text that of `ca_profile.xml`. The portal names only the branch; GitHub's activity log shows that `main` last changed seven minutes before the scan, to the G11 merge `2af803044ea4f130a6a78348768467a1c59ddaa6`. Like the first review, the response carries no Config entry, so it shows nothing about the Beam receiving port beyond a template parse without warnings. The review stopped at Review, step 3 of 5, without Continue to Submit: My submissions stayed at 0 of 0 before and after, no 2FA acknowledgement appeared, and the GitHub App's repository and permissions were unchanged. The public feed of 2026-12-12 had no Campertron entry.
- **GitHub App.** The portal's Validate step refused to start until the GitHub App "Unraid Community Apps", published by the GitHub organization `unraid`, was installed for this repository. Neither the portal's public help nor the milestone's audit sources disclosed this requirement. The app is installed only for `ShaunAnthonyHathaway/campertron-unraid`, with the repository permissions Contents: read and Issues: write, and it has created no issue so far. It stays installed for later re-scans, the submission and moderation; removing it may block the portal's validation or repository-health checks. Any wider permission needs its own review and approval.
- **Two-factor acknowledgement.** Community Applications' policy asks for an acknowledgement of two-factor authentication to its moderators, and the milestone's read-only audit observed the GitHub account's two-factor status. No 2FA acknowledgement appeared up to Review, step 3 of 5, and none has been given to Community Applications yet; it may come at the submission or from a moderator. Don't open Submit just to look for it.

## G11: optional Beam receiving port

**Approval (2026-12-12).** The maintainer approved G11: the template updated for the published Campertron 0.6.1 image, an optional Beam receiving port, this README rewrite, the directly related descriptions, validation and records, and the pull request through its merge and branch cleanup. G11 does not cover the portal, the submission, an Unraid server, Phases D and E, hosted settings or any change to Campertron.

**Decision.** The Beam port is optional, not a required installation setting. This supersedes D188's proposal, in Campertron's plan, of a required "Beam receive port"; that plan's correction belongs to Campertron's own records and is never made from here.

**The approved description**, kept word for word in the template:

> Allows other computers on your home network to send Campertron settings to this installation. The receiver listens only during a transfer session and stops after one transfer or a timeout. Not needed for normal Campertron use.

**The template entry.** `Config` "Beam receiving": `Type` Port, `Target` 8791, `Default` 8791, `Mode` tcp, `Display` always, `Required` false, `Mask` false, with the text 8791, placed after the Web UI port. `Display` always keeps it, and its Remove button, on the basic installation form, so it is never published while hidden. The WebUI link stays on `[PORT:8790]`, and the approved five-sentence Overview is unchanged: it names no port. Bridge networking, `--user 99:100`, `--web`, `/config`, `/cache` and every other field are unchanged.

**How Unraid treats an optional port.** Read in Unraid's WebGUI source (`unraid/webgui`, branch `7.3` and `master` at `474dea4f7a98cd93e194fb2717f8faa731d77ce2`, both the same; Unraid 7.4.1 is inferred to match, not observed):

- `Required` false only removes the browser's `required` mark from the field (`CreateDocker.php`, `makeConfig`). Every entry shown with `Display` always gets visible Edit and Remove buttons, required or not.
- A blank field does not omit the mapping: `xmlToVar` and `xmlToCommand` (`Helpers.php`) replace an empty value with the `Default`, so a blank Beam field still publishes `8791:8791/tcp`.
- Remove leaves the entry out of the saved template, and then no `-p` argument for 8791 is generated.
- An empty `Default` would generate `-p ':8791/tcp'`, which Docker publishes on a random host port, so the `Default` stays 8791.

So a new installation publishes host port 8791 to the container's 8791 unless its user chooses Remove; the README says so. Publishing the port only makes a receiver reachable: Campertron listens on 8791 only while a receiver started in its web interface waits for its one transfer.

**Image verification (2026-12-12, read-only from GHCR and GitHub).**

| | |
|---|---|
| Tags | `0.6.1`, `0.6` and `latest`, all the OCI index `sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c87f8544274fff8`; `0.6.0` stays `sha256:5d5dcad211729a990763395a4be3d97fdff3de055fdc3cdf02de4da255e94b58` |
| linux/amd64 | manifest `sha256:d1cff2ab49663e8f02f9eba997b8facaddb4aa2704c7baef40510dd505b0b95b`, config `sha256:8fc1fdcc3256abd372c4281b5e571a8cd8106cfc870bd1a50027e4f5da2e93b5` |
| linux/arm64 | manifest `sha256:e9515e7bd3caaabb7e62d9866b9dc9d19aa92d9675d82e9bc8c433f40c3bf689` |
| Labels | version 0.6.1, revision `72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e`, MIT |
| Runtime | .NET 11.0.1; user `app` (UID 1654); entrypoint `dotnet CampertronConsole.dll` |
| Ports | the image declares 8790/tcp and 8791/tcp (`EXPOSE`), which does not publish them: only the template's port mappings do |
| Release | `v0.6.1`, release 479468453, Latest, immutable, not a draft or prerelease; its tag points to `72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e` |

The template keeps `ghcr.io/shaunanthonyhathaway/campertronconsole:latest`, the moving tag of the update policy above.

**README rewrite.** The README became a short guide for installing and using Campertron on Unraid: installation as a private template until a listing exists, the default configuration, the first start, the important notes, updates, support and the license. The validation history, the portal review, the GitHub App, the 2FA acknowledgement, the secrets' precedence, the PostArgs caveat and the icons' provenance moved here unchanged.

**Validation.**

- Static validation: `python3 -I tools/validate.py` passed, 151 named checks. It pins the Beam entry and its approved description, keeps the Web UI port required and the Beam port optional, checks the `-p` arguments Unraid's rules generate for the template as installed, with the Beam entry removed and with its field blank, and checks that the README gives no router-forwarding advice, internal detail or claim of a listing.
- Negative controls: 31 seeded mistakes (a required Beam port, a wrong container port or protocol, a changed Web UI port, a wrong user, a missing folder, a wrong Post Argument, a misleading Beam description, a claimed listing, port-forwarding advice and others) each made the validator fail with the expected checks, and the unmutated copy passed.
- Arguments, created and never started: containers created from the exact arguments Unraid's rules give the template showed Docker's bindings `8790:8790` and `8791:8791` as installed and with the Beam field blank, `8790:8790` alone with the Beam entry removed, `9791:8791` with the Beam host port changed, and an empty host port for an empty `Default`, which Docker filled with a random port when a container started.
- Contained local runtime, 24 of 24 checks: the published 0.6.1 image ran under `--user 99:100` with `--web`, both folders owned by UID 99 and GID 100, on a local Docker host inside an nftables-fenced network namespace that accepted only inbound TCP 8790 and 8791 and their replies; its host ports were bound to the host's loopback. Nothing left the namespace except replies to the test's own connections: no DNS query, and one IPv6 message of the kernel's dropped. With the Beam mapping, Docker published both ports; the web interface redirected to its setup page, the log held the setup code, nothing in the container listened on 8791, and Docker accepted a connection to the Beam host port and then closed it. With the Beam entry removed, the image still declared 8791 but Docker bound no host port for it, a connection there was refused, and the web interface worked the same. Both runs stopped with exit code 0. Nothing ran on Unraid.

**Limitations and remaining gates.** The portal's Validate and Scan passed on the G11 template (see [Portal review](#portal-review)), and so did its private-template installation on Unraid 7.4.1 (see [G11 on Unraid 7.4.1](#g11-on-unraid-741)). Receiving by Beam through the template's own port, from another computer, is still untested: the installation showed only that the mapping carries another computer's connection to the container's port 8791, and Campertron's own release checks received through a published port on one computer. Each of the following needs its own approval, in this order:

1. Phases D and E, restarted from a fresh installation, with a Beam receive and a Beam send, a changed Beam host port, and everything the stopped run never reached.
2. Validate and Scan once more after the last template commit, then the submission; a forum topic only with its own approval.

## G11 on Unraid 7.4.1

**Private-template installation (2026-12-12).** With the maintainer's separate approval, the G11 template at `main` `482618a100dd9938f9249374ca0aba790eb4ccb5`, unchanged since the G11 merge (SHA-256 `8a198da4bacda96cfc51078352cfceddaa9d09488cf584f3c42789e876ca6d87`), was installed as a private user template on one Unraid 7.4.1 server, without Developer Mode, under the test name `Campertron-test` with an appdata folder of its own, then removed with everything it created. Before it, the server held no Campertron container, image, template or appdata folder, and nothing used ports 8790 or 8791.

- **The form.** Unraid showed Beam receiving with host port 8791, container port 8791, protocol tcp, the approved description and its Edit and Remove buttons, without the required mark that the Web UI port and both folders carry. Bridge networking, Privileged off, `--user 99:100`, `--web` and the WebUI link `http://[IP]:[PORT:8790]/` were as the template sets them.
- **With the Beam entry.** Unraid generated `-p '8790:8790/tcp' -p '8791:8791/tcp'`, with `--user 99:100` before the image and `--web` after it, and pulled the published image: `latest` resolved to the 0.6.1 index `sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c87f8544274fff8`, the linux/amd64 image `sha256:8fc1fdcc3256abd372c4281b5e571a8cd8106cfc870bd1a50027e4f5da2e93b5`, revision `72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e`. Docker bound host ports 8790 and 8791 to the container's 8790 and 8791. The container ran as UID 99 and GID 100 with no added capabilities, on the bridge network, with only its two folders mounted, and the new `config` and `cache` folders were owned by UID 99 and GID 100 with mode 0755 under a root:root parent. From another computer on the network, the web interface redirected `/` to its setup page, which loaded, and the log held the one-time setup code. Nothing in the container listened on 8791, so that computer's connection to it was refused; a temporary test listener on 8791 inside the container's network namespace, not Campertron, then received that computer's connection through the mapping. Stopping the container ended with exit code 0 and the log line "Web UI: stopped.", and Campertron had created no database or lock file.
- **With the Beam entry removed.** On a new installation form, Remove beside Beam receiving took the entry off at once, and Unraid generated only `-p '8790:8790/tcp'`, the command otherwise the same. Docker bound host port 8790 alone; the image still declared 8791/tcp, which published nothing, and the saved template held only the Web UI port and the two folders. The web interface again redirected to its setup page, and the log held a setup code. Another computer's connection to port 8791 was refused, and it stayed refused while a temporary test listener waited on 8791 inside the container, which a connection from inside the container's own network namespace reached. So without the mapping, other computers cannot reach a receiver.
- **With the Beam field blank.** As Unraid's rules predict, clearing the field did not leave Beam out: Unraid saved the entry with an empty value, generated `-p '8791:8791/tcp'` from its `Default`, and Docker bound host port 8791. Only Remove leaves the mapping out, as the README says.
- **Cleanup.** Each container was stopped by name and removed through Unraid's Docker page, the last time with its image, which the server had not held before. The test appdata folder, the saved templates and the private template were deleted after their paths and hashes were checked, and no test container, process, listener or shell was left running. Afterwards the server's containers, networks, images and volumes, its user templates, its update-status file and its Docker, WebGUI, cron and Community Applications settings matched the starting state.
- **Limits.** The test did not complete the setup or sign in, ran no search, Monitoring, campground-data refresh, Export, Import, image update or reinstallation, and started no Beam receiver and no Beam transfer. Campertron's database and Monitoring lock on Unraid's appdata path were not reached. These belong to Phases D and E.

## Maintenance

- Static validation: `python3 -I tools/validate.py`. The Validate workflow runs it on every pull request and on every push to `main`.
- The template is submitted only after Phases D and E, and only with the maintainer's explicit approval. Run the portal's Validate and Scan again after every meaningful change.
- Each Config element's text is its value, equal to its `Default` attribute: Unraid's current WebGUI source reads the text, Phase C's installation used it, and `tools/validate.py` keeps the two equal. The portal's review does not show the Config entries.
- `icon.svg` is a byte-for-byte copy of Campertron's approved icon, and `images/campertron.png` is rendered from it. Both are written by `python3 -I tools/render-icon.py PATH/TO/Campertron/assets/icon/campertron-icon.svg`, which refuses any other source:

| | |
|---|---|
| Source | `assets/icon/campertron-icon.svg` in Campertron, unchanged since commit `65abf5ad3ef23d1fe2c9778192a9ad3c460156e1`; 1,503 bytes; SHA-256 `0aaeaebc4a5d75c88f114d6433fcf167c2ff1c47a8cbcf6de2f0c3a4a5609bdb` |
| `icon.svg` | the same bytes |
| Renderer | rsvg-convert 2.63.4: `rsvg-convert --width 512 --height 512 --format png`, then only the IHDR, IDAT and IEND chunks kept |
| `images/campertron.png` | 512 by 512, 8-bit RGBA, transparent corners; 24,999 bytes; SHA-256 `af5156a98de24651fc0cc4012161b8bad0a1260299d98f5a61d1a682d65e642f` |
