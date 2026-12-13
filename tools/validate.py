#!/usr/bin/env python3
"""Static validation of the Campertron Unraid Community Applications template repository: Phase A's checks, Phase
B's findings, the Phase C and portal status, G11's optional Beam receiving port, Phase D's and Phase E's records, the
submission's, and the listing's with the milestone's closeout.

It checks the repository's files, the template's and the profile's fields and safety boundaries, the icons' identity,
and the facts the documents state. The README is the users' guide: it must give the installation, the defaults, the
first start, the Beam, network, backup and ownership guidance, and no internal validation detail. docs/maintainers.md is
the maintainer record: Phase B's folder-ownership condition, the secrets' precedence, the PostArgs caveat, Phase C's
result on the tested Unraid 7.4.1 server, the portal's Validate and Scan, the GitHub App the portal requires, G11, Phase
D's operational validation and Phase E's lifecycle on that server, the submission, the listing, the Official Container
designation request and the milestone's closeout; the README installs from the Apps tab and links the listing. The
Overview must be the maintainer's approved concise catalog text, word for word, and the Beam port's description G11's
approved text.
The `-p` arguments are derived with Unraid's own rules (an empty field takes its Default; only a removed entry publishes
nothing). It reads files only: standard library only, no network, no Docker, no Unraid and no Community Applications
portal. Run from anywhere:
    python3 -I tools/validate.py [--root PATH]
Exit 0 when every check passes, 1 otherwise; each line names its check.
"""
import argparse
import hashlib
import os
import re
import struct
import sys
import zlib
import xml.etree.ElementTree as ET

REPO = "ShaunAnthonyHathaway/campertron-unraid"
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
CAMPERTRON = "https://github.com/ShaunAnthonyHathaway/Campertron"
IMAGE = "ghcr.io/shaunanthonyhathaway/campertronconsole:latest"
APPDATA = "/mnt/user/appdata/campertron/"
# The public catalog's page (2026-12-13): its canonical address and the store path the portal's dashboard gives
LISTING = "https://ca.unraid.net/apps/campertron-0z9097h0yswtsh"

RECORD = "docs/maintainers.md"  # the maintainer record: the history and evidence the users' README leaves out
EXPECTED_FILES = {
    ".gitignore", ".github/workflows/validate.yml", "CLAUDE.md", "LICENSE", "README.md", "ca_profile.xml",
    "icon.svg", "images/campertron.png", "templates/campertron.xml", "tools/render-icon.py", "tools/validate.py",
    RECORD,
}
LOCAL_JUNK = {".DS_Store", "Thumbs.db"}  # the .gitignore's names: never part of the repository
STARTER_EXAMPLES = {"templates/example-app.xml", "plugins/example-plugin.xml"}
SELF = "tools/validate.py"  # holds the patterns below, so the content scans skip it

# Campertron's approved canonical icon, assets/icon/campertron-icon.svg (unchanged since Campertron's 65abf5ad), and
# its 512 by 512 rendering by tools/render-icon.py (rsvg-convert 2.63.4, only IHDR, IDAT and IEND kept)
ICON_SVG_SHA256 = "0aaeaebc4a5d75c88f114d6433fcf167c2ff1c47a8cbcf6de2f0c3a4a5609bdb"
ICON_PNG_SHA256 = "af5156a98de24651fc0cc4012161b8bad0a1260299d98f5a61d1a682d65e642f"
PNG_SIZE = 512

TEMPLATE_FIELDS = {
    "Name": "Campertron",
    "Repository": IMAGE,
    "Registry": f"{CAMPERTRON}/pkgs/container/campertronconsole",
    "Network": "bridge",
    "Shell": "bash",
    "Privileged": "false",
    "Support": f"{CAMPERTRON}/issues",
    "Project": CAMPERTRON,
    "Category": "Tools:Utilities",  # the source value; the feed shows it normalized as Tools-Utilities
    "WebUI": "http://[IP]:[PORT:8790]/",
    "TemplateURL": RAW + "templates/campertron.xml",
    "Icon": RAW + "images/campertron.png",
    "ExtraParams": "--user 99:100",  # Phase B: suitable with the folder-ownership condition the documents state
    "PostArgs": "--web",
}
TEMPLATE_ELEMENTS = set(TEMPLATE_FIELDS) | {"Overview", "Config"}
CONFIG_ATTRIBUTES = {"Name", "Target", "Default", "Mode", "Description", "Type", "Display", "Required", "Mask"}
CONFIG = {
    "config.port": {"Name": "Web UI port", "Target": "8790", "Default": "8790", "Mode": "tcp", "Type": "Port",
                    "Required": "true"},
    # G11 (2026-12-12): optional, not required; shown on the basic form (Display always) with its Remove button
    "config.beam": {"Name": "Beam receiving", "Target": "8791", "Default": "8791", "Mode": "tcp", "Type": "Port",
                    "Required": "false"},
    "config.settings": {"Name": "Settings folder", "Target": "/config", "Default": APPDATA + "config", "Mode": "rw",
                        "Type": "Path", "Required": "true"},
    "config.cache": {"Name": "Cache folder", "Target": "/cache", "Default": APPDATA + "cache", "Mode": "rw",
                     "Type": "Path", "Required": "true"},
}
CONFIG_COMMON = {"Display": "always", "Mask": "false"}
# Unraid's rules (webgui Helpers.php xmlToVar and xmlToCommand, branch 7.3 and master): a Port entry on bridge becomes
# -p 'HOST:TARGET/MODE', HOST being the field's value or, when it is empty, the Default; a removed entry becomes nothing
UNRAID_PORTS = {
    "as installed": ["8790:8790/tcp", "8791:8791/tcp"],
    "with the Beam entry removed": ["8790:8790/tcp"],
    "with the Beam field left blank": ["8790:8790/tcp", "8791:8791/tcp"],  # blank is not omitted: the Default applies
}
DESCRIPTION_LIMIT = 300  # characters: room for Phase B's ownership sentence without overloading the installation form
OWNERSHIP = {  # Phase B: --user 99:100 needs the folder and what it already holds writable by UID 99 and GID 100
    "UID 99": r"\bUID 99\b",
    "GID 100": r"\bGID 100\b",
    "writability": r"\bwritable\b",
    "the existing contents": r"\bexisting contents\b",
}
CACHE_USE = {  # Phase B: every search and Monitoring write the cache, not only a refresh
    "config.cache-searches-monitoring": ("searches and Monitoring depend on it", r"\b[Ss]earches and Monitoring\b"),
    "config.cache-refresh": ("a refresh uses it", r"\brefresh\b"),
    "config.cache-space": ("the approximate free space a refresh needs", r"\b(approximately|about) 1\.15 GB\b"),
}
CACHE_ONLY_REFRESH = re.compile(  # the Phase A wording that called /cache only a refresh's temporary data
    r"\btemporary refresh data\b|\ba refresh's temporary data\b"
    r"|(?<!not )\bonly (for|by|during|used by) (a |the )?(campground-data )?refresh", re.I)
DESCRIPTION_FORBIDDEN = re.compile(  # no shell command or internal test identifier on the installation form
    r"\b(chown|chmod|sudo|mkdir|setfacl|docker)\b|\bPhase [A-G]\b|\b(UA|NC|RL|E|N|X)\d+\b|§")
DESCRIPTIONS = {  # by Target: Phase B's descriptions, kept exactly, since they carry the operational guidance
    "8790": "Port for Campertron's plain-HTTP Web interface. Keep it on a trusted home network and never forward it "
            "from the router.",
    "/config": "Persistent settings, searches, notification history, Web-password records and keys, and installed "
               "campground data. The folder and its existing contents must be writable by UID 99 and GID 100. "
               "Back it up.",
    "/cache": "Cached campground and campsite responses, plus temporary campground-data refresh files. Searches and "
              "Monitoring require this folder and its existing contents to be writable by UID 99 and GID 100. "
              "A refresh needs approximately 1.15 GB of free space.",
    # G11: the maintainer's approved wording, kept word for word
    "8791": "Allows other computers on your home network to send Campertron settings to this installation. The "
            "receiver listens only during a transfer session and stops after one transfer or a timeout. Not needed "
            "for normal Campertron use.",
}
# The maintainer's approved catalog Overview (2026-12-09): these five sentences, kept exactly. The operational guidance
# an earlier, longer Overview carried stays in the Config descriptions and the README (README_GUIDANCE below).
OVERVIEW_SENTENCES = (
    "Campertron monitors Recreation.gov for campsites matching your searches and can notify you by email or ntfy when "
    "one becomes available.",
    "Its Web interface lets you configure searches and notifications, run searches, view results and control "
    "Monitoring.",
    "Settings and cached data are stored in mapped appdata folders for container updates and recreation.",
    "The Web interface uses plain HTTP and should remain on your trusted home network.",
    "Campertron is not affiliated with or endorsed by Recreation.gov.",
)
OVERVIEW = " ".join(OVERVIEW_SENTENCES)
OVERVIEW_LIMIT = 600  # characters: the catalog summary stays concise
OVERVIEW_FACTS = {
    "what it does": r"\bmonitors Recreation\.gov for campsites\b",
    "its searches": r"\bsearches\b",
    "email": r"\bemail\b",
    "ntfy": r"\bntfy\b",
    "its notifications": r"\bnotifications\b",
    "its results": r"\bresults\b",
    "Monitoring": r"\bMonitoring\b",
    "the Web interface": r"\bWeb interface\b",
    "the mapped appdata folders": r"\bmapped appdata folders\b",
    "plain HTTP": r"\bplain HTTP\b",
    "the trusted home network": r"\btrusted home network\b",
    "the non-affiliation": r"\bnot affiliated with or endorsed by Recreation\.gov\b",
}
OVERVIEW_FORBIDDEN = (r"\bHTTPS\b|internet|automatic|\btested\b|\bapproved\b|\blisted\b|\bofficial\b|\bsecure\b"
                      r"|\bchown\b|\bchmod\b|\bPhase [A-G]\b")
OVERVIEW_EXCLUDED = {  # each its own named check: what the concise Overview leaves to the descriptions and the README
    "template.overview-no-old-text": ("text of the earlier, longer Overview", re.compile(
        r"\bwatches Recreation\.gov\b|\bcampsites that match\b|\bThis container runs\b|\bsettings and searches\b"
        r"|\bshould stay on\b|\bforward\w*\b|\bSettings folder\b|\bCache folder\b|\bcampground data\b"
        r"|\bcampsite responses\b|\btemporary files\b|\bcontainer runs as\b|\bexisting contents\b"
        r"|\banother container user\b|\bREADME\b|\badditional port\b|\bconfigure yourself\b", re.I)),
    "template.overview-no-setup-code": ("first-start setup instructions", re.compile(
        r"\bsetup code\b|\bone-time\b|\bcontainer log\b|\bfirst start\b|\bpassword\b|\bWebUI\b", re.I)),
    "template.overview-no-uid-gid": ("the container's UID or GID", re.compile(
        r"\bP?[UG]ID\b|\b99\s*:\s*100\b|--user\b|\bnobody\b|\b(user|group) (99|100)\b", re.I)),
    "template.overview-no-ownership": ("folder ownership or its repair", re.compile(
        r"\bchown\b|\bchmod\b|\bown(er|ers|ership|ed)\b|\bcorrect(ed|ion|ing)?\b|\brepair\w*\b|\bwritable\b"
        r"|\bpermissions?\b", re.I)),
    "template.overview-no-beam": ("Beam", re.compile(r"\bBeam\b|\b8791\b", re.I)),
    "template.overview-no-refresh-space": ("a refresh or its space", re.compile(
        r"\brefresh\w*\b|\b\d+(\.\d+)?\s*[KMGT]i?B\b|\b(free|disk) space\b|\bstag(e|ed|es|ing)\b|\btemporary\b", re.I)),
    "template.overview-no-status": ("a test, validation, submission or release status", re.compile(
        r"\btest(s|ed|ing)?\b|\bvalidat\w*\b|\bscan(s|ned|ning)?\b|\bsubmi(t|ts|tted|ssion|ssions)\b|\blist(ed|ing)\b"
        r"|\bportal\b|\bpass(ed|es)?\b|\bverified\b|\bproven\b|\bpending\b|\bPhase [A-G]\b|\bgates?\b|\bUCA-D\d"
        r"|§|\bv?\d+\.\d+\.\d+\b|\breleases?\b|\broadmap\b|\bmilestone\b", re.I)),
}
PROFILE = {"Icon": RAW + "icon.svg", "WebPage": f"https://github.com/{REPO}"}
PROFILE_ELEMENTS = {"Profile", "Icon", "WebPage"}

