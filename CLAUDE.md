# CLAUDE.md: campertron-unraid

## Purpose
The Unraid Community Applications template for Campertron (<https://github.com/ShaunAnthonyHathaway/Campertron>) and its directly related metadata, icons and documentation. Nothing else belongs here: no application code, no image builds, no Unraid plugin.

## Authoritative files
- `templates/campertron.xml`: the one Docker template.
- `ca_profile.xml`: the repository profile (root, non-empty `<Profile>`).
- `icon.svg`, `images/campertron.png`: Campertron's approved icon, copied and rendered only by `tools/render-icon.py`.
- `README.md`: the users' guide only (installation, defaults, first start, notes, updates, support). Keep validation history, evidence and maintenance detail out of it; `tools/validate.py` refuses them there.
- `docs/maintainers.md`: the maintainer record: Phases A to C, the portal review, the GitHub App, the secrets' precedence, the PostArgs caveat, the icons' provenance, G11 and its installation on Unraid, Phase D on Unraid, and the gates still ahead.
- `LICENSE` (MIT).
- `tools/validate.py`: static validation: Phase A's checks, Phase B's findings, the Phase C and portal status, G11's optional Beam port, Phase D's record, the README's users' guide and the record; `.github/workflows/validate.yml` runs it.
- The milestone's plan, decisions (UCA-D1 to UCA-D8) and gates are kept in Campertron's `docs/ai-context/unraid-ca-plan.md`. That file is the authority; don't duplicate it here.

## Current scope
- Phases A, B and C and the portal's Validate and Scan passed, as `docs/maintainers.md` records. G11 (2026-12-12) added the optional Beam receiving port; the portal's Validate and Scan and a private-template installation on Unraid 7.4.1 passed on it the same day. Phase D passed on that server on 2026-12-12 within its approved scope, and Campertron was left installed and running there for the maintainer's own use. Phase E is pending. The template has not been submitted to Community Applications and is not listed there.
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
- Phase C did not complete the setup or sign in, and ran no search, Monitoring, refresh, Export, Import, update or reinstallation. Those, with SQLite and the Monitoring lock on the FUSE appdata path, were left to Phases D and E; Phase D's section below says which ran.
- The portal's Validate passed its four checks and Scan its seven, with no warnings or errors; the review stopped at step 3 of 5, before Continue to Submit, and nothing was submitted. The review does not show `PostArgs`, `ExtraParams` or the Config entries, so their handling in the Community Applications feed stays unconfirmed.
- The portal requires the GitHub App "Unraid Community Apps" (organization `unraid`), installed only for this repository with Contents: read and Issues: write. Never uninstall it, widen its repositories or permissions, or otherwise change it without the maintainer's approval. No 2FA acknowledgement has been given yet; never open Submit just to look for it.
- The evidence is kept outside this repository. Campertron's record §GM is owed the account and is never written from here.

## G11: optional Beam receiving port (2026-12-12)
- The maintainer's decision: the Beam port is optional, never a required installation setting. It supersedes D188's required "Beam receive port" in Campertron's plan, whose correction belongs to Campertron's own records (its next record, §HF, also owes PR #255's completion) and is never made from here.
- The entry: "Beam receiving", Port, Target 8791, Default 8791, tcp, Display always, Required false, Mask false. Its description is the maintainer's approved text, word for word; `tools/validate.py` pins it. The Overview and every other default are unchanged.
- Unraid's rules (its WebGUI source): `Required` false only drops the field's `required` mark; a blank field takes the `Default`, so it still publishes 8791; only Remove leaves the mapping out. Never document a blank field as disabling Beam, never hide the entry (`Display` advanced) while it is published, and never empty its `Default` (Docker would pick a random host port).
- A port mapping makes a receiver reachable; Campertron listens on 8791 only while a receiver waits for its one transfer. Never describe the mapping as starting a receiver, and never give router-forwarding advice.
- The image is `0.6.1`, index `sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c87f8544274fff8`, revision `72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e`; the template keeps `:latest`. G11's approval covered pulling and running it once, contained, for this change only.
- With its own approval, the portal's Validate (four checks) and Scan (seven) passed on the G11 template at `main` `2af8030` on 2026-12-12, with no warnings, errors or duplicates; the review stopped at step 3 of 5, nothing was submitted, and the GitHub App was unchanged. The response still carries no Config entry, so it shows nothing about the Beam port itself.
- With its own approval, the G11 template was installed as a private user template on an Unraid 7.4.1 server on 2026-12-12, then removed with everything it created, the pulled image included. With the Beam entry, Unraid generated `-p '8790:8790/tcp' -p '8791:8791/tcp'` and the mapping carried another computer's connection to a temporary test listener on the container's 8791; with Remove, only `-p '8790:8790/tcp'`, and 8791 stayed refused from another computer even with that listener; with the field cleared, Unraid still published 8791 from the `Default`. The image was 0.6.1 at revision `72b4f3d`, and the container ran as UID 99 and GID 100. No setup, sign-in, search, Monitoring, Beam receiver or Beam transfer ran: those belong to Phases D and E.

## Phase D on Unraid (2026-12-12)
- With its own approval, Phase D installed the G11 template at `main` `b3f7c7e` on the Unraid 7.4.1 server under the template's own name, `Campertron`, with every default, and validated it in real operation: the maintainer's setup and sign-in; the database's preparation, SQLite (WAL, `integrity_check` ok) and the Monitoring lock through the FUSE appdata path; a real search; Monitoring, its notifications only to a loopback sink, with a second `--monitor` refused; Export and Import, with damaged and out-of-date packages refused; a Beam receive from another computer through host port 8791; a Beam send to a temporary receiver through a published host port; and a changed Beam host port (9791, then 8791 again).
- No campground-data refresh ran, no email or real ntfy notification was sent, and nothing of Phase E ran. The maintainer's own Windows receive and known-bad-password test are their report. The setup code, the password and the pairing codes were typed only by the maintainer and are never recorded.
- Campertron stays installed and running on the server by design, as the maintainer's own installation: the container `Campertron`, host ports 8790 and 8791, `/mnt/user/appdata/campertron/config` and `…/cache`, its saved template and the pulled image. Never stop, edit, recreate or remove it, delete its appdata, or remove its saved template or image without the maintainer's approval. Phase E's plan must account for it: a separate test installation, or a backup of its appdata and saved template first, and a usable installation with the maintainer's settings at the end.
- Campertron's own records are owed Phase D's account and are never written from here.

## Each needs the maintainer's separate, explicit approval
Pulling or running the image again; anything on an Unraid server, including Phase E, another private template, Developer Mode, and any change to the Campertron installation kept there; the Community Applications portal (sign-in, Validate, Scan, Continue to Submit); any change to the Unraid Community Apps GitHub App; the submission; a forum post; any repository setting, ruleset or branch protection; releases, Pages, packages, secrets or variables; any change to Campertron or its image. Never publish an image from here: the image is Campertron's.

## Facts that shape every change
- An installed container keeps its own saved template. A change here reaches only new installations, so every default must be right before the submission.
- Image updates are separate: Unraid compares the installed image's digest with `latest`'s when it checks for updates, and recreates the container from the saved template.
- The source category is `Tools:Utilities`; the Community Applications feed shows it normalized as `Tools-Utilities`.
- The Overview is the maintainer's approved concise catalog text, five sentences that `tools/validate.py` requires word for word. Keep operational guidance (first start, UID 99 and GID 100, folder ownership and its correction, the Cache folder, Beam, secrets, updates) in the Config descriptions and the README, never in the Overview.
- No secret variables, no port beyond TCP 8790 (required) and TCP 8791 (optional), no host networking, no privileged mode, no Docker socket, no broad host mount, no fixed pool path.
- Secret precedence, as Phase B ran it: a configured `smtpPasswordFile` or `tokenFile` is read before `CAMPERTRON_EMAIL_PASSWORD` or `CAMPERTRON_NTFY_TOKEN`, so an empty variable does not shadow it. Without a configured file, an empty `CAMPERTRON_EMAIL_PASSWORD` prevents the fallback to `smtpPassword`, and an empty `CAMPERTRON_NTFY_TOKEN` replaces the normal no-token state. Both refuse the test and stop Monitoring from starting, which is one reason the template defines no secret variable.
- Campertron's `docs/ai-context/unraid-ca-plan.md` states that precedence wrongly. Its correction is owed to Campertron's next records pull request (record §GM) and is never made from here.
- Each Config element's text equals its `Default` attribute: Unraid's current WebGUI source reads the element's text, Phase C's installation used it, and `tools/validate.py` keeps the two equal. The portal's review does not show the Config entries.
- Folder ownership guidance limits `chown -R 99:100` to Campertron's own appdata folder, never `/mnt/user/appdata` itself. Never suggest world-writable modes, root or privileged mode as a workaround.
- Never add private server details, secrets or personal contact information. Use they/them for people.
