#!/usr/bin/env python3
"""Phase A static validation of the Campertron Unraid Community Applications template repository.

It checks the repository's files, the template's and the profile's fields and safety boundaries, the icons' identity,
and the facts the README, the LICENSE and the other documents state. It reads files only: standard library only, no
network, no Docker, no Unraid and no Community Applications portal. Run from anywhere:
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

EXPECTED_FILES = {
    ".gitignore", ".github/workflows/validate.yml", "CLAUDE.md", "LICENSE", "README.md", "ca_profile.xml",
    "icon.svg", "images/campertron.png", "templates/campertron.xml", "tools/render-icon.py", "tools/validate.py",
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
    "ExtraParams": "--user 99:100",  # provisional until Phase B's runtime tests
    "PostArgs": "--web",
}
TEMPLATE_ELEMENTS = set(TEMPLATE_FIELDS) | {"Overview", "Config"}
CONFIG_ATTRIBUTES = {"Name", "Target", "Default", "Mode", "Description", "Type", "Display", "Required", "Mask"}
CONFIG = {
    "config.port": {"Name": "Web UI port", "Target": "8790", "Default": "8790", "Mode": "tcp", "Type": "Port"},
    "config.settings": {"Name": "Settings folder", "Target": "/config", "Default": APPDATA + "config", "Mode": "rw",
                        "Type": "Path"},
    "config.cache": {"Name": "Cache folder", "Target": "/cache", "Default": APPDATA + "cache", "Mode": "rw",
                     "Type": "Path"},
}
CONFIG_COMMON = {"Display": "always", "Required": "true", "Mask": "false"}
OVERVIEW_FACTS = {
    "what it does": r"watches Recreation\.gov for campsites",
    "its notifications": r"email or ntfy",
    "the web interface": r"Web interface",
    "the setup code": r"one-time setup code",
    "plain HTTP": r"plain HTTP",
    "the trusted network": r"trusted home network",
    "no forwarding": r"Never forward its port",
    "the Settings folder": r"Settings folder",
    "the Cache folder": r"Cache folder",
    "Beam's extra port": r"Beam needs an additional port",
    "the non-affiliation": r"not affiliated with or endorsed by Recreation\.gov",
}
OVERVIEW_FORBIDDEN = r"\bHTTPS\b|internet|automatic|\btested\b|\bapproved\b|\blisted\b|\bofficial\b|\bsecure\b"
PROFILE = {"Icon": RAW + "icon.svg", "WebPage": f"https://github.com/{REPO}"}
PROFILE_ELEMENTS = {"Profile", "Icon", "WebPage"}

README_FACTS = {
    "the template's path": r"templates/campertron\.xml",
    "the image": re.escape(IMAGE),
    "the project": re.escape(CAMPERTRON) + r"\b",
    "the support link": re.escape(CAMPERTRON + "/issues"),
    "not submitted": r"not (yet )?(been )?submitted to Community Applications",
    "not listed": r"\bnot listed\b",
    "runtime testing pending": r"[Rr]untime testing is still pending",
    "Unraid testing pending": r"[Tt]esting on an Unraid server is still pending",
    "Validate and Scan not run": r"Validate and Scan have not been run",
    "the provisional user": r"--user 99:100`? stays provisional",
    "the moving latest tag": r"moving `latest` tag",
    "two separate mechanisms": r"two separate mechanisms",
    "the digest comparison": r"compares the installed image's digest with `latest`",
    "the saved template kept": r"keeps its own saved template settings",
    "only new installations": r"reaches only new installations",
    "plain HTTP": r"plain HTTP",
    "the trusted network": r"trusted home network",
    "no forwarding": r"never forward its port",
    "Beam not configured": r"Beam is not configured",
    "secrets omitted": r"Secrets are intentionally omitted",
    "how to report": r"Report a problem with this template",
}
NEGATION = re.compile(r"\b(not|no|never|without|pending|until|unless|yet|only|cannot|before)\b|n't\b", re.I)
CLAIMS = {
    "a listing, submission or approval": re.compile(
        r"\b(is|are|now|been|was|were|got)\s+(listed|submitted|approved|accepted)\b"
        r"|\b(listed|available) (in|on|from) Community Applications\b|\binstall (it )?from (the )?Apps\b", re.I),
    "runtime, Unraid, Validate or Scan success": re.compile(
        r"(?=.*\b(runtime|Unraid|Validate|Scan|99:100|container)\b)"
        r".*\b(passed|passes|succeeded|verified|proven|works|tested|compatible)\b", re.I),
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
PLACEHOLDERS = re.compile(
    r"YOUR_[A-Z_]+|\[year\]|\[fullname\]|container_name|example-app|example-plugin|Community Apps starter icon"
    r"|Replace this placeholder|Describe what users will find|Explain what this|URL to any (photos|video)", re.I)
PRIVATE = {
    "a private IPv4 address": re.compile(
        r"\b(10(\.\d{1,3}){3}|172\.(1[6-9]|2\d|3[01])(\.\d{1,3}){2}|192\.168(\.\d{1,3}){2}|169\.254(\.\d{1,3}){2})\b"),
    "a MAC address": re.compile(r"\b[0-9A-Fa-f]{2}([:-][0-9A-Fa-f]{2}){5}\b"),
    "an email address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "a direct pool, disk or flash path": re.compile(
        r"/mnt/(cache|disk\d+|disks|remotes|addons|rootshare|user0|[A-Za-z0-9_-]*pool)\b|/boot/config"),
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
    report.check("template.overview-plain", 300 <= len(overview) <= 1500 and "\n" not in overview
                 and not re.search(r"[<>\[\]*#`_]|\]\(|https?://", overview),
                 "the Overview is not one paragraph of plain text of 300 to 1,500 characters")
    missing = [label for label, pattern in OVERVIEW_FACTS.items() if not re.search(pattern, overview)]
    report.check("template.overview-facts", not missing, f"the Overview does not say: {', '.join(missing)}")
    hit = re.search(OVERVIEW_FORBIDDEN, overview, re.I)
    report.check("template.overview-claims", not hit, f"the Overview claims {hit.group(0) if hit else ''!r}")
    check_config(report, template, raw)
    check_safety(report, template, raw)


def check_config(report, template, raw):
    configs = template.findall("Config")
    report.check("config.count", len(configs) == 3, f"expected 3 Config entries, found {len(configs)}")
    for config in configs:
        attributes = set(config.attrib)
        report.check("config.attributes", attributes == CONFIG_ATTRIBUTES,
                     f"{config.get('Name')!r} has attributes {sorted(attributes)}")
        description = config.get("Description", "")
        report.check("config.descriptions", 20 <= len(description) <= 200
                     and not re.search(r"[<>\[\]*#`]|https?://", description),
                     f"{config.get('Name')!r} needs a plain description without HTML-like text")
        report.check("config.values", (config.text or "").strip() == config.get("Default"),
                     f"{config.get('Name')!r}'s value is not its Default")
    for check, expected in CONFIG.items():
        wanted = dict(expected, **CONFIG_COMMON)
        matches = [c for c in configs if all(c.get(k) == v for k, v in wanted.items())]
        report.check(check, len(matches) == 1, f"no single Config entry is exactly {wanted}")
    ports = [c for c in configs if c.get("Type") == "Port"]
    report.check("config.ports", len(ports) == 1 and ports[0].get("Target") == "8790" and ports[0].get("Mode") == "tcp",
                 "expected exactly one port mapping: TCP 8790")
    paths = [c for c in configs if c.get("Type") == "Path"]
    report.check("config.paths", sorted(c.get("Target") for c in paths) == ["/cache", "/config"],
                 "expected exactly two path mappings: /config and /cache")
    hosts = {c.get("Target"): (c.text or c.get("Default") or "").strip().rstrip("/") for c in paths}
    settings, cache = hosts.get("/config", ""), hosts.get("/cache", "")
    report.check("config.sibling-folders", settings and cache and settings != cache
                 and os.path.dirname(settings) == os.path.dirname(cache)
                 and not cache.startswith(settings + "/") and not settings.startswith(cache + "/"),
                 "the Settings and Cache folders must be sibling host folders")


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
    report.check("safety.beam", "8791" not in raw and not any("beam" in (c.get("Name") or "").lower() for c in configs),
                 "a Beam port is configured")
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
    readme = texts.get("README.md", "")
    missing = [label for label, pattern in README_FACTS.items() if not re.search(pattern, readme)]
    report.check("readme.facts", not missing, f"the README does not say: {', '.join(missing)}")
    report.check("readme.official", not re.search(r"\bofficial\b", readme, re.I),
                 "the README calls this repository official")
    for name in ("README.md", "CLAUDE.md", "ca_profile.xml", "templates/campertron.xml"):
        for sentence in sentences(texts.get(name, "")):
            if NEGATION.search(sentence):
                continue
            for label, pattern in CLAIMS.items():
                report.check("docs.claims", not pattern.search(sentence), f"{name} claims {label}: {sentence!r}")
    report.check("license.text", texts.get("LICENSE") == LICENSE_TEXT,
                 "LICENSE is not the complete MIT license for 2026 Shaun Hathaway")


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
    parser = argparse.ArgumentParser(description="Phase A static validation of the Campertron Unraid template.")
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
    print(f"Phase A static validation: {len(names)} checks ({len(report.results)} assertions), "
          f"{len(failed)} failed{': ' + ', '.join(failed) if failed else ''}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