# The README (G11, 2026-12-12): a short users' guide. Its history and evidence moved, unchanged, to the RECORD.
USER_TEMPLATE = "/boot/config/plugins/dockerMan/templates-user/campertron.xml"  # Unraid's user-template folder
README_FACTS = {
    "the template's path": r"templates/campertron\.xml",
    "the image": re.escape(IMAGE),
    "the project": re.escape(CAMPERTRON) + r"\b",
    "the support link": re.escape(CAMPERTRON + "/issues"),
    # "not listed", the private template's download and Add Container until 2026-12-13: Campertron was then listed,
    # so the README installs from the Apps tab (readme.installation) and gives no private template
    # (readme.no-private-template)
    "the listing": re.escape(f"]({LISTING})"),
    "the Apps tab": r"\*\*Apps\*\* tab\b",
    "plain HTTP": r"\bplain HTTP\b",
    "the trusted network": r"\btrusted home network\b",
    "no forwarding of either port": r"\bNever forward port 8790 or 8791 from your router\b",
    "the moving latest tag": r"moving `latest` tag",
    "only new installations": r"reaches only new installations",
    "how to report": r"\bReport a problem at\b",
    "the maintainer record": re.escape(f"]({RECORD})"),
}
README_HEADINGS = ["# Campertron for Unraid", "## Installation", "## Default configuration", "## First start",
                   "## Important notes", "## Updates", "## Support", "## License"]  # in this order; ### may follow any
README_LIMIT = 8000  # characters: the README stays a short guide, not an engineering record
PRIVATE_TEMPLATE = re.compile(  # the installation before the listing: a downloaded private user template
    r"templates-user|\bdockerMan\b|\b(curl|wget)\b|\bprivate (user )?template\b|\buser templates\b"
    r"|" + re.escape(RAW + "templates/campertron.xml"), re.I)
README_INTERNAL = re.compile(  # what belongs to the RECORD or nowhere, never to the users' guide
    r"\bPhases?\s+[A-G]\b|\bportal\b|\bValidate\b|\bScan\b|\bGitHub App\b|\b2FA\b|\btwo-factor\b|\bOpenID\b"
    r"|\bmoderat\w*|\bsubmi(t|ts|tted|tting|ssion|ssions)\b|\bapprov\w*|\bG1\d\b|\bD1\d\d\b|\bUCA-D\d|§"
    r"|\b[0-9a-f]{40}\b|\b[0-9a-f]{64}\b|\bsha256:|\bSHA-256\b|\bvalidat\w*|\btools/|\brender-icon\b|\brsvg\b|\bIHDR\b"
    r"|\bparser\b|\bPostArgs\b|\bExtraParams\b|\bsmtpPasswordFile\b|\btokenFile\b|\bCAMPERTRON_\w+|\bshadow\w*"
    r"|\bprecedence\b|\b\d+ checks\b|\bnegative controls?\b|\bevidence\b|\btested\b|\bverified\b", re.I)
README_SECTIONS = {  # (heading, label, patterns): each pattern must match in that section
    # the listing (2026-12-13): Unraid's documentation installs from the Apps tab with Install; the form applies with
    # Apply
    "readme.installation": ("## Installation", "the catalog page, the Apps tab, a search for Campertron, Install, "
                            "Remove beside Beam receiving and Apply", [
        re.escape(f"]({LISTING})"), r"\bopen the \*\*Apps\*\* tab\b", r"\bsearch for Campertron\b",
        r"\btile or information panel\b[^\n]*\*\*Install\*\*",
        r"\*\*Remove\*\* beside \*\*Beam receiving\*\*[^\n]*\*\*Apply\*\*"]),
    "readme.default-configuration": ("## Default configuration", "the defaults, the Web UI port required and the Beam "
                                     "receiving port optional", [
        r"(?m)^\| Image \| `" + re.escape(IMAGE) + r"` \|",
        r"(?m)^\| Web UI port \| TCP 8790 \| Required\.",
        r"(?m)^\| Beam receiving \| TCP 8791 \| Optional\.[^\n]*\bhome network\b[^\n]*\bNot needed for normal use\.",
        r"(?m)^\| Settings folder \| `" + re.escape(APPDATA) + r"config`, mapped to `/config` \|[^\n]*\bBack it up\.",
        r"(?m)^\| Cache folder \| `" + re.escape(APPDATA) + r"cache`, mapped to `/cache` \|",
        r"(?m)^\| Container user \| `--user 99:100` in \*\*Extra Parameters\*\* \|",
        r"(?m)^\| Post Arguments \| `--web` \|", r"(?m)^\| Network \| bridge \|"]),
    "readme.first-start": ("## First start", "the setup code in the Logs, the WebUI and a password", [
        r"\*\*Logs\*\*", r"\bsetup code\b", r"\b30 minutes\b", r"\*\*WebUI\*\*", r"\bchoose a password\b",
        r"\bsign in\b"]),
    "readme.beam-optional": ("## Important notes", "that Beam receiving is optional, left out with Remove, not by "
                             "clearing its field, and that everything else works without it", [
        r"\*\*Remove\*\* beside \*\*Beam receiving\*\*", r"\bClearing the field is not enough\b[^\n]*\bdefault, 8791\b",
        r"\bWithout the mapping\b[^\n]*\beverything else works\b"]),
    "readme.beam-short-lived": ("## Important notes", "that the mapping only makes a receiver reachable, and a "
                                "receiver listens only for one transfer of at most 10 minutes, with a pairing code "
                                "and a confirmation", [
        r"\bmapping only makes a receiver reachable\b[^\n]*\bstarts nothing\b",
        r"\breceiver listens only while\b[^\n]*\bone transfer\b[^\n]*\b10 minutes\b[^\n]*\bpairing code\b[^\n]*"
        r"\bconfirm"]),
    "readme.beam-network": ("## Important notes", "the trusted home network, no forwarding of 8791, and the "
                            "server's address and host port", [
        r"\btrusted home network\b", r"\bNever forward port 8790 or 8791\b",
        r"\bUnraid server's address\b[^\n]*\bhost port, 8791 unless you changed it\b"]),
    "readme.backup": ("## Important notes", "to back up the Settings folder", [
        r"\bBack up your settings\b[^\n]*\bSettings folder\b"]),
}
# Any document: what an optional, short-lived Beam port must never be described as, judged by claimed()
BEAM_MISCLAIMS = {
    "docs.no-router-forwarding": ("router-forwarding advice", re.compile(
        r"\b(forward\w*|port[- ]forward\w*|open\w*|expos\w*)\b(?:[^.]|\.(?=\S))*?\b(router|internet|WAN)\b"
        r"|\b(router|internet|WAN)\b(?:[^.]|\.(?=\S))*?\b(forward\w*|open\w*|expos\w*)\b", re.I)),
    "docs.no-always-on-receiver": ("a receiver that a port mapping starts or keeps listening", re.compile(
        r"\breceiver\b[^.]*\b(always|continuously|permanently|constantly|all the time|at all times|around the clock)\b"
        r"|\b(always|continuously|permanently|constantly|at all times)\b[^.]*\b(listen\w*|receiv\w*)\b"
        r"|\b(mapping|publish\w*|port)\b[^.]*\b(starts?|activates?|enables?|turns? on|launches?)\b[^.]*\breceiver\b",
        re.I)),
    "docs.no-blank-omits": ("that a blank port field leaves the mapping out", re.compile(
        r"\b(clear\w*|empt\w*|blank)\b[^.;:]*\b(field|value|port)\b[^.;:]*\b(disabl\w*|omit\w*|remov\w*|turns? off"
        r"|leaves? (it |the mapping )?out|unpublish\w*)\b", re.I)),  # within one clause
    "docs.exposed-not-published": ("that a declared (exposed) port is published", re.compile(
        r"\b(EXPOSE|expos(es|ed|ing))\b[^.]*\bpublish(es|ed)?\b", re.I)),
}
STALE_BEAM = re.compile(  # the template before G11: Beam receiving not configured, its port not added
    r"\b(Receiving settings by Beam|Beam receiving|receiving by Beam)\b[^.]*\b(is not|isn't) (configured|supported"
    r"|available)\b|\btemplate does not add\b|\bno Beam port\b", re.I)
RECORD_SECRETS = {  # Phase B's secret precedence, as the RECORD states it
    "a configured file read first": r"(password or token file|smtpPasswordFile|tokenFile)[^\n]*\bis read before\b",
    "an empty variable not shadowing a file": r"\bempty variable (does not|doesn't|never) shadow",
    "the email fallback an empty variable stops":
        r"\bempty `?CAMPERTRON_EMAIL_PASSWORD`?[^.]*\b(prevents|stops|blocks)\b[^.]*\bfallback\b[^.]*smtpPassword",
    "the ntfy no-token state an empty variable replaces":
        r"\bempty `?CAMPERTRON_NTFY_TOKEN`?[^.]*\breplaces\b[^.]*\b(without a token|no-token)",
    "the refused test and Monitoring's start":
        r"\btest\b[^.]*\brefused\b[^.]*\bMonitoring (does not|doesn't|cannot|can't) start",
    "the reason for no secret variable": r"\breason\b[^.]*\btemplate defines no (secret|password or token) variable",
}
CHOWN = "chown -R 99:100 " + APPDATA.rstrip("/")  # the one ownership correction the README may give
NEGATION = re.compile(r"\b(not|no|never|without|pending|until|unless|yet|only|cannot|before)\b|n't\b", re.I)
CLAIMS = {
    # "a listing, submission or approval" until 2026-12-12, then "a listing" until 2026-12-13, when the catalog listed
    # Campertron (record.listing-published records it). What stays unproven: the Official Container designation, which
    # issue #210 only requested, and an installation from the listing, which nobody has made here
    "the Official Container designation granted": re.compile(
        r"\b(is|are|now|been|was|were|got)\s+(marked |flagged |designated )?(as )?official\b"
        r"|\bOfficial( Container)? (badge|designation|flag|ribbon)\b[^.]*\b(granted|given|awarded|applied|received"
        r"|added|approved|shown)\b"
        r"|\b(granted|awarded|received|given|got|earned)\b[^.]*"
        r"\bOfficial( Container)? (badge|designation|flag|ribbon)\b", re.I),
    "an installation from the listing": re.compile(
        r"\b(installed|reinstalled)\b[^.]*\bfrom (the |its )?(public )?(Community Applications )?(listing|catalog)\b"
        r"|\b(maintainer|they) (has|have) (now )?installed\b", re.I),
    # "Unraid, portal, Validate, Scan or FUSE success" is superseded: Phase C and the portal's Validate and Scan passed.
    # What stays forbidden is judged by docs.no-later-phase-claim, docs.no-fuse-claim, docs.no-untested-claims,
    # docs.no-portal-postargs-claim and the first claim here.
    "installed templates that update themselves": re.compile(
        r"\b(existing|installed)\b[^.]*\b(update|refresh|change|follow)\w*\b[^.]*"
        r"\b(automatic\w*|by itself|themselves|on (its|their) own)"
        r"|\btemplate (changes?|updates?|edits?)\b[^.]*\b(reach|apply|update|change|follow)\w*\b[^.]*"
        r"\b(existing|installed)\b", re.I),
    "image updates that apply template changes": re.compile(
        r"\b(image updates?|updating the image|a new image)\b[^.]*"
        r"\b(also )?(appl(y|ies)|brings?|picks? up|installs?)\b[^.]*\b(new|changed|latest|updated) "
        r"(template|defaults?)", re.I),
}
# The checks Phase B added judge a match by the negation in it or just before it, not anywhere in its sentence
LOCAL_NEGATION = re.compile(r"\b(not|no|never|neither|nor|without|cannot|avoid|pending|yet|until)\b|n't\b", re.I)
PROSE_NEGATION = re.compile(r"\b(not|no|never|neither|nor|without|cannot|avoid)\b|n't\b", re.I)
WITHIN = r"(?:[^.]|\.(?=\S))*?"  # lazily, within one sentence: a period inside a version such as 7.4.1 does not end it


def sentence_re(pattern, flags=0):
    """The checks added for Phase C and the portal review: each [^.]* is WITHIN, so a claim is judged with its nearest
    words and a version number does not end its sentence."""
    return re.compile(pattern.replace("[^.]*", WITHIN), flags)


