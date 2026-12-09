# CLAUDE.md: campertron-unraid

## Purpose
The Unraid Community Applications template for Campertron (<https://github.com/ShaunAnthonyHathaway/Campertron>) and its directly related metadata, icons and documentation. Nothing else belongs here: no application code, no image builds, no Unraid plugin.

## Authoritative files
- `templates/campertron.xml`: the one Docker template.
- `ca_profile.xml`: the repository profile (root, non-empty `<Profile>`).
- `icon.svg`, `images/campertron.png`: Campertron's approved icon, copied and rendered only by `tools/render-icon.py`.
- `README.md`, `LICENSE` (MIT).
- `tools/validate.py`: static validation: Phase A's checks, Phase B's findings, and the Phase C and portal status the README records; `.github/workflows/validate.yml` runs it.
- The milestone's plan, decisions (UCA-D1 to UCA-D8) and gates are kept in Campertron's `docs/ai-context/unraid-ca-plan.md`. That file is the authority; don't duplicate it here.

## Current scope
- Phases A, B and C and the portal's Validate and Scan passed, as the README's Status and For maintainers sections record. Phases D and E are pending. The template has not been submitted to Community Applications and is not listed there.
- Run `python3 -I tools/validate.py` before every commit; it must pass. Every change reaches `main` through a branch and a pull request.

## Phase B: local runtime tests (2026-12-09)
- Image: the published `0.6.0` index `sha256:5d5dcad211729a990763395a4be3d97fdff3de055fdc3cdf02de4da255e94b58`, its linux/amd64 manifest `sha256:b2fe33009c22dc675e9a2a29439595bbeccc0a309426a33b10f74ab4230204fc`, revision `6384b218df6708f349a3fbeb58f7e8acf59684bf`, .NET 11.0.1. It ran on a local Docker host inside a contained network, and no traffic left the containment boundary.
- `--user 99:100` is suitable with a documented folder-ownership condition: `/config`, `/cache` and their existing contents must be writable by UID 99 and GID 100. It ran without problems with folders owned 99:100 at mode 0755, at mode 0777, and in an emulation of Unraid's parent-and-leaf layout with the leaves owned 99:100, not on Unraid itself. World-writable modes were not needed.
- Refused safely under 99:100: root-owned folders, folders owned by UID 1654, and files a UID-1654 run wrote. The image's own user, UID 1654, cannot use folders made for 99:100, so it is not preferable.
- `/cache` is needed by every search and by Monitoring, not only by a refresh.
- `PostArgs` `--web` started the web interface at runtime.
- No product defect was found, so no Campertron release is needed. Phase B itself ran nothing on Unraid or on FUSE.

## Phase C and the portal review (2026-12-09)
- Phase C installed the template (from before the Overview was shortened) as a private user template on an Unraid 7.4.1 server, without Developer Mode, then removed everything it created. Unraid placed `--user 99:100` before the image and `--web` after it. A fresh installation's `config` and `cache` folders were UID 99, GID 100, mode 0755, under a root:root parent with mode 0755, and the container started without any ownership repair.
- Phase C did not complete the setup or sign in, and ran no search, Monitoring, refresh, Export, Import, update or reinstallation. Those, with SQLite and the Monitoring lock on the FUSE appdata path, belong to Phases D and E.
- The portal's Validate passed its four checks and Scan its seven, with no warnings or errors; the review stopped at step 3 of 5, before Continue to Submit, and nothing was submitted. The review does not show `PostArgs`, `ExtraParams` or the Config entries, so their handling in the Community Applications feed stays unconfirmed.
- The portal requires the GitHub App "Unraid Community Apps" (organization `unraid`), installed only for this repository with Contents: read and Issues: write. Never uninstall it, widen its repositories or permissions, or otherwise change it without the maintainer's approval. No 2FA acknowledgement has been given yet; never open Submit just to look for it.
- The evidence is kept outside this repository. Campertron's record §GM is owed the account and is never written from here.

## Each needs the maintainer's separate, explicit approval
Pulling or running the image again; anything on an Unraid server, including Phases D and E, another private template or Developer Mode; the Community Applications portal (sign-in, Validate, Scan, Continue to Submit); any change to the Unraid Community Apps GitHub App; the submission; a forum post; any repository setting, ruleset or branch protection; releases, Pages, packages, secrets or variables; any change to Campertron or its image. Never publish an image from here: the image is Campertron's.

## Facts that shape every change
- An installed container keeps its own saved template. A change here reaches only new installations, so every default must be right before the submission.
- Image updates are separate: Unraid compares the installed image's digest with `latest`'s when it checks for updates, and recreates the container from the saved template.
- The source category is `Tools:Utilities`; the Community Applications feed shows it normalized as `Tools-Utilities`.
- The Overview is the maintainer's approved concise catalog text, five sentences that `tools/validate.py` requires word for word. Keep operational guidance (first start, UID 99 and GID 100, folder ownership and its correction, the Cache folder, Beam, secrets, PostArgs, updates) in the Config descriptions and the README, never in the Overview.
- No secret variables, no Beam port, no host networking, no privileged mode, no Docker socket, no broad host mount, no fixed pool path.
- Secret precedence, as Phase B ran it: a configured `smtpPasswordFile` or `tokenFile` is read before `CAMPERTRON_EMAIL_PASSWORD` or `CAMPERTRON_NTFY_TOKEN`, so an empty variable does not shadow it. Without a configured file, an empty `CAMPERTRON_EMAIL_PASSWORD` prevents the fallback to `smtpPassword`, and an empty `CAMPERTRON_NTFY_TOKEN` replaces the normal no-token state. Both refuse the test and stop Monitoring from starting, which is one reason the template defines no secret variable.
- Campertron's `docs/ai-context/unraid-ca-plan.md` states that precedence wrongly. Its correction is owed to Campertron's next records pull request (record §GM) and is never made from here.
- Each Config element's text equals its `Default` attribute: Unraid's current WebGUI source reads the element's text, Phase C's installation used it, and `tools/validate.py` keeps the two equal. The portal's review does not show the Config entries.
- Folder ownership guidance limits `chown -R 99:100` to Campertron's own appdata folder, never `/mnt/user/appdata` itself. Never suggest world-writable modes, root or privileged mode as a workaround.
- Never add private server details, secrets or personal contact information. Use they/them for people.
