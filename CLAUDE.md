# CLAUDE.md: campertron-unraid

## Purpose
The Unraid Community Applications template for Campertron (<https://github.com/ShaunAnthonyHathaway/Campertron>) and its directly related metadata, icons and documentation. Nothing else belongs here: no application code, no image builds, no Unraid plugin.

## Authoritative files
- `templates/campertron.xml`: the one Docker template.
- `ca_profile.xml`: the repository profile (root, non-empty `<Profile>`).
- `icon.svg`, `images/campertron.png`: Campertron's approved icon, copied and rendered only by `tools/render-icon.py`.
- `README.md`, `LICENSE` (MIT).
- `tools/validate.py`: Phase A static validation; `.github/workflows/validate.yml` runs it.
- The milestone's plan, decisions (UCA-D1 to UCA-D8) and gates are kept in Campertron's `docs/ai-context/unraid-ca-plan.md`. That file is the authority; don't duplicate it here.

## Current scope
- Static validation only. `--user 99:100` is provisional until runtime testing proves it.
- The template has not been submitted to Community Applications and is not listed there.
- Run `python3 -I tools/validate.py` before every commit; it must pass. Every change reaches `main` through a branch and a pull request.

## Each needs the maintainer's separate, explicit approval
Pulling or running the image (Phase B); anything on an Unraid server, including a private template or Developer Mode; the Community Applications portal (sign-in, Validate, Scan); the submission; a forum post; any repository setting, ruleset or branch protection; releases, Pages, packages, secrets or variables; any change to Campertron or its image. Never publish an image from here: the image is Campertron's.

## Facts that shape every change
- An installed container keeps its own saved template. A change here reaches only new installations, so every default must be right before the submission.
- Image updates are separate: Unraid compares the installed image's digest with `latest`'s when it checks for updates, and recreates the container from the saved template.
- The source category is `Tools:Utilities`; the Community Applications feed shows it normalized as `Tools-Utilities`.
- No secret variables, no Beam port, no host networking, no privileged mode, no Docker socket, no broad host mount, no fixed pool path.
- Never add private server details, secrets or personal contact information. Use they/them for people.