LATER_CLAIMS = {  # each its own named check
    # supersedes docs.no-phase-c-claim: Phase C passed (2026-12-09), Phases D and E (2026-12-12). Phase F, the last
    # Validate and Scan, and Phase G, the submission (the names of Campertron's plan), ran on 2026-12-12, but whether
    # they passed is the plan's to record: this repository describes them in plain words and never names them passed
    "docs.no-later-phase-claim": ("Phase F or G passed", sentence_re(
        r"\b(Phases? [FG]|Phases [A-E] and [FG])\b(?: and [FG]\b)?[^.]*\b(passed|passes|succeeded|complete|completed"
        r"|done|verified|proven|finished)\b|\b(passed|completed|finished|succeeded)\s+(the\s+)?(Phases? [FG]"
        r"|Phases [A-E] and [FG])\b", re.I)),
    "docs.no-fuse-claim": ("FUSE tested or working", re.compile(
        r"\bFUSE\b[^.]*\b(passed|tested|works|worked|verified|proven|compatible|supported|safe|confirmed)\b"
        r"|\b(tested|verified|proven|works|worked)\b[^.]*\bFUSE\b", re.I)),
    "docs.no-fresh-ownership-claim": ("a new installation's folder ownership proven", re.compile(
        r"\b(fresh|new)\b[^.]*\b(installations?|install|folders?)\b[^.]*"
        r"\b(proven|verified|confirmed|tested|guaranteed|known to)\b"
        r"|\bUnraid (creates|gives|sets)\b[^.]*\b(99:100|UID 99|nobody)\b", re.I)),
    "docs.chown-not-universal": ("every new installation needing the ownership correction", re.compile(
        r"\b(every|each|all|any)\b[^.]*\b(fresh|new)\b[^.]*\binstall\w*\b[^.]*\b(needs?|requires?|must)\b"
        r"|\b(needs?|requires?)\b[^.]*\bchown\b[^.]*\b(every|each|all|any)\b[^.]*\b(fresh|new)\b"
        r"|\balways\b[^.]*\bchown\b|\bchown\b[^.]*\b(first|before) (the|its|every) (first )?start", re.I)),
    # Phase C and the portal review (2026-12-09): the claims their record must not grow into
    "docs.no-fresh-chown-claim": ("a fresh installation needing the ownership correction", sentence_re(
        r"\b(fresh|new)\b[^.]*\binstall\w*\b[^.]*\b(required|needed|needs|requires|had to|must)\b[^.]*"
        r"\b(`?chown`?|ownership (repair|correction)|manual)\b"
        r"|\b(required|needed)\b[^.]*\bchown\b[^.]*\b(fresh|new)\b", re.I)),
    "docs.no-portal-problem-claim": ("a warning or an error in Validate or Scan", sentence_re(
        r"\b(Validate|Scan|portal|review)\b[^.]*\b(reported|showed|gave|found|raised|had|returned|produced)\b[^.]*"
        r"\b(a|an|one|two|three|\d+|some|several) (warnings?|errors?)\b"
        r"|\b(warnings?|errors?)\b[^.]*\b(appeared|were reported|was reported)\b[^.]*\b(Validate|Scan|portal|review)\b",
        re.I)),
    "docs.no-portal-postargs-claim": ("that the portal showed or proved PostArgs", sentence_re(
        r"\b(portal|Validate|Scan|review|payload)\b[^.]*\b(shows?|showed|shown|displays?|displayed|lists?|listed"
        r"|reported|proved|proves|proven|confirmed|confirms|verified|verifies|demonstrated|accepted|accepts|preserved"
        r"|kept)\b[^.]*\bPost ?Arg(ument)?s\b"
        r"|\bPost ?Arg(ument)?s\b[^.]*\b(shown|displayed|listed|reported|proven|confirmed|verified|accepted|preserved)"
        r"\b[^.]*\bby (the )?(portal|Validate|Scan|review)\b", re.I)),
    # "opening an issue" until 2026-12-13: the app then opened one, #11, its submission-status issue (record.app-issue),
    # so only more than one stays forbidden
    "docs.no-app-overreach": ("the GitHub App on every repository, with other permissions, or opening more than one "
                              "issue", sentence_re(
        r"\b(installed|access|available)\b[^.]*\b(for|to|on) (all|every|any)( of (the|my|your|its))? repositor(y|ies)\b"
        r"|\bAll repositories\b|\bContents: (write|read and write|admin)\b|\bIssues: (read|admin|none)\b(?! and write)"
        r"|\b(app|It)\b[^.]*\b(created|opened|filed|posted)\b[^.]*\b(two|three|several|some|many|multiple|other"
        r"|[2-9]|\d{2,}) issues\b")),
}
# Phase C, scoped to the tested server: what it did not run must not be claimed in a sentence about Phase C. Since
# Phase D (2026-12-12) ran the setup, sign-in, a search, Monitoring, Export and Import there, and Phase E (2026-12-12)
# an image update, a reinstallation and the saved template's behavior, a sentence about Unraid must not claim only
# what none of them ran: a campground-data refresh, or an upgrade to a newer version (Phase E re-pulled 0.6.1)
PHASE_C_SCOPE = sentence_re(r"\bPhase C\b")
UNRAID_SCOPE = sentence_re(r"\bUnraid\b")
UNRUN_SUBJECTS = (r"(setup|set-up|sign[- ]?in|signed in|search(es)?|Monitoring|refresh\w*|Export|Import"
                  r"|image updates?|reinstall\w*|saved[- ]template\w*)")
UNRUN_ON_UNRAID = r"(refresh\w*|upgrade\w*)"


def unrun_claim(subjects):
    """Lazy: a claim is judged with its nearest subject, so a later negation cannot hide it."""
    return sentence_re(
        rf"\b{subjects}\b[^.]*\b(passed|succeeded|completed|worked|verified|proven|done|tested|ran"
        rf"|successful(ly)?)\b"
        rf"|\b(completed|finished|tested|verified|passed|ran)\b[^.]*\b{subjects}\b", re.I)


UNRUN_CLAIM, UNRUN_CLAIM_UNRAID = unrun_claim(UNRUN_SUBJECTS), unrun_claim(UNRUN_ON_UNRAID)
RECORD_STATUS = {  # Phase C and the portal review (2026-12-09): each requirement's patterns all on one RECORD line
    "record.status-a-b-passed": ("that Phase A's static validation and Phase B's contained runtime testing passed",
                                 [[r"\bPhase A\b", r"\bstatic validation\b", r"\bpassed\b"],
                                  [r"\bPhase B\b", r"\bcontained runtime testing\b", r"\bpassed\b"]]),
    "record.phase-c-passed": ("that Phase C's private-template testing passed on the tested Unraid 7.4.1 server",
                              [[r"\bPhase C\b", r"\bprivate-template testing\b", r"\bUnraid 7\.4\.1\b",
                                r"\bpassed\b"]]),
    # Phase D (2026-12-12): passed within its approved scope, the installation kept until Phase E removed it
    "record.phase-d-passed": ("that Phase D passed on the Unraid 7.4.1 server within its approved scope, without a "
                              "refresh, and the installation was kept until Phase E removed it",
                              [[r"^- \*\*Phase D\*\*", r"\bUnraid 7\.4\.1\b", r"\bpassed on 2026-12-12 within its "
                                r"approved scope\b", r"\bno campground-data refresh\b",
                                r"\bleft installed and running\b", r"\buntil Phase E removed it\b"]]),
    # Phase E (2026-12-12): passed, with a same-image update, then the installation removed at the maintainer's request
    "record.phase-e-passed": ("that Phase E passed on the Unraid 7.4.1 server, its image update a re-pull of the same "
                              "0.6.1 image, and the installation then removed",
                              [[r"^- \*\*Phase E\*\*", r"\bUnraid 7\.4\.1\b", r"\bpassed on 2026-12-12\b",
                                r"\bre-pulled the same published 0\.6\.1 image\b", r"\bremoval keeping appdata\b",
                                r"\bPrevious Apps\b", r"\bport conflict\b", r"\bpermission mismatch\b",
                                r"\bremoved with everything it created\b"]]),
    "record.fresh-ownership": ("the fresh folders on the tested Unraid 7.4.1 server: a root:root parent, the config "
                               "and cache folders UID 99 and GID 100, all mode 0755",
                               [[r"\bOn the tested Unraid 7\.4\.1 server\b", r"\bfresh\b",
                                 r"\bparent folder\b[^.]*\broot:root\b",
                                 r"\b`?config`? and `?cache`? folders\b[^.,]*\bUID 99\b[^.,]*\bGID 100\b,? (all )?with "
                                 r"mode 0755\b"]]),
    "record.fresh-no-chown": ("that the fresh installation started without a manual chown",
                              [[r"\bfresh container started without a manual `chown`"]]),
    "record.chown-migration": ("that the ownership correction is for folders from a manual installation or UID 1654",
                               [[r"\bmanual Docker installation\b", r"\bUID 1654\b", r"\bwrong owner\b"]]),
    "record.portal-status": ("that Validate passed all four checks and Scan all seven, with no warnings or errors",
                             [[r"\bValidate passed all four checks\b", r"\bScan passed all seven checks\b",
                               r"\bno warnings or errors\b"]]),
    "record.portal-review": ("the portal review: OpenID Connect, the public URL, one pullable Docker application, no "
                             "duplicate, Review step 3 of 5, Continue to Submit not clicked, 0 of 0, no draft",
                             [[r"\bOpenID Connect\b", r"\bpublic URL\b", r"\bone Docker application\b", r"\bpullable\b",
                               r"\bno duplicate\b", r"\bstep 3 of 5\b", r"\bwithout Continue to Submit\b",
                               r"\b0 of 0\b", r"\bno draft\b", r"\bnothing became public\b"]]),
    "record.phase-c-limits": ("what Phase C did not do: setup, sign-in, a real search, Monitoring, a refresh, Export, "
                              "Import, an update, a reinstallation, a saved-template test",
                              [[r"\bPhase C did not\b", r"\bsetup\b", r"\bsign in\b", r"\bno real search\b",
                                r"\bMonitoring\b", r"\brefresh\b", r"\bExport\b", r"\bImport\b", r"\bimage update\b",
                                r"\breinstallation\b", r"\bsaved-template test\b"]]),
    "record.github-app": ("the GitHub App: Unraid Community Apps by the organization unraid, only for this repository, "
                          "Contents: read and Issues: write, one submission-status issue, kept installed, a wider "
                          "permission approved first",
                          [[r"\bUnraid Community Apps\b", r"\borganization `unraid`", rf"\bonly for `{REPO}`",
                            r"\bContents: read\b", r"\bIssues: write\b",
                            # "no issue so far" until 2026-12-13, when it opened #11 (record.app-issue)
                            r"\bopened one issue, #11, the submission-status issue it updates in place\b",
                            r"\bstays installed\b",
                            r"\b[Rr]emoving it\b", r"\bwider permission\b[^.]*\bapproval\b"]]),
    "record.github-app-undisclosed": ("that neither the public help nor the audit disclosed the app requirement",
                                      [[r"\bNeither\b[^.]*\bpublic help\b[^.]*\bnor\b[^.]*\b(disclosed|mentioned)\b"]]),
    "record.2fa-acknowledgement": ("that no 2FA acknowledgement appeared up to the submission at step 4 of 5, or was "
                                   "given",
                                   [[r"\b2FA acknowledgement\b", r"\bstep 4 of 5\b", r"\bsubmission was made\b",
                                     r"\b(none has been|not (yet )?been) given\b"]]),
    # the submission (2026-12-12): once, auto-approved; listed with the next catalog build (2026-12-13)
    "record.submission-status": ("the submission once, after Validate and Scan at the final revision, submission 1133 "
                                 "auto-approved, and Campertron listed with the next catalog build",
                                 [[r"^- \*\*Submission\*\*, once, of this repository\b", r"\bmade on 2026-12-12\b",
                                   r"\bfinal revision\b", r"\bsubmission 1133\b", r"\bauto-approved\b",
                                   r"\bappeared in the catalog with the next Community Applications build\b"]]),
    # the listing and the request (2026-12-13): published; the Official Container designation requested, pending
    "record.status-listing": ("the listing published at the build of 2026-12-13 at its URL, from the repository named "
                              "Campertron, equal to this repository; the designation requested in #210 and pending",
                              [[r"^- \*\*Listing\*\*: published\b", r"\b00:13:46 UTC\b", re.escape(f"<{LISTING}>"),
                                r"\brepository named `Campertron`",
                                r"\bequals this repository's template and profile\b"],
                               [r"^- \*\*Official Container designation\*\*: requested once, on 2026-12-13\b",
                                r"#210\b", r"\bpending: not granted, optional, and no part of the milestone\b"]]),
}
RECORD_STALE = {  # the status before Phase C, the portal review, its G11 re-run, the G11 installation on Unraid,
    # Phase D, Phase E, the submission and the listing: none may come back, in the README or the RECORD
    "record.no-phase-c-pending": ("Phase C pending", sentence_re(
        r"\bPhase C\b[^.]*\b(pending|not yet|later|to come|still to)\b|\(Phase C( and later)?\)")),
    "record.no-unraid-untested": ("Unraid testing pending or never done", sentence_re(
        r"\b(never|not yet|not been|hasn't been|has not been|have not been|haven't been)\b[^.]*\b(tested|run|installed"
        r"|tried)\b[^.]*\bon (an |the )?Unraid\b|\b[Tt]esting on (an |the )?Unraid( server)? is (still )?pending\b"
        r"|\bUnraid testing\b[^.]*\b(pending|not (yet )?(begun|started|run))\b|\buntested on Unraid\b")),
    "record.no-expected-ownership": ("a fresh installation's ownership only expected or unverified", sentence_re(
        r"\b(expected|assumed|presumed|should|likely|probably)\b[^.]*\b(create|creates)\b[^.]*"
        r"\b(folders?|owned|99|UID)\b"
        r"|\bnot (yet )?verified\b[^.]*\b(Unraid|ownership|folders?)\b|\bnot expected to need\b")),
    "record.no-unrun-portal": ("Validate or Scan not run, or left to decide", sentence_re(
        r"\b(Validate|Scan)\b[^.]*\bnot (yet )?(been )?run\b|\bnever (been )?run\b[^.]*\b(Validate|Scan)\b"
        r"|\b(Validate|Scan)\b[^.]*\b(will|would) decide\b|\b(Validate|Scan)\b[^.]*\b(pending|still to (come|run))\b")),
    "record.no-g11-portal-pending": ("the portal's Validate and Scan still to run on the G11 template", sentence_re(
        r"\b(Validate|Scan)\b[^.]*\b(are|is) (still )?to (run|be run)( again)?\b[^.]*\bG11\b"
        r"|\bG11\b[^.]*\b(Validate|Scan)\b[^.]*\b(are|is) (still )?to (run|be run)\b|\brun again on the G11 template\b")),
    # Phase D (2026-12-12): ran, with a Beam receive through the template's port from another computer
    "record.no-phase-d-pending": ("Phase D still pending, or receiving by Beam through the template's port untested",
                                  sentence_re(
        r"\bPhase D\b (is|are|stays?|remains?) (still )?(pending|to come|ahead)\b"
        r"|\bPhases D and E\b[^.]*\b(pending|ahead|restarted from a fresh installation)\b"
        r"|\b[Rr]eceiving by Beam\b[^.]*\b(still|yet) untested\b")),
    # Phase E (2026-12-12): passed, then the installation was removed at the maintainer's request
    "record.no-phase-e-pending": ("Phase E still pending or ahead", sentence_re(
        r"\bPhase E\b[^.]*\b(is|are|stays?|remains?) (still )?(pending|to come|ahead)\b"
        r"|^Phase E, the lifecycle\b")),  # the old gate's item: sentences() splits "1." from it
    "record.no-kept-installation": ("Campertron still installed and running on the server", sentence_re(
        r"\bCampertron (stays|remains|is still) installed\b|\bkeeps Campertron installed\b"
        r"|\bmust account for that installation\b")),
    # the submission (2026-12-12): made once and auto-approved
    "record.no-submission-pending": ("the repository not submitted, or the submission still ahead", sentence_re(
        r"\b(has|have|had) not (yet )?been submitted\b|\bnot (yet )?submitted to Community Applications\b"
        r"|\bnever (been )?submitted\b|\b[Tt]he submission\b[^.]*\b(is|stays?|remains?) (still )?(pending|ahead"
        r"|to come)\b|\bsubmission comes only after\b|^The submission, once, of this repository\b"
        r"|^Validate and Scan once more after the last template commit\b|\bDon't open Submit\b")),
    "record.no-g11-unraid-pending": ("the G11 template still to be installed on Unraid", sentence_re(
        r"\bG11 template\b[^.]*\b(is|are) (still |yet )?to be installed\b|\b(still|yet) to be installed on (an )?Unraid\b"
        r"|\bG11 template installed as a private template on Unraid\b|\bG11 template\b[^.]*\bnot (yet )?(been )?installed\b")),
    # the listing (2026-12-13): published, and the README installs from the Apps tab
    "record.no-listing-pending": ("Campertron not yet listed, or the README still on the private template", sentence_re(
        r"\bCampertron is (still )?not (yet )?listed\b|\bnot listed in the catalog yet\b"
        r"|\bnot yet listed in Unraid's Community Applications\b|\bcan't install it from the \*\*Apps\*\* tab yet\b"
        r"|\buntil then Campertron is not listed\b|\bis submitted and auto-approved but not yet listed\b"
        r"|\bstill describes the private template\b|\bUntil it is, install the template as a private template\b")),
}
RECORD_DENIALS = {  # judged like LATER_CLAIMS, on the README's and the RECORD's sentences
    "record.github-app-undisclosed": ("that public help or the audit disclosed the app requirement", sentence_re(
        r"\b(public help|help pages?|documentation|docs|audit\w*)\b[^.]*\b(disclosed|discloses|mentioned|mentions"
        r"|documented|documents|described|lists|listed|states|stated)\b[^.]*\b(app|requirement|prerequisite)\b", re.I)),
    "record.2fa-acknowledgement": ("a 2FA acknowledgement given", sentence_re(
        r"\b(2FA|two-factor)\b[^.]*\backnowledg\w*\b[^.]*\b(was |has been |were )?(given|made|completed|submitted|sent"
        r"|accepted|done|provided)\b|\backnowledg\w*\b[^.]*\b(2FA|two-factor)\b[^.]*\b(was|has been|were) (given|made"
        r"|completed|submitted|sent|accepted|provided)\b", re.I)),
}
RECORD_FACTS = {  # moved from the README with G11, unchanged
    # "not submitted" until 2026-12-12: submitted once and auto-approved; "not listed" until 2026-12-13
    "the submission": r"\bsubmitted to Community Applications once, on 2026-12-12, and auto-approved\b",
    "the listing": r"\blisted in the public catalog since the catalog build of 2026-12-13\b",
    "the milestone complete": r"\bCommunity Applications milestone is complete in this repository\b",
    "Phase B's local runtime testing": r"\bPhase B\b[^\n]*\blocal Docker host\b[^\n]*\bnot on Unraid\b",
    # Phase C and the portal review superseded "Unraid testing pending" and "Validate and Scan not run": RECORD_STATUS.
    # Phase D ran the database and the Monitoring lock on the FUSE path, not a refresh (docs.no-fuse-claim still
    # refuses a general claim about FUSE)
    "a refresh on FUSE not tested": r"\brefresh\b[^\n]*\bFUSE\b[^\n]*\bnot tested\b",
    "the moving latest tag": r"moving `latest` tag",
    "two separate mechanisms": r"two separate mechanisms",
    "the digest comparison": r"compares the installed image's digest with `latest`",
    "the saved template kept": r"keeps its own saved template settings",
    "only new installations": r"reaches only new installations",
    "secrets omitted": r"Secrets are intentionally omitted",
}
RECORD_G11 = {  # G11 (2026-12-12): each requirement's patterns all on one RECORD line
    "record.g11-approval": ("G11's approval and what it does not cover",
                            [[r"\*\*Approval \(2026-12-12\)\.\*\*", r"\bapproved G11\b",
                              r"\bdoes not cover the portal, the submission, an Unraid server, Phases D and E\b"]]),
    "record.g11-decision": ("that the Beam port is optional, superseding D188's required port",
                            [[r"\bBeam port is optional, not a required installation setting\b",
                              r"\bsupersedes D188\b"]]),
    "record.g11-wording": ("the approved Beam description, word for word",
                           [[r"^> " + re.escape(DESCRIPTIONS["8791"]) + "$"]]),
    "record.g11-entry": ("the Beam entry's attributes",
                         [[r"`Target` 8791", r"`Default` 8791", r"`Mode` tcp", r"`Display` always", r"`Required` false"]]),
    "record.g11-semantics": ("Unraid's rules: Required only marks the field, a blank field takes the Default, Remove "
                             "omits the mapping, an empty Default would publish a random host port",
                             [[r"`Required` false only removes the browser's `required` mark\b"],
                              [r"\bblank field does not omit the mapping\b", r"\bDefault\b", r"`8791:8791/tcp`"],
                              [r"\bRemove leaves the entry out\b", r"\bno `-p` argument for 8791\b"],
                              [r"\bempty `Default`[^\n]*`-p ':8791/tcp'`[^\n]*\brandom host port\b"]]),
    "record.g11-image": ("the verified 0.6.1 image: its index, revision and release",
                         [[r"`0\.6\.1`, `0\.6` and `latest`", r"sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c8"
                           r"7f8544274fff8"], [r"\brevision `72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e`"],
                          [r"\brelease 479468453, Latest, immutable\b"]]),
    # The portal's re-run on the G11 template (2026-12-12): Validate and Scan passed at the G11 merge, nothing submitted
    "record.g11-portal": ("the portal's Validate and Scan on the G11 template: four and seven checks passed with no "
                          "warnings or errors at the G11 merge, stopped at step 3 of 5, nothing submitted",
                          [[r"\*\*Portal re-run on the G11 template \(2026-12-12\)\.\*\*", r"\bseparate approval\b",
                            r"\bValidate passed its four checks again\b", r"\bScan passed all seven checks again\b",
                            r"\bno warnings or errors\b", r"`2af803044ea4f130a6a78348768467a1c59ddaa6`",
                            r"\bno Config entry\b", r"\bstep 3 of 5, without Continue to Submit\b",
                            r"\b0 of 0 before and after\b"]]),
    # The G11 template's private-template installation on Unraid 7.4.1 (2026-12-12): with the Beam entry, removed and
    # blank, then removed with everything it created; no setup, Monitoring or Beam transfer
    "record.g11-unraid": ("the G11 template's installation on Unraid 7.4.1: its approval, both ports with the Beam "
                          "entry, 8790 alone after Remove, 8791 still published from a blank field, the cleanup and "
                          "the limits",
                          [[r"\*\*Private-template installation \(2026-12-12\)\.\*\*", r"\bseparate approval\b",
                            r"\bprivate user template on one Unraid 7\.4\.1 server\b", r"\bwithout Developer Mode\b",
                            r"\bremoved with everything it created\b"],
                           [r"^- \*\*With the Beam entry\.\*\*", r"`-p '8790:8790/tcp' -p '8791:8791/tcp'`",
                            r"sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c87f8544274fff8",
                            r"`72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e`", r"\bUID 99 and GID 100\b",
                            r"\bnot Campertron\b", r"\bexit code 0\b"],
                           [r"^- \*\*With the Beam entry removed\.\*\*", r"\bonly `-p '8790:8790/tcp'`",
                            r"\bstayed refused\b", r"\bother computers cannot reach a receiver\b"],
                           [r"^- \*\*With the Beam field blank\.\*\*", r"`-p '8791:8791/tcp'` from its `Default`",
                            r"\bOnly Remove leaves the mapping out\b"],
                           [r"^- \*\*Cleanup\.\*\*", r"\bwith its image\b", r"\bmatched the starting state\b"],
                           [r"^- \*\*Limits\.\*\*", r"\bdid not complete the setup or sign in\b",
                            r"\bno Beam receiver and no Beam transfer\b", r"\bPhases D and E\b"]]),
}
RECORD_PHASE_D = {  # Phase D on Unraid 7.4.1 (2026-12-12): each requirement's patterns all on one RECORD line
    "record.phase-d-approval": ("Phase D's approval, the template at b3f7c7e, and the installation kept for the "
                                "maintainer's use",
                                [[r"\*\*Approval and scope \(2026-12-12\)\.\*\*", r"\bseparate approval\b",
                                  r"`b3f7c7ecc811d09448e04b366ec7dc9ae3868716`",
                                  r"`8a198da4bacda96cfc51078352cfceddaa9d09488cf584f3c42789e876ca6d87`",
                                  r"\bwithout Developer Mode\b", r"\bstay installed and running\b",
                                  r"\bno campground-data refresh\b"]]),
    "record.phase-d-installation": ("the installation: both ports, the 0.6.1 image, UID 99 and GID 100, no repair",
                                    [[r"^- \*\*Installation\.\*\*", r"`-p '8790:8790/tcp' -p '8791:8791/tcp'`",
                                      r"sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c87f8544274fff8",
                                      r"`72b4f3d6842d369ffdcd3ca5c4ce86cb5c614c1e`", r"\bUID 99 and GID 100\b",
                                      r"\bnot privileged\b", r"\bwithout any ownership repair\b"]]),
    "record.phase-d-setup": ("the setup by the maintainer, and their own tests as their report",
                             [[r"^- \*\*Setup and sign-in\.\*\*", r"\bnever seen or recorded\b",
                               r"\breported that both passed\b", r"\bnot what the other computer showed\b"]]),
    "record.phase-d-sqlite": ("the database prepared and checked on the FUSE appdata path",
                              [[r"^- \*\*Database and SQLite on the FUSE appdata path\.\*\*", r"\bFUSE mount\b",
                                r"\bWAL\b", r"`integrity_check`"]]),
    "record.phase-d-search": ("a search saved, reloaded and run",
                              [[r"^- \*\*Search\.\*\*", r"\bafter a reload\b", r"\b393 openings\b"]]),
    "record.phase-d-beam-receive": ("a Beam receive from another computer through host port 8791",
                                    [[r"^- \*\*Beam receive through host port 8791\.\*\*",
                                      r"\banother computer\b", r"\bno Docker-internal address\b",
                                      r"\bnothing was written before the confirmation\b", r"\bone transfer\b"]]),
    "record.phase-d-export-import": ("Export, damaged and stale packages refused, and Import",
                                     [[r"^- \*\*Export and Import\.\*\*", r"\brefused as damaged\b",
                                       r"\bNothing was imported\b", r"\bbackup set\b"]]),
    "record.phase-d-monitoring": ("Monitoring to a loopback sink, its lock through FUSE, a second monitor refused",
                                  [[r"^- \*\*Monitoring and its lock\.\*\*", r"\bloopback ntfy sink\b",
                                    r"\bno email and no real ntfy server\b", r"\bthrough the FUSE mount\b",
                                    r"\balready monitoring this settings folder\b", r"\bStop released the lock\b"]]),
    "record.phase-d-beam-send": ("a Beam send from the installation through a published host port",
                                 [[r"^- \*\*Beam send from Unraid\.\*\*", r"\bhost port 18791\b",
                                   r"\bnever a container address\b", r"\bmaintainer typed the pairing codes\b"]]),
    "record.phase-d-port": ("the changed Beam host port: 9791 published, 8791 refused, then 8791 restored",
                            [[r"^- \*\*Changed Beam host port\.\*\*", r"`-p '9791:8791/tcp'`",
                              r"\bCould not connect to the receiver\b", r"\bEdit restored 8791\b"]]),
    "record.phase-d-final": ("the test data removed and Campertron kept installed and running with the defaults at "
                             "the end of Phase D, until Phase E removed it",
                             [[r"^- \*\*Test data and the final state\.\*\*",
                               r"\bAt the end of Phase D, Campertron stayed installed and running\b",
                               r"\bPhase E later removed it\b",
                               r"\bhost ports 8790 and 8791\b", r"`/mnt/user/appdata/campertron/config`",
                               r"\bmatched the starting state\b",
                               r"\bno test container, listener, process or shell\b"]]),
    "record.phase-d-limits": ("Phase D's limits: the maintainer's report, no refresh, a loopback sink, Phase E's part",
                              [[r"^- \*\*Limits\.\*\*", r"\btheir own report\b", r"\bNo campground-data refresh ran\b",
                                r"\bloopback sink\b", r"\bbelong to Phase E\b"]]),
}
RECORD_PHASE_E = {  # Phase E on Unraid 7.4.1 (2026-12-12): each requirement's patterns all on one RECORD line
    "record.phase-e-approval": ("Phase E's approval, the template at 6f72592, Unraid's own WebGUI, and the removal the "
                                "maintainer asked for",
                                [[r"\*\*Approval and scope \(2026-12-12\)\.\*\*", r"\bseparate approval\b",
                                  r"\bPhase E ran the lifecycle\b", r"`6f725923f0d88046cdd529ad52a8e9e20264c768`",
                                  r"`8a198da4bacda96cfc51078352cfceddaa9d09488cf584f3c42789e876ca6d87`",
                                  r"\bUnraid's own WebGUI\b", r"\basked for the installation to be removed\b"]]),
    "record.phase-e-report": ("the maintainer's Linux and Windows testing, as their report only",
                              [[r"^- \*\*The maintainer's report\.\*\*",
                                r"\bLinux and Windows computers in every combination they tested\b",
                                r"\bThat is their report\b", r"\bno individual scenario beyond it\b"]]),
    "record.phase-e-backup": ("a verified backup before the destructive steps, kept on the server and deleted",
                              [[r"^- \*\*Backup\.\*\*", r"\bverified\b", r"\b403 entries\b",
                                r"\bnever left the server\b", r"\bdeleted at the end\b"]]),
    "record.phase-e-restart": ("stop, start and restart through the Docker page",
                               [[r"^- \*\*Stop, start and restart\.\*\*", r"\bexit code 0\b",
                                 r"\bUID 99 and GID 100\b", r"\bno setup code\b"]]),
    "record.phase-e-recreation": ("a recreation by Edit and Apply with the same command",
                                  [[r"^- \*\*Recreation\.\*\*", r"`-p '8790:8790/tcp' -p '8791:8791/tcp'`",
                                    r"\bonly in Unraid's `DateInstalled`"]]),
    "record.phase-e-update": ("the image update: the digest compared, nothing pulled, the same 0.6.1 image, no upgrade",
                              [[r"^- \*\*Image update\.\*\*", r"\bdigest\b",
                                r"sha256:61f32d4afc3219bc905baef44dc281a03917ba872637655d2c87f8544274fff8",
                                r"\b0 B\b", r"\bsame published 0\.6\.1 image\b",
                                r"\bnot an upgrade to a newer version\b", r"\bno test image was published\b"]]),
    "record.phase-e-saved-template": ("the saved template kept its values against a changed source, never fetched, "
                                      "while a new installation saw the change",
                                      [[r"^- \*\*The saved template\.\*\*", r"\bharmless change\b",
                                        r"\bkept the saved template's own values\b", r"\b0 requests\b",
                                        r"\bnew installation sees the changed source\b"]]),
    "record.phase-e-beam-port": ("the Beam host port kept through the removal and the reinstallation",
                                 [[r"^- \*\*The Beam host port\.\*\*", r"`-p '9791:8791/tcp'`",
                                   r"\bkept 9791 through the removal and the reinstallation\b", r"\brestored 8791\b"]]),
    "record.phase-e-removal": ("removal keeping appdata, with 'also remove image' unticked",
                               [[r"^- \*\*Removal keeping appdata\.\*\*", r"\bticked by default, unticked\b",
                                 r"\bimage, the saved template and the appdata folder stayed\b"]]),
    "record.phase-e-previous-apps": ("the reinstallation from Previous Apps with the saved values",
                                     [[r"^- \*\*Reinstallation from Previous Apps\.\*\*", r"\bReinstall\b",
                                       r"\bsaved values\b", r"\bwithout a new setup code\b"]]),
    "record.phase-e-persistence": ("the data identical after every step, the database intact, no sign-in",
                                   [[r"^- \*\*Persistence\.\*\*", r"\bidentical to their state before Phase E\b",
                                     r"`integrity_check`", r"\bNobody signed in during Phase E\b"]]),
    "record.phase-e-port-conflict": ("the port conflict refused, Docker's lost network and its recovery by recreation, "
                                     "not a defect of Campertron or the template",
                                     [[r"^- \*\*Port conflict\.\*\*", r"\bserver's loopback\b",
                                       r"\baddress already in use\b", r"\bnothing in appdata changed\b",
                                       r"`docker create`", r"\bDocker 29\.8\.2\b",
                                       r"\bonly a recreation\b", r"\bnot a defect of Campertron or the template\b"]]),
    "record.phase-e-permission": ("the permission mismatch on a separate test installation, refused, then corrected",
                                  [[r"^- \*\*Permission mismatch\.\*\*", r"\bseparate test installation\b",
                                    r"\bexit\w* with code 1\b", r"\bWeb\.keys can't be created or written\b",
                                    r"\bown folder only\b", r"\buntouched\b"]]),
    "record.phase-e-removed": ("the final removal: container, image, saved template, appdata and backup, nothing left",
                               [[r"^- \*\*Final removal\.\*\*", r"\bwith the image\b",
                                 r"\bRemove from Previous Apps\b", r"\bbackup were deleted\b",
                                 r"\bNo test container, listener, process, file or shell was left\b",
                                 r"\bmatched\b", r"`campertron-pt242`"]]),
    "record.phase-e-limits": ("Phase E's limits: no upgrade between versions, no refresh, Docker's behavior on one "
                              "server, the maintainer's report",
                              [[r"^- \*\*Limits\.\*\*", r"\bnot an upgrade between versions\b",
                                r"\bNo campground-data refresh ran in Phase D or E\b", r"\bone server\b",
                                r"\btheir own report\b"]]),
    # what remains moved to RECORD_CLOSEOUT (record.gates-pending until Phase E, record.gates-remaining until the
    # submission, record.gates-after-submission until the listing)
}
RECORD_SUBMISSION = {  # the submission (2026-12-12): each requirement's patterns all on one RECORD line
    "record.submission-approval": ("the submission's approval: one final Validate and Scan, the listing review, one "
                                   "submission and read-only checks, and what it did not cover",
                                   [[r"\*\*Approval and scope \(2026-12-12\)\.\*\*", r"\bcombined task\b",
                                     r"\bone final Validate and Scan\b", r"\bthe submission of this repository once\b",
                                     r"\bread-only checks\b", r"\bnot cover a resubmission or a second submission\b",
                                     r"\bGitHub App\b", r"\bunexpected legal, account or permission acknowledgement\b",
                                     r"\bforum post or announcement\b"]]),
    "record.submission-revision": ("the final revision 211889a with the template unchanged since the G11 merge, read "
                                   "by the scan after the merge",
                                   [[r"^- \*\*Final revision\.\*\*", r"`211889aaff86f18e913b29572ca095f89521cddb`",
                                     r"`8a198da4bacda96cfc51078352cfceddaa9d09488cf584f3c42789e876ca6d87`",
                                     r"\bafter that merge\b", r"\bunchanged after the submission\b"]]),
    "record.submission-checks": ("the final Validate's four checks and Scan's seven, without warnings, errors or "
                                 "duplicates, and no Config entry shown",
                                 [[r"^- \*\*Validate and Scan\.\*\*", r"\bValidate passed its four checks\b",
                                   r"\bScan passed all seven checks\b", r"\bno warnings, errors or duplicates\b",
                                   r"\bpullable\b", r"`Tools:Utilities`", r"\bno Config entry\b"]]),
    "record.submission-listing-review": ("the icons, blocked in the wizard, byte-identical through the catalog's "
                                         "proxy; the links; no duplicate",
                                         [[r"^- \*\*Listing review\.\*\*", r"\bContent-Security-Policy\b",
                                           r"\bbyte-identical\b", r"\blinks all answered\b",
                                           r"\bno duplicate\b"]]),
    "record.submission-made": ("the submission: step 4 of 5 without a 2FA acknowledgement or new agreement, one click, "
                               "submission 1133 auto_approved",
                               [[r"^- \*\*Submission\.\*\*", r"\bstep 4 of 5\b", r"\bno 2FA acknowledgement\b",
                                 r"\bno checkbox or new agreement\b", r"\bclicked once\b", r"\bsubmission 1133\b",
                                 r"`auto_approved`"]]),
    "record.submission-after": ("exactly one entry in My submissions, no app visible yet, no issue",
                                [[r"^- \*\*Afterwards\.\*\*", r"\bexactly one entry\b",
                                  r"\bno app visible in Community Applications yet\b", r"\bno issue\b"]]),
    # as it stood at the submission, with what the listing later settled
    "record.submission-limits": ("at the submission: not yet listed, the catalog build not awaited, moderation "
                                 "unknown, the feed's handling unconfirmed until the listing, nothing resubmitted",
                                 [[r"^- \*\*Status and limits, at the submission\.\*\*", r"\bnot yet listed\b",
                                   r"\bdid not wait for\b", r"\bnot known\b",
                                   r"\bunconfirmed until the listing existed\b",
                                   r"\bcarries them as the template has them\b", r"\bNothing was resubmitted\b"]]),
}
RECORD_CLOSEOUT = {  # the listing, the request and the closeout (2026-12-13): each requirement's patterns on one line
    "record.display-name": ("the repository name changed to Campertron by Edit details, the submission unchanged",
                            [[r"^- \*\*Display name \(2026-12-12\)\.\*\*", r"\bseparate approval\b",
                              r"\bEdit details\b", r"\bto `Campertron`", r"\brepository URL unchanged\b",
                              r"\bRepository details saved\b", r"\bsubmission 1133 still `auto_approved`",
                              r"\bstill one entry\b",
                              r"\bNothing was submitted again\b"]]),
    "record.listing-published": ("the listing published by the build of 2026-12-13 at its URL, its page and Install",
                                 [[r"^- \*\*Publication \(2026-12-13\)\.\*\*", r"\b00:13:46 UTC\b",
                                   re.escape(f"<{LISTING}>"), r"\bCampertron for Unraid\b", r"\banswers signed out\b",
                                   r"\bDocker app from Campertron\b", r"\bTools > Utilities\b",
                                   r"\bInstall button\b"]]),
    "record.listing-fields": ("the listing's fields equal to the template and the profile, the icons byte-identical, "
                              "and the Post Arguments in the feed but on no panel of the page",
                              [[r"^- \*\*The listing's fields\.\*\*", re.escape(f"`{IMAGE}`"),
                                r"`--user 99:100` as `ExtraParams`", r"`--web` as `PostArgs`",
                                r"\bfour Config entries, in order with every attribute, description and value\b",
                                r"`Tools-Utilities`", r"`ca_profile\.xml`'s profile text\b", r"\bbyte-identical\b",
                                r"\bno panel shows the Post Arguments\b"]]),
    "record.listing-dashboard": ("the dashboard, read only: submission 1133 auto_approved, one app visible, no notice",
                                 [[r"^- \*\*The dashboard\.\*\*", r"\bRead-only\b",
                                   r"\bsubmission 1133 `auto_approved`",
                                   r"\bone app, visible in Community Applications\b", r"\bno notice\b"]]),
    "record.app-issue": ("the GitHub App's submission-status issue #11, its stale count, left alone",
                         [[r"^- \*\*The GitHub App's issue\.\*\*", r"\bissue #11\b", r"\bupdates in place\b",
                           r"\b0 apps visible\b", r"\bno action required\b", r"\b00:15:39 UTC\b",
                           r"\bleft open and unanswered\b"]]),
    "record.listing-installation": ("how the Apps tab installs a listing, and no installation from it made or observed",
                                    [[r"^- \*\*Installation from the listing\.\*\*", r"`makeXML`",
                                      r"\bNo installation from the listing has been made or observed\b",
                                      r"\bintends to install Campertron themselves\b"]]),
    "record.readme-moved": ("the README moved to the Apps tab, the private template's download dropped",
                            [[r"^- \*\*The README \(2026-12-13\)\.\*\*", r"\bApps tab\b",
                              r"\bprivate template's download was dropped\b"]]),
    "record.official-request": ("the one approved request, #210, pending and optional, nothing changed for it, no "
                                "follow-up without approval",
                                [[r"^- \*\*Official Container designation request \(2026-12-13\)\.\*\*",
                                  r"\bseparate approval\b", r"`unraid/community\.applications` #210\b",
                                  r"\bnot through any template field\b", r"\bopen with no reply\b",
                                  r"\bpending, not granted\b", r"\boptional and blocks nothing\b",
                                  r"\bneeds new approval\b"]]),
    "record.milestone-complete": ("the milestone complete, with what was completed and no moderation question open",
                                  [[r"^\*\*Assessment \(2026-12-13\)\.\*\*",
                                    r"\bmilestone is complete in this repository\b"],
                                   [r"^- \*\*Completed\.\*\*", r"\(Phase A\)", r"\(Phase B\)", r"\(Phase C and G11\)",
                                    r"\(Phase D\)", r"\(Phase E\)", r"\btheir report\b", r"\bsubmission, 1133\b",
                                    r"\bauto-approval\b", r"`Campertron`", r"\bpublic listing\b"],
                                   [r"^- \*\*No moderation question open\.\*\*"]]),
    "record.closeout-remaining": ("what remains: #210, the maintainer's own installation, Campertron's records, and "
                                  "posts or submissions only with approval",
                                  [[r"^1\. The Official Container designation request, #210\b", r"\bpending\b",
                                    r"\bread-only\b"],
                                   [r"^2\. The maintainer's own installation from the listing\b", r"\bnot claimed\b"],
                                   [r"^3\. Campertron's own records\b", r"\bnever written from here\b",
                                    r"\bDocker guide\b"],
                                   [r"^4\. A forum topic\b", r"\bresubmission\b", r"\bsecond submission\b",
                                    r"\bonly with its own approval\b"]]),
    "record.gates-closed": ("that both steps after Phase E are done, the listing appeared, and the closeout keeps the "
                            "rest",
                            [[r"\bBoth steps that remained after it are done\b",
                              r"\bsubmitted once and auto-approved\b",
                              r"\bThe listing then appeared in the catalog\b", r"\]\(#milestone-closeout\)"]]),
}
EMPTY_SHADOW = re.compile(  # the wrong precedence: an empty variable over a configured file
    r"\bempty\b[^.]*?\b(shadow|override|take precedence over|win over)s?\b", re.I)
WORLD_WRITABLE = re.compile(r"\bchmod\b[^\n`]*(\b0?777\b|\ba\+rwX?\b|\bo\+w\b|\bugo\+rwX?\b|\b0?666\b)", re.I)
WORLD_WRITABLE_PROSE = re.compile(r"\bworld-writable\b|\bwritable (by|for) (everyone|every user|all users)\b", re.I)
ROOT_HARD = re.compile(r"--privileged|--user[ =](0|root)\b|\bPrivileged\b[^.\n]*\b(true|on|yes)\b|\b0:0\b")
ROOT_PROSE = re.compile(r"\bas root\b|\broot user\b|\bprivileged\b|\bsudo\b", re.I)
PLACEHOLDERS = re.compile(
    r"YOUR_[A-Z_]+|\[year\]|\[fullname\]|container_name|example-app|example-plugin|Community Apps starter icon"
    r"|Replace this placeholder|Describe what users will find|Explain what this|URL to any (photos|video)", re.I)
PRIVATE = {
    "a private IPv4 address": re.compile(
        r"\b(10(\.\d{1,3}){3}|172\.(1[6-9]|2\d|3[01])(\.\d{1,3}){2}|192\.168(\.\d{1,3}){2}|169\.254(\.\d{1,3}){2})\b"),
    "a MAC address": re.compile(r"\b[0-9A-Fa-f]{2}([:-][0-9A-Fa-f]{2}){5}\b"),
    "an email address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "a direct pool, disk or flash path": re.compile(
        r"/mnt/(cache|disk\d+|disks|remotes|addons|rootshare|user0|[A-Za-z0-9_-]*pool)\b"
        r"|/boot/config(?!" + re.escape(USER_TEMPLATE[len("/boot/config"):]) + r"\b)"),  # G11: only the user template
}
SECRET = re.compile(
    r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY"
    r"|\bxox[baprs]-[A-Za-z0-9-]{10,}|\bsk-[A-Za-z0-9]{20,}"
    r"|\b(password|passwd|token|secret|api[_-]?key)\s*[:=]\s*['\"]?[^\s'\"<>]{6,}", re.I)
SHELL_META = re.compile(r"[;&|`<>\\\"\n\r]|\$\(")
LICENSE_TEXT = """MIT License

Copyright (c) 2026 Shaun Hathaway

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


class Report:
    def __init__(self):
        self.results = []

    def check(self, name, ok, problem=""):
        self.results.append((name, bool(ok), "" if ok else problem))
        return bool(ok)

    def failures(self):
        return [r for r in self.results if not r[1]]


def read(root, name):
    with open(os.path.join(root, name), "rb") as stream:
        return stream.read()


def inventory(root):
    found = set()
    for folder, subfolders, files in os.walk(root):
        subfolders[:] = [s for s in subfolders if not (folder == root and s == ".git")]
        for name in files:
            if name not in LOCAL_JUNK:
                found.add(os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/"))
    return found


def parse_xml(report, root, name):
    """Refuses a DOCTYPE or an entity before parsing; returns the root element or None."""
    try:
        text = read(root, name)
    except OSError:
        report.check(f"xml.well-formed", False, f"{name} cannot be read")
        return None
    if not report.check("xml.no-doctype-or-entity", not re.search(rb"<!DOCTYPE|<!ENTITY|SYSTEM\s+[\"']", text, re.I),
                        f"{name} declares a DOCTYPE or an entity"):
        return None
    try:
        element = ET.fromstring(text)
    except ET.ParseError as error:
        report.check("xml.well-formed", False, f"{name} is not well-formed XML: {error}")
        return None
    report.check("xml.well-formed", True)
    return element


def sentences(text):
    for line in text.splitlines():
        for part in re.split(r"(?<=[.!?])\s+", line):
            if part.strip():
                yield part.strip()


def check_inventory(report, root):
    found = inventory(root)
    missing = sorted(EXPECTED_FILES - found)
    report.check("inventory.required", not missing, f"missing: {', '.join(missing)}")
    examples = sorted(STARTER_EXAMPLES & found)
    report.check("inventory.starter-examples", not examples, f"a starter example remains: {', '.join(examples)}")
    plugins = sorted(f for f in found if f.startswith("plugins/"))
    report.check("inventory.no-plugin", not plugins, f"this repository ships no plugin: {', '.join(plugins)}")
    templates = sorted(f for f in found if f.startswith("templates/"))
    report.check("inventory.one-docker-template", templates == ["templates/campertron.xml"],
                 f"expected only templates/campertron.xml, found {templates}")
    unexpected = sorted(found - EXPECTED_FILES)
    report.check("inventory.unexpected", not unexpected, f"unexpected files: {', '.join(unexpected)}")
    return found


def claimed(pattern, text):
    """The matches of pattern in text with no negation in them or in the 25 characters before them."""
    return [m.group(0) for m in pattern.finditer(text)
            if not LOCAL_NEGATION.search(text[max(0, m.start() - 25):m.end()])]


def check_text(report, root, found):
    texts = {}
    for name in sorted(found):
        if name.endswith(".png"):
            continue
        data = read(root, name)
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            report.check("text.format", False, f"{name} is not UTF-8")
            continue
        problems = [p for p, bad in (("a byte-order mark", text.startswith("﻿")), ("a CR", "\r" in text),
                                     ("no final newline", not text.endswith("\n"))) if bad]
        report.check("text.format", not problems, f"{name} has {', '.join(problems)}")
        texts[name] = text
    scanned = {n: t for n, t in texts.items() if n != SELF}
    for name, text in scanned.items():
        hit = PLACEHOLDERS.search(text)
        report.check("placeholders", not hit, f"{name} keeps a starter placeholder: {hit.group(0) if hit else ''}")
        for label, pattern in PRIVATE.items():
            hit = pattern.search(text)
            report.check("privacy.private-details", not hit, f"{name} has {label}: {hit.group(0) if hit else ''}")
        hit = SECRET.search(text)
        report.check("privacy.secrets", not hit, f"{name} has a secret-like value")
    return texts


def check_profile(report, root):
    profile = parse_xml(report, root, "ca_profile.xml")
    if profile is None:
        return
    report.check("profile.root", profile.tag == "CommunityApplications", f"the root is <{profile.tag}>")
    tags = [child.tag for child in profile]
    report.check("profile.elements", sorted(tags) == sorted(PROFILE_ELEMENTS),
                 f"expected exactly {sorted(PROFILE_ELEMENTS)}, found {tags}")
    text = (profile.findtext("Profile") or "").strip()
    report.check("profile.Profile", len(text) >= 80 and "Campertron" in text and not re.search(r"[<>]", text),
                 "the <Profile> is empty, too short or not plain text")
    for tag, value in PROFILE.items():
        actual = (profile.findtext(tag) or "").strip()
        report.check(f"profile.{tag}", actual == value, f"<{tag}> is {actual!r}, expected {value!r}")


def check_template(report, root):
    template = parse_xml(report, root, "templates/campertron.xml")
    if template is None:
        return
    raw = read(root, "templates/campertron.xml").decode("utf-8", "replace")
    report.check("template.root", template.tag == "Container" and template.attrib == {"version": "2"},
                 f"expected <Container version=\"2\">, found <{template.tag} {template.attrib}>")
    tags = [child.tag for child in template]
    unexpected = sorted(set(tags) - TEMPLATE_ELEMENTS)
    report.check("template.elements", not unexpected, f"elements outside the approved design: {unexpected}")
    duplicated = sorted({t for t in tags if t != "Config" and tags.count(t) > 1})
    report.check("template.elements", not duplicated, f"elements given more than once: {duplicated}")
    report.check("template.Beta", "Beta" not in tags, "the first listing is not Beta")
    report.check("template.Description", "Description" not in tags, "no <Description>: <Overview> is the summary")
    for tag, value in TEMPLATE_FIELDS.items():
        actual = template.findtext(tag)
        actual = actual.strip() if actual is not None else None
        report.check(f"template.{tag}", actual == value, f"<{tag}> is {actual!r}, expected {value!r}")
    report.check("template.category-source", "Tools-Utilities" not in raw,
                 "the source uses the feed's normalized Tools-Utilities: the template keeps Tools:Utilities")
    webui = (template.findtext("WebUI") or "").strip()
    report.check("template.webui-ip", "[IP]" in webui, "the WebUI has no [IP] macro")
    report.check("template.webui-port", "[PORT:8790]" in webui, "the WebUI has no [PORT:8790] macro")
    report.check("template.webui-literal", webui.startswith("http://") and not re.search(r"\]\(|<|>|\s", webui),
                 "the WebUI is not a literal URL (a Markdown link or markup)")
    overview = template.findtext("Overview")
    if not report.check("template.Overview", overview is not None and overview.strip(), "no <Overview>"):
        overview = ""
    overview = overview.strip()
    report.check("template.overview-plain", 300 <= len(overview) <= OVERVIEW_LIMIT and "\n" not in overview
                 and not re.search(r"[<>\[\]*#`_]|\]\(|https?://", overview),
                 f"the Overview is not one paragraph of plain text of 300 to {OVERVIEW_LIMIT} characters")
    spaced = " ".join(overview.split())  # the XML's spacing is not part of the approved text
    report.check("template.overview-exact", spaced == OVERVIEW, "the Overview is not the approved text, word for word")
    found = list(sentences(spaced))
    report.check("template.overview-sentences", found == list(OVERVIEW_SENTENCES),
                 f"the Overview's sentences are not the five approved ones in order: missing "
                 f"{[s for s in OVERVIEW_SENTENCES if s not in found]}, unexpected "
                 f"{[s for s in found if s not in OVERVIEW_SENTENCES]}")
    missing = [label for label, pattern in OVERVIEW_FACTS.items() if not re.search(pattern, overview)]
    report.check("template.overview-facts", not missing, f"the Overview does not say: {', '.join(missing)}")
    hit = re.search(OVERVIEW_FORBIDDEN, overview, re.I)
    report.check("template.overview-claims", not hit, f"the Overview claims {hit.group(0) if hit else ''!r}")
    for check, (label, pattern) in OVERVIEW_EXCLUDED.items():
        hit = pattern.search(overview)
        report.check(check, not hit, f"the Overview gives {label}: {hit.group(0) if hit else ''!r}")
    check_config(report, template, raw)
    check_safety(report, template, raw)


def check_config(report, template, raw):
    configs = template.findall("Config")
    report.check("config.count", len(configs) == len(CONFIG), f"expected {len(CONFIG)} Config entries, found "
                 f"{len(configs)}")
    for config in configs:
        attributes = set(config.attrib)
        report.check("config.attributes", attributes == CONFIG_ATTRIBUTES,
                     f"{config.get('Name')!r} has attributes {sorted(attributes)}")
        description = config.get("Description", "")
        report.check("config.descriptions", 20 <= len(description) <= DESCRIPTION_LIMIT
                     and not re.search(r"[<>\[\]*#`]|https?://", description),
                     f"{config.get('Name')!r} needs a plain description of 20 to {DESCRIPTION_LIMIT} characters "
                     "without HTML-like text")
        hit = DESCRIPTION_FORBIDDEN.search(description)
        report.check("config.descriptions", not hit,
                     f"{config.get('Name')!r}'s description has a shell command or an internal identifier: "
                     f"{hit.group(0) if hit else ''!r}")
        report.check("config.values", (config.text or "").strip() == config.get("Default"),
                     f"{config.get('Name')!r}'s value is not its Default")
    for check, expected in CONFIG.items():
        wanted = dict(expected, **CONFIG_COMMON)
        matches = [c for c in configs if all(c.get(k) == v for k, v in wanted.items())]
        report.check(check, len(matches) == 1, f"no single Config entry is exactly {wanted}")
    descriptions = {c.get("Target"): c.get("Description", "") for c in configs}
    changed = sorted(t for t, text in DESCRIPTIONS.items() if " ".join(descriptions.get(t, "").split()) != text)
    report.check("config.descriptions-approved", not changed,
                 f"the descriptions of {changed} are not the approved text (Phase B's, and G11's for 8791)")
    for check, target in (("config.settings-ownership", "/config"), ("config.cache-ownership", "/cache")):
        text = descriptions.get(target, "")
        missing = [label for label, pattern in OWNERSHIP.items() if not re.search(pattern, text)]
        report.check(check, not missing, f"the {target} description does not state: {', '.join(missing)}")
    for check, (label, pattern) in CACHE_USE.items():
        report.check(check, re.search(pattern, descriptions.get("/cache", "")),
                     f"the /cache description does not state {label}")
    ports = [c for c in configs if c.get("Type") == "Port"]
    report.check("config.ports", sorted((c.get("Target"), c.get("Mode")) for c in ports) == [("8790", "tcp"),
                                                                                             ("8791", "tcp")],
                 "expected exactly two port mappings: TCP 8790 (the Web UI) and TCP 8791 (Beam receiving)")
    beam = [c for c in configs if c.get("Target") == "8791" or "beam" in (c.get("Name") or "").lower()]
    report.check("config.beam-optional", len(beam) == 1 and beam[0].get("Required") == "false"
                 and beam[0].get("Display") == "always",
                 "the Beam receiving port must be optional (Required false) and on the basic form with its Remove "
                 "button (Display always): never required, never published while hidden")
    report.check("config.required", all(c.get("Required") == "true" for c in configs if c not in beam),
                 "every entry except the Beam receiving port must be required")
    for state, expected in UNRAID_PORTS.items():
        actual = unraid_ports(configs, state)
        report.check("config.unraid-ports", actual == expected,
                     f"{state}, Unraid would publish {actual}, expected {expected}")
    paths = [c for c in configs if c.get("Type") == "Path"]
    report.check("config.paths", sorted(c.get("Target") for c in paths) == ["/cache", "/config"],
                 "expected exactly two path mappings: /config and /cache")
    hosts = {c.get("Target"): (c.text or c.get("Default") or "").strip().rstrip("/") for c in paths}
    settings, cache = hosts.get("/config", ""), hosts.get("/cache", "")
    report.check("config.sibling-folders", settings and cache and settings != cache
                 and os.path.dirname(settings) == os.path.dirname(cache)
                 and not cache.startswith(settings + "/") and not settings.startswith(cache + "/"),
                 "the Settings and Cache folders must be sibling host folders")


def unraid_ports(configs, state):
    """The -p arguments Unraid's xmlToCommand gives a bridge container for the form's state: Helpers.php takes each Port
    entry's value or, when the value is empty, its Default, and a Mode other than tcp or udp as tcp. A removed entry is
    not in the saved template, so it gives nothing."""
    beam_name = CONFIG["config.beam"]["Name"]
    args = []
    for config in configs:
        is_beam = config.get("Name") == beam_name
        if config.get("Type") != "Port" or not config.get("Target") or (is_beam and "removed" in state):
            continue
        value = "" if is_beam and "blank" in state else (config.text or "")
        host = value if len(value) else (config.get("Default") or "")
        mode = config.get("Mode") if (config.get("Mode") or "").lower() in ("tcp", "udp") else "tcp"
        args.append(f"{host}:{config.get('Target')}/{mode}")
    return sorted(args)


def check_safety(report, template, raw):
    configs = template.findall("Config")
    extra = (template.findtext("ExtraParams") or "") + " " + (template.findtext("PostArgs") or "")
    kinds = {c.get("Type") for c in configs}
    names = " ".join(f"{c.get('Name')} {c.get('Target')}" for c in configs)
    report.check("safety.secrets", "Variable" not in kinds
                 and not re.search(r"PASSWORD|TOKEN|SECRET|CAMPERTRON_", raw)
                 and not re.search(r"(^|\s)(-e|--env)(\s|=)", extra),
                 "the template sets a variable or names a secret")
    report.check("safety.forbidden-fields", not re.search(r"\b(PUID|PGID|TZ|HOST_OS|HOST_HOSTNAME|HOST_CONTAINERNAME)\b",
                                                          names), "a PUID, PGID, TZ or HOST_ field")
    # safety.beam ("no Beam port") is superseded by G11: config.beam, config.beam-optional, config.ports and
    # config.unraid-ports pin the one optional Beam receiving port
    report.check("safety.host-network", (template.findtext("Network") or "").strip() == "bridge"
                 and not re.search(r"--net(work)?[= ]|--(ipc|pid|uts)[= ]host", extra), "host networking")
    report.check("safety.privileged", (template.findtext("Privileged") or "").strip() == "false"
                 and "--privileged" not in extra, "privileged mode")
    report.check("safety.docker-socket", "docker.sock" not in raw, "the Docker socket is mounted")
    report.check("safety.devices-capabilities", not ({"Device", "Label"} & kinds)
                 and not re.search(r"--(device|cap-add|security-opt|gpus|sysctl|runtime)|(^|\s)(-v|--volume|--mount)\b",
                                   extra), "a device, capability, label or extra mount")
    broad = {"/", "/mnt", "/mnt/user", "/mnt/user/appdata", "/boot", "/etc", "/root", "/var/run", "/var/lib/docker"}
    for config in configs:
        if config.get("Type") != "Path":
            continue
        host = (config.text or config.get("Default") or "").strip().rstrip("/") or "/"
        report.check("safety.broad-mount", host not in broad and host.startswith(APPDATA.rstrip("/"))
                     and (config.get("Target") or "") in ("/config", "/cache"),
                     f"{config.get('Name')!r} maps {host!r}: only folders under {APPDATA} are allowed")
    values = [element.text or "" for element in template.iter() if element is not template and element.tag != "Overview"]
    values += [value for element in template.iter() for key, value in element.attrib.items() if key != "Description"]
    risky = [v for v in values if SHELL_META.search(v.strip())]
    report.check("safety.metacharacters", not risky and "&" not in raw,
                 f"a value has a shell or XML metacharacter: {risky[:1]}")
    prose = [template.findtext("Overview") or ""] + [c.get("Description", "") for c in configs]
    report.check("safety.metacharacters", not any(re.search(r"[;&<>`|\\]|\$\(", p) for p in prose),
                 "the Overview or a description has ; & < > ` | \\ or $(")


def check_icons(report, root, found):
    if "icon.svg" in found:
        report.check("icons.svg-identity", hashlib.sha256(read(root, "icon.svg")).hexdigest() == ICON_SVG_SHA256,
                     "icon.svg is not Campertron's approved canonical campertron-icon.svg")
        parse_xml(report, root, "icon.svg")
    if "images/campertron.png" not in found:
        return
    data = read(root, "images/campertron.png")
    report.check("icons.png-identity", hashlib.sha256(data).hexdigest() == ICON_PNG_SHA256,
                 "images/campertron.png is not the recorded rendering of the canonical icon")
    try:
        width, height, pixels = png_rgba(data)
    except ValueError as error:
        report.check("icons.png-format", False, str(error))
        return
    report.check("icons.png-format", (width, height) == (PNG_SIZE, PNG_SIZE),
                 f"images/campertron.png is {width}x{height}, expected {PNG_SIZE}x{PNG_SIZE}")
    if (width, height) != (PNG_SIZE, PNG_SIZE):
        return
    alpha = lambda x, y: pixels[y][4 * x + 3]
    last = PNG_SIZE - 1
    corners = [alpha(x, y) for x, y in ((0, 0), (last, 0), (0, last), (last, last))]
    inside = [alpha(x, y) for x, y in ((PNG_SIZE // 2, PNG_SIZE // 2), (0, PNG_SIZE // 2), (PNG_SIZE // 2, 0))]
    report.check("icons.png-transparency", corners == [0] * 4 and inside == [255] * 3,
                 f"expected transparent corners and an opaque body, found corners {corners} and body {inside}")


def png_rgba(data):
    """Decodes a non-interlaced 8-bit RGBA PNG with only IHDR, IDAT and IEND; returns (width, height, rows)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("images/campertron.png is not a PNG")
    chunks, i = [], 8
    while i < len(data):
        length, kind = struct.unpack(">I4s", data[i:i + 8])
        chunks.append((kind, data[i + 8:i + 8 + length]))
        i += 12 + length
    kinds = [k for k, _ in chunks]
    if kinds[0] != b"IHDR" or kinds[-1] != b"IEND" or set(kinds) != {b"IHDR", b"IDAT", b"IEND"}:
        raise ValueError(f"images/campertron.png must hold only IHDR, IDAT and IEND, found {[k.decode() for k in kinds]}")
    width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", chunks[0][1])
    if (depth, colour, interlace) != (8, 6, 0):
        raise ValueError("images/campertron.png is not non-interlaced 8-bit RGBA")
    raw = zlib.decompress(b"".join(d for k, d in chunks if k == b"IDAT"))
    stride, rows, previous, i = width * 4, [], bytearray(width * 4), 0
    for _ in range(height):
        kind, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            left = line[x - 4] if x >= 4 else 0
            up = previous[x]
            corner = previous[x - 4] if x >= 4 else 0
            if kind == 1:
                line[x] = (line[x] + left) & 255
            elif kind == 2:
                line[x] = (line[x] + up) & 255
            elif kind == 3:
                line[x] = (line[x] + ((left + up) >> 1)) & 255
            elif kind == 4:
                p = left + up - corner
                pa, pb, pc = abs(p - left), abs(p - up), abs(p - corner)
                line[x] = (line[x] + (left if pa <= pb and pa <= pc else up if pb <= pc else corner)) & 255
            elif kind != 0:
                raise ValueError("images/campertron.png has an unknown filter")
        rows.append(line)
        previous = line
    return width, height, rows


def check_documents(report, texts):
    readme, record = texts.get("README.md", ""), texts.get(RECORD, "")
    report.check("readme.official", not re.search(r"\bofficial\b", readme, re.I),
                 "the README calls Campertron or this repository official")
    # 2026-12-13: the record names the Official Container designation request (#210), and nothing else as official;
    # docs.claims refuses a claim that the designation was granted
    hit = re.search(r"\bofficial\b", re.sub(r"\bOfficial Container designation\b", "", record), re.I)
    report.check("record.official", not hit,
                 f"{RECORD} calls something official other than in naming the Official Container designation request: "
                 f"{record[max(0, hit.start() - 40):hit.end() + 40]!r}" if hit else "")
    documents = ("README.md", RECORD, "CLAUDE.md", "ca_profile.xml", "templates/campertron.xml")
    for name in documents:
        for sentence in sentences(texts.get(name, "")):
            if NEGATION.search(sentence):
                continue
            for label, pattern in CLAIMS.items():
                report.check("docs.claims", not pattern.search(sentence), f"{name} claims {label}: {sentence!r}")
    for name in documents:
        text = texts.get(name, "")
        for check, (label, pattern) in LATER_CLAIMS.items():
            wrong = [c for s in sentences(text) for c in claimed(pattern, s)]
            report.check(check, not wrong, f"{name} claims {label}: {wrong[:1]}")
        wrong = [c for s in sentences(text) for c in claimed(EMPTY_SHADOW, s)]
        report.check("docs.no-empty-shadow", not wrong,
                     f"{name} says an empty variable shadows a configured secret file: {wrong[:1]}")
        hit = CACHE_ONLY_REFRESH.search(texts.get(name, ""))
        report.check("docs.cache-not-only-refresh", not hit,
                     f"{name} describes the Cache folder as only a refresh's data: {hit.group(0) if hit else ''!r}")
        wrong = ([c for s in sentences(text) if PHASE_C_SCOPE.search(s) for c in claimed(UNRUN_CLAIM, s)]
                 + [c for s in sentences(text) if UNRAID_SCOPE.search(s) for c in claimed(UNRUN_CLAIM_UNRAID, s)])
        report.check("docs.no-untested-claims", not wrong,
                     f"{name} claims for Phase C what it did not run (setup, sign-in, a search, Monitoring, a refresh, "
                     f"Export, Import, an update, a reinstallation or a saved template), or on Unraid what "
                     f"Phases D and E did not run (a refresh or an upgrade to a newer version): {wrong[:1]}")
        for check, (label, pattern) in BEAM_MISCLAIMS.items():
            wrong = [c for s in sentences(text) for c in claimed(pattern, s)]
            report.check(check, not wrong, f"{name} gives {label}: {wrong[:1]}")
        hit = STALE_BEAM.search(text)
        report.check("docs.no-stale-beam", not hit, f"{name} still says the template has no Beam receiving port: "
                                                    f"{hit.group(0) if hit else ''!r}")
    check_readme(report, readme)
    check_record(report, record)
    for name, text in (("README.md", readme), (RECORD, record)):
        check_status_claims(report, name, text)
    # 2026-12-13: CLAUDE.md, too, must not say that the listing is still to come
    label, pattern = RECORD_STALE["record.no-listing-pending"]
    stale = [m.group(0) for s in sentences(texts.get("CLAUDE.md", "")) for m in pattern.finditer(s)]
    report.check("record.no-listing-pending", not stale, f"CLAUDE.md still says {label}: {stale[:1]}")
    report.check("license.text", texts.get("LICENSE") == LICENSE_TEXT,
                 "LICENSE is not the complete MIT license for 2026 Shaun Hathaway")


def section(text, heading):
    """The text under a heading, up to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    match = re.search(rf"(?m)^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)", text, re.S)
    return match.group(1) if match else ""


def check_readme(report, readme):
    """The users' guide (G11): its facts, sections and Beam guidance, no internal detail, and Phase B's ownership
    condition with its one safe correction and the Cache folder's use."""
    lines, plain = readme.splitlines(), [s for s in sentences(readme) if not PROSE_NEGATION.search(s)]
    missing = [label for label, pattern in README_FACTS.items() if not re.search(pattern, readme)]
    report.check("readme.facts", not missing, f"the README does not say: {', '.join(missing)}")
    headings = [line for line in lines if re.match(r"#{1,2} ", line)]
    report.check("readme.sections", headings == README_HEADINGS,
                 f"the README's headings are {headings}, expected {README_HEADINGS}")
    report.check("readme.length", len(readme) <= README_LIMIT,
                 f"the README has {len(readme)} characters: at most {README_LIMIT}")
    hits = sorted({m.group(0) for m in README_INTERNAL.finditer(readme)})
    report.check("readme.no-internal-detail", not hits,
                 f"the README gives internal validation or maintenance detail, which belongs to {RECORD}: {hits}")
    # the listing (2026-12-13): installation is from the Apps tab, never a downloaded private template
    hits = sorted({m.group(0) for m in PRIVATE_TEMPLATE.finditer(readme)})
    report.check("readme.no-private-template", not hits,
                 f"the README still gives the private template's installation: {hits}")
    for check, (heading, label, patterns) in README_SECTIONS.items():
        body = section(readme, heading)
        missing = [p for p in patterns if not re.search(p, body)]
        report.check(check, body and not missing, f"the README's {heading!r} does not say {label}: {missing}")
    report.check("readme.ownership-identity",
                 re.search(r"`--user 99:100`", readme) and re.search(r"runs as UID 99 and GID 100", readme),
                 "the README does not say the container runs as UID 99 and GID 100 (--user 99:100)")
    condition = [r"\b[Bb]oth folders\b", r"\bexisting contents\b", r"\bmust\b[^.]*\bbe writable\b", r"\bUID 99\b",
                 r"\bGID 100\b"]  # the requirement itself
    report.check("readme.ownership-condition",
                 any(all(re.search(p, s) for p in condition) for s in sentences(readme)),
                 "the README does not say both folders and their existing contents must be writable by UID 99 and "
                 "GID 100")
    scope = [r"\bCampertron's (own|dedicated) appdata (folder|directory)\b",
             r"\b([Cc]onfirm|[Cc]heck|[Vv]erify) the exact path\b", r"\b[Oo]nly if\b[^\n]*\balready exists\b"]
    report.check("readme.ownership-scope", all(re.search(p, readme) for p in scope),
                 "the README does not limit the ownership correction to Campertron's own, confirmed, existing folder")
    chowns = re.findall(r"\bchown\b(?=[ \t]+[-\w/])[^`\n]*", readme)  # commands, not the word `chown` in prose
    report.check("readme.chown-command", f"`{CHOWN}`" in readme and chowns == [CHOWN],
                 f"the README must give exactly `{CHOWN}` and no other chown: {chowns}")
    root = re.escape(os.path.dirname(APPDATA.rstrip("/")))
    report.check("readme.appdata-root-warning",
                 re.search(r"\b([Nn]ever|[Nn]ot|[Dd]on't|[Dd]o not)\b[^\n]*`" + root + r"`(?!/)", readme),
                 "the README does not warn against changing the ownership of /mnt/user/appdata itself")
    hit = WORLD_WRITABLE.search(readme) or next((s for s in plain if WORLD_WRITABLE_PROSE.search(s)), None)
    report.check("readme.no-world-writable", not hit, f"the README recommends a world-writable mode: {hit!r}")
    hit = ROOT_HARD.search(readme) or next((s for s in plain if ROOT_PROSE.search(s)), None)
    report.check("readme.no-root-or-privileged", not hit, f"the README recommends root or privileged mode: {hit!r}")
    cache = [r"\bCache folder\b", r"\bpersistent\b", r"\b[Ss]earches and Monitoring\b", r"\brefresh\b", r"\b1\.15 GB\b"]
    report.check("readme.cache-use", any(all(re.search(p, line) for p in cache) for line in lines),
                 "the README does not say searches and Monitoring use the persistent Cache folder, and a refresh "
                 "1.15 GB")


def check_record(report, record):
    """The maintainer record: what the README used to hold (Phase B's secret precedence and the PostArgs caveat, Phase
    C's result and the portal review, 2026-12-09), G11's record, Phase D's, Phase E's and the submission's
    (2026-12-12), and the listing's, the request's and the closeout's (2026-12-13)."""
    lines = record.splitlines()
    missing = [label for label, pattern in RECORD_FACTS.items() if not re.search(pattern, record)]
    report.check("record.facts", not missing, f"{RECORD} does not say: {', '.join(missing)}")
    missing = [label for label, pattern in RECORD_SECRETS.items() if not re.search(pattern, record)]
    report.check("record.secret-precedence", not missing, f"{RECORD} does not say: {', '.join(missing)}")
    # "its handling in the feed unconfirmed" until 2026-12-13: the listing's feed carries it as the template has it,
    # while an installation from the listing stays unobserved
    caveat = [r"\bPost ?Arg(ument)?s\b", r"\bruntime\b", r"\bUnraid 7\.4\.1\b", r"\bafter the image\b",
              r"\bnot (listed )?in the public, parser-backed\b", r"\bValidate and Scan\b", r"\b(does|do) not show\b",
              r"\bfeed carries `--web` as `PostArgs`", r"\bcatalog's own page does not show the Post Arguments\b",
              r"\binstallation from the listing is not yet observed\b"]
    report.check("record.postargs-caveat", any(all(re.search(p, line) for p in caveat) for line in lines),
                 f"{RECORD} does not keep the PostArgs caveat: proven at runtime and on Unraid 7.4.1, not shown by "
                 "the portal's Validate and Scan or the catalog's page, carried by the feed, and an installation from "
                 "the listing not yet observed")
    for check, (label, requirements) in (list(RECORD_STATUS.items()) + list(RECORD_G11.items())
                                         + list(RECORD_PHASE_D.items()) + list(RECORD_PHASE_E.items())
                                         + list(RECORD_SUBMISSION.items()) + list(RECORD_CLOSEOUT.items())):
        report.check(check, all(any(all(re.search(p, line) for p in patterns) for line in lines)
                                for patterns in requirements), f"{RECORD} does not say {label}")


def check_status_claims(report, name, text):
    """In the README and the record: none of the status Phase C, the portal review, G11, Phases D and E, the
    submission and the listing superseded, no claim they deny, and no claim that the portal accepts PostArgs."""
    for check, (label, pattern) in RECORD_STALE.items():
        stale = [m.group(0) for s in sentences(text) for m in pattern.finditer(s)]
        report.check(check, not stale, f"{name} still says {label}: {stale[:1]}")
    for check, (label, pattern) in RECORD_DENIALS.items():
        wrong = [c for s in sentences(text) for c in claimed(pattern, s)]
        report.check(check, not wrong, f"{name} claims {label}: {wrong[:1]}")
    accepted = re.compile(r"\bPost ?Arg(ument)?s\b[^.]*\b(accepted|supported|allowed|approved|valid)\b", re.I)
    claim = next((c for s in sentences(text) for c in claimed(accepted, s)), None)
    report.check("record.postargs-caveat", not claim, f"{name} claims the portal accepts PostArgs: {claim!r}")


def check_workflow(report, texts):
    workflow = texts.get(".github/workflows/validate.yml", "")
    uses = re.findall(r"uses:\s*(\S+)", workflow)
    report.check("workflow.pinned-actions", uses and all(re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u) for u in uses),
                 f"every action must be pinned to a full commit SHA: {uses}")
    report.check("workflow.permissions", re.search(r"(?m)^permissions:\n  contents: read\n(?!  )", workflow),
                 "the workflow's permissions must be contents: read only")
    report.check("workflow.triggers", re.search(r"(?m)^  pull_request:", workflow)
                 and re.search(r"(?m)^  push:\n    branches: \[main\]", workflow),
                 "the workflow must run on pull requests and on pushes to main")
    report.check("workflow.no-secrets", "secrets." not in workflow and "workflow_dispatch" not in workflow,
                 "the workflow uses a secret or a manual dispatch")
    report.check("workflow.static-only", not re.search(r"\b(docker|podman|curl|wget|gh)\s|ghcr\.io|unraid\.net", workflow),
                 "the workflow does more than static validation")


def main():
    parser = argparse.ArgumentParser(description="Static validation of the Campertron Unraid template.")
    parser.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    root = os.path.abspath(parser.parse_args().root)
    report = Report()
    found = check_inventory(report, root)
    texts = check_text(report, root, found)
    if "ca_profile.xml" in found:
        check_profile(report, root)
    if "templates/campertron.xml" in found:
        check_template(report, root)
    check_icons(report, root, found)
    check_documents(report, texts)
    check_workflow(report, texts)
    names = sorted({name for name, _, _ in report.results})
    for name, ok, problem in report.results:
        if not ok:
            print(f"FAIL {name}: {problem}")
    failed = sorted({name for name, _, _ in report.failures()})
    print(f"Static validation (Phase A, Phase B's findings, the Phase C and portal status, G11, Phases D and E, the "
          f"submission, the listing and the closeout): "
          f"{len(names)} "
          f"checks ({len(report.results)} assertions), "
          f"{len(failed)} failed{': ' + ', '.join(failed) if failed else ''}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
