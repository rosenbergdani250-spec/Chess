import argparse
import re
import sys
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

LANGUAGES = {"es": "", "en": "en/", "fr": "fr/", "de": "de/", "it": "it/"}
SLUGS = ["", "about", "lessons", "book", "booking", "contact", "privacy", "imprint"]
SOURCE_FILES = {"_index.md", "about.md", "lessons.md", "book.md", "booking.md", "contact.md", "privacy.md", "imprint.md"}


def route(language, slug):
    prefix = LANGUAGES[language]
    if not slug:
        return "/" + prefix
    return "/" + prefix + slug + "/"


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = ""
        self.h1_count = 0
        self.in_title = False
        self.title_parts = []
        self.description = ""
        self.robots = ""
        self.csp_meta = ""
        self.canonical = ""
        self.alternates = {}
        self.language_links = {}
        self.links = []
        self.link_attrs = []
        self.images = []
        self.stylesheets = []
        self.scripts = []
        self.inline_scripts = []
        self.current_script = None
        self.style_tags = 0
        self.inline_styles = 0
        self.iframes = 0
        self.ids = []
        self.cms_config = ""
        self.icon = ""

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if "style" in values:
            self.inline_styles += 1
        if tag == "html":
            self.lang = values.get("lang", "")
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            if values.get("name") == "description":
                self.description = values.get("content", "")
            if values.get("name") == "robots":
                self.robots = values.get("content", "")
            if values.get("http-equiv", "").lower() == "content-security-policy":
                self.csp_meta = values.get("content", "")
        elif tag == "link":
            rel = values.get("rel", "").split()
            href = values.get("href", "")
            if "canonical" in rel:
                self.canonical = href
            if "alternate" in rel and values.get("hreflang"):
                self.alternates[values["hreflang"]] = href
            if "stylesheet" in rel:
                self.stylesheets.append(values)
            if "cms-config" in rel:
                self.cms_config = href
            if "icon" in rel:
                self.icon = href
        elif tag == "a":
            href = values.get("href", "")
            self.links.append(href)
            self.link_attrs.append(values)
            if values.get("hreflang"):
                self.language_links[values["hreflang"]] = href
        elif tag == "img":
            self.images.append(values)
        elif tag == "script":
            self.scripts.append(values)
            self.current_script = {"attrs": values, "text": []}
        elif tag == "style":
            self.style_tags += 1
        elif tag == "iframe":
            self.iframes += 1

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag == "script":
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.current_script is not None:
            if not self.current_script["attrs"].get("src"):
                self.inline_scripts.append("".join(self.current_script["text"]))
            self.current_script = None

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.current_script is not None:
            self.current_script["text"].append(data)

    @property
    def title(self):
        return "".join(self.title_parts).strip()


class Checks:
    def __init__(self, root, build, base_url, require_no_placeholders):
        self.root = root
        self.build = build.resolve()
        self.base_url = base_url.rstrip("/")
        self.base_parts = urlsplit(self.base_url)
        self.require_no_placeholders = require_no_placeholders
        self.errors = []
        self.external_links = set()
        self.parser_cache = {}
        self.placeholder_files = set()
        self.placeholder_count = 0

    def check(self, condition, message):
        if not condition:
            self.errors.append(message)

    def output_file(self, url_path):
        path = unquote(urlsplit(url_path).path)
        prefix = self.base_parts.path.rstrip("/")
        if prefix and path.startswith(prefix + "/"):
            path = path[len(prefix):]
        relative = path.lstrip("/")
        candidate = (self.build / relative).resolve()
        try:
            candidate.relative_to(self.build)
        except ValueError:
            self.errors.append(f"Pfad verlässt das Build-Verzeichnis: {url_path}")
            return self.build / "__invalid__"
        if not relative or path.endswith("/"):
            return candidate / "index.html"
        if not candidate.suffix:
            return candidate / "index.html"
        return candidate

    def parse(self, path):
        path = path.resolve()
        if path not in self.parser_cache:
            parser = PageParser()
            parser.feed(path.read_text(encoding="utf-8"))
            self.parser_cache[path] = parser
        return self.parser_cache[path]

    def check_fragment(self, target, fragment, source):
        if not fragment:
            return
        if target.suffix != ".html" or not target.exists():
            return
        parser = self.parse(target)
        self.check(fragment in parser.ids, f"{source}: Fragment #{fragment} fehlt in {target}")

    def check_link(self, href, current_route, source):
        self.check(bool(href), f"{source}: leerer Link")
        if not href:
            return
        if href.startswith("#"):
            self.check_fragment(self.output_file(current_route), href[1:], source)
            return
        parts = urlsplit(href)
        if parts.scheme in {"mailto", "tel"}:
            return
        if parts.scheme and parts.scheme not in {"http", "https"}:
            self.errors.append(f"{source}: unzulässiges Link-Schema in {href}")
            return
        if parts.netloc and parts.netloc != self.base_parts.netloc:
            self.check(parts.scheme == "https", f"{source}: externer Link ohne HTTPS: {href}")
            self.external_links.add(href)
            return
        if href.startswith("//"):
            self.errors.append(f"{source}: protokollrelativer Link: {href}")
            return
        if parts.scheme in {"http", "https"} and parts.netloc == self.base_parts.netloc:
            target_url = parts.path
        else:
            target_url = urljoin(current_route, href)
        target = self.output_file(target_url)
        self.check(target.exists(), f"{source}: Linkziel fehlt: {href} -> {target}")
        self.check_fragment(target, parts.fragment, source)

    def check_resource(self, url, current_route, source, kind):
        if not url:
            self.errors.append(f"{source}: {kind} ohne Adresse")
            return
        parts = urlsplit(url)
        if parts.scheme == "data" and kind == "Bild":
            return
        if parts.scheme or parts.netloc:
            self.errors.append(f"{source}: externe {kind}-Ressource: {url}")
            return
        target = self.output_file(urljoin(current_route, url))
        self.check(target.exists(), f"{source}: {kind}-Datei fehlt: {url}")

    def check_public_page(self, language, slug):
        current_route = route(language, slug)
        path = self.output_file(current_route)
        self.check(path.exists(), f"Seite fehlt: {current_route}")
        if not path.exists():
            return
        parser = self.parse(path)
        source = current_route
        expected_canonical = self.base_url + current_route
        expected_alternates = {code: self.base_url + route(code, slug) for code in LANGUAGES}
        expected_alternates["x-default"] = self.base_url + route("es", slug)
        expected_language_links = {code: route(code, slug) for code in LANGUAGES}
        self.check(parser.lang == language, f"{source}: html lang={parser.lang!r}, erwartet {language!r}")
        self.check(parser.h1_count == 1, f"{source}: {parser.h1_count} H1-Überschriften statt einer")
        self.check(bool(parser.title), f"{source}: Titel fehlt")
        self.check(bool(parser.description.strip()), f"{source}: Meta-Description fehlt")
        self.check(parser.canonical == expected_canonical, f"{source}: Canonical {parser.canonical!r} statt {expected_canonical!r}")
        self.check(parser.csp_meta.startswith("default-src 'self'"), f"{source}: strenge Public-CSP fehlt")
        self.check("script-src 'self'" in parser.csp_meta, f"{source}: Public-Script-CSP fehlt")
        self.check("unsafe-eval" not in parser.csp_meta and "unsafe-inline" not in parser.csp_meta, f"{source}: unsichere CSP-Ausnahme auf öffentlicher Seite")
        self.check(parser.alternates == expected_alternates, f"{source}: hreflang-Alternates abweichend: {parser.alternates}")
        self.check(parser.language_links == expected_language_links, f"{source}: Sprachwechsler abweichend: {parser.language_links}")
        expected_navigation = [route(language, item) for item in ["", "about", "lessons", "book", "booking", "contact", "privacy", "imprint"]]
        for target in expected_navigation:
            self.check(target in parser.links, f"{source}: Navigationslink fehlt: {target}")
        self.check(len(parser.ids) == len(set(parser.ids)), f"{source}: doppelte HTML-IDs")
        self.check(parser.style_tags == 0, f"{source}: inline <style> blockiert durch CSP")
        self.check(parser.inline_styles == 0, f"{source}: style-Attribute blockiert durch CSP")
        self.check(parser.iframes == 0, f"{source}: unerwartetes iframe")
        self.check(not parser.scripts, f"{source}: öffentlicher Inline-/Script-Code unerwartet")
        self.check(not any(text.strip() for text in parser.inline_scripts), f"{source}: Inline-Script gefunden")
        for image in parser.images:
            self.check("alt" in image, f"{source}: Bild ohne alt-Attribut: {image.get('src')}")
            self.check_resource(image.get("src", ""), current_route, source, "Bild")
        for stylesheet in parser.stylesheets:
            self.check_resource(stylesheet.get("href", ""), current_route, source, "Stylesheet")
            self.check(bool(stylesheet.get("integrity")), f"{source}: Stylesheet ohne Integritätsprüfung")
        for href in parser.links:
            self.check_link(href, current_route, source)

    def check_sitemap(self):
        path = self.build / "sitemap.xml"
        self.check(path.exists(), "sitemap.xml fehlt")
        if not path.exists():
            return
        root = ET.parse(path).getroot()
        namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xhtml": "http://www.w3.org/1999/xhtml"}
        self.check(root.tag.endswith("sitemapindex"), "Hauptsitemap ist kein Sitemap-Index")
        index_locations = [node.text for node in root.findall("sm:sitemap/sm:loc", namespace)]
        self.check(len(index_locations) == len(LANGUAGES), f"Sitemap-Index enthält {len(index_locations)} statt {len(LANGUAGES)} Sprach-Sitemaps")
        locations = []
        for location in index_locations:
            sitemap_path = self.output_file(location)
            self.check(sitemap_path.exists(), f"Sprach-Sitemap fehlt: {location}")
            if not sitemap_path.exists():
                continue
            sitemap = ET.parse(sitemap_path).getroot()
            for url in sitemap.findall("sm:url", namespace):
                location_node = url.find("sm:loc", namespace)
                if location_node is not None:
                    locations.append(location_node.text)
                alternates = url.findall("xhtml:link", namespace)
                self.check(len(alternates) == len(LANGUAGES), f"Sitemap-URL {location_node.text if location_node is not None else ''}: unvollständige Sprachalternativen")
        expected = {self.base_url + route(language, slug) for language in LANGUAGES for slug in SLUGS}
        self.check(len(locations) == len(expected), f"Sitemap enthält {len(locations)} statt {len(expected)} URLs")
        self.check(set(locations) == expected, "Sitemap-URLs entsprechen nicht den erwarteten Seiten")
        robots = (self.build / "robots.txt").read_text(encoding="utf-8")
        self.check("Disallow: /admin/" in robots, "robots.txt sperrt /admin/ nicht")
        self.check(f"Sitemap: {self.base_url}/sitemap.xml" in robots, "robots.txt enthält falsche Sitemap-Adresse")

    def check_admin(self):
        admin_path = self.build / "admin/index.html"
        self.check(admin_path.exists(), "Admin-Seite fehlt")
        if admin_path.exists():
            parser = self.parse(admin_path)
            self.check("noindex" in parser.robots and "nofollow" in parser.robots, "Admin-Seite fehlt noindex/nofollow")
            self.check(parser.cms_config == "/admin/config.yml", "Admin-CMS-Konfiguration nicht verlinkt")
            self.check(len(parser.scripts) == 1 and parser.scripts[0].get("src") == "/admin/decap-cms.js", "Admin-Script ist nicht lokal eingebunden")
            self.check(not any(text.strip() for text in parser.inline_scripts), "Admin-Seite enthält Inline-Scripts")
            self.check_resource(parser.scripts[0].get("src", "") if parser.scripts else "", "/admin/", "/admin/", "Script")
            self.check_resource(parser.cms_config, "/admin/", "/admin/", "CMS-Konfiguration")
            self.check_resource(parser.icon, "/admin/", "/admin/", "Icon")
        config_path = self.build / "admin/config.yml"
        self.check(config_path.exists(), "Decap-Konfiguration fehlt im Build")
        if config_path.exists():
            config = config_path.read_text(encoding="utf-8")
            self.check(config == (self.root / "static/admin/config.yml").read_text(encoding="utf-8"), "Decap-Konfiguration wurde nicht unverändert kopiert")
            for required in ["name: github", "repo: rosenbergdani250-spec/Chess", "branch: main", "locales: [es, en, fr, de, it]", "default_locale: es", "local_backend: true"]:
                self.check(required in config, f"Decap-Konfiguration ohne {required}")
        for name in ["decap-cms.js", "decap-cms.LICENSE.txt", "decap-cms.BUNDLED-LICENSES.txt"]:
            self.check((self.build / "admin" / name).exists(), f"Admin-Datei fehlt: {name}")
        headers_path = self.build / "_headers"
        self.check(headers_path.exists(), "Security-_headers fehlen")
        if headers_path.exists():
            headers = headers_path.read_text(encoding="utf-8")
            blocks = {}
            current_path = None
            for raw_line in headers.splitlines():
                if not raw_line.strip():
                    continue
                if raw_line[:1].isspace():
                    if current_path is not None:
                        blocks[current_path].append(raw_line.strip())
                else:
                    current_path = raw_line.strip()
                    blocks.setdefault(current_path, [])
            public_headers = "\n".join(blocks.get("/*", []))
            for required in ["Strict-Transport-Security:", "X-Content-Type-Options: nosniff", "X-Frame-Options: DENY", "Referrer-Policy:", "Permissions-Policy:"]:
                self.check(required in public_headers, f"Globaler Security-Header fehlt: {required}")
            self.check("Content-Security-Policy:" not in public_headers, "Globale CSP kann mit der Admin-CSP kollidieren")
            for admin_route in ["/admin", "/admin/*"]:
                admin_headers = "\n".join(blocks.get(admin_route, []))
                self.check(bool(admin_headers), f"Header-Regel für {admin_route} fehlt")
                for required in ["Content-Security-Policy:", "Cache-Control: no-store", "X-Robots-Tag: noindex", "frame-ancestors 'none'", "script-src 'self' 'unsafe-eval'"]:
                    self.check(required in admin_headers, f"Security-Header für {admin_route} fehlt: {required}")

    def check_sources(self):
        for language in LANGUAGES:
            directory = self.root / "content" / language
            files = {path.name for path in directory.glob("*.md")}
            self.check(files == SOURCE_FILES, f"content/{language}: Dateistruktur abweichend: {sorted(files)}")
        with (self.root / "hugo.toml").open("rb") as handle:
            config = tomllib.load(handle)
        self.check(set(config.get("languages", {})) == set(LANGUAGES), "hugo.toml: Sprachkonfiguration abweichend")
        self.check(config.get("disableAliases") is True, "hugo.toml: disableAliases ist nicht aktiv")
        self.check(config.get("disableDefaultSiteRedirect") is True, "hugo.toml: disableDefaultSiteRedirect ist nicht aktiv")
        for language in LANGUAGES:
            settings = config.get("languages", {}).get(language, {})
            self.check(settings.get("contentDir") == f"content/{language}", f"hugo.toml: falscher contentDir für {language}")
            self.check(bool(settings.get("locale")), f"hugo.toml: locale fehlt für {language}")
            self.check(bool(settings.get("label")), f"hugo.toml: label fehlt für {language}")
        layout_text = "\n".join(path.read_text(encoding="utf-8") for path in (self.root / "layouts").rglob("*.html"))
        required_translations = set(re.findall(r'\bT\s+"([^"]+)"', layout_text))
        translation_keys = None
        for language in LANGUAGES:
            with (self.root / "i18n" / f"{language}.toml").open("rb") as handle:
                translations = tomllib.load(handle)
            keys = set(translations)
            if translation_keys is None:
                translation_keys = keys
            self.check(keys == translation_keys, f"i18n/{language}.toml: Schlüssel unterscheiden sich von den anderen Sprachen")
            self.check(not (required_translations - keys), f"i18n/{language}.toml: fehlender Text {sorted(required_translations - keys)}")
        scanned = [self.root / "hugo.toml", self.root / "netlify.toml", self.root / "data/settings.yaml", self.root / "static/admin/config.yml"]
        scanned += list((self.root / "content").rglob("*.md"))
        scanned += list((self.root / "i18n").glob("*.toml"))
        scanned += list((self.root / "layouts").rglob("*.html"))
        for path in scanned:
            text = path.read_text(encoding="utf-8")
            self.check(not re.search(r"[\u3400-\u9fff]", text), f"{path.relative_to(self.root)}: unerwartete CJK-Zeichen")
            self.check(not re.search(r"(?i)(client_secret|api_key|password\s*:|token\s*:|BEGIN [A-Z ]*PRIVATE KEY)", text), f"{path.relative_to(self.root)}: möglicher Geheimnis-Eintrag")
            relative = path.relative_to(self.root)
            if relative.parts[0] == "content" or relative.name == "settings.yaml":
                without_links = re.sub(r"!?\[[^\]\n]*\](?:\([^)\n]*\)|\[[^\]\n]*\])", "", text)
                matches = re.findall(r"\[[^\]\n]+\]", without_links)
            else:
                matches = re.findall(r"\[[A-Z][A-Z0-9_]*\]", text)
            if matches:
                self.placeholder_files.add(str(path.relative_to(self.root)))
                self.placeholder_count += len(matches)
        config = (self.root / "static/admin/config.yml").read_text(encoding="utf-8")
        self.check("base_url: https://api.netlify.com" in config, "Decap-OAuth-Basis-URL fehlt")
        self.check((self.root / "static/admin/decap-cms.LICENSE.txt").exists(), "Decap-Lizenz fehlt")
        self.check((self.root / "static/admin/decap-cms.BUNDLED-LICENSES.txt").exists(), "Decap-Bundle-Lizenzen fehlen")
        if self.require_no_placeholders:
            for path in sorted(self.placeholder_files):
                self.errors.append(f"Platzhalter vor Livegang ersetzen: {path}")

    def check_not_found(self):
        expected_routes = {code: "/" + prefix + "404.html" for code, prefix in LANGUAGES.items()}
        expected_paths = set()
        for language, current_route in expected_routes.items():
            path = self.output_file(current_route)
            expected_paths.add(path)
            self.check(path.exists(), f"404-Seite fehlt: {current_route}")
            if not path.exists():
                continue
            parser = self.parse(path)
            expected_alternates = {code: self.base_url + target for code, target in expected_routes.items()}
            expected_alternates["x-default"] = self.base_url + expected_routes["es"]
            self.check(parser.lang == language, f"{current_route}: falsche Sprache {parser.lang!r}")
            self.check(parser.h1_count == 1, f"{current_route}: genau eine H1 erwartet")
            self.check("noindex" in parser.robots and "nofollow" in parser.robots, f"{current_route}: noindex/nofollow fehlt")
            self.check(parser.canonical == self.base_url + current_route, f"{current_route}: falscher Canonical-Link")
            self.check(parser.alternates == expected_alternates, f"{current_route}: hreflang-Alternates abweichend")
            self.check(parser.language_links == expected_routes, f"{current_route}: Sprachwechsler abweichend")
            self.check(parser.csp_meta.startswith("default-src 'self'"), f"{current_route}: Public-CSP fehlt")
            for href in parser.links:
                self.check_link(href, current_route, current_route)
            for stylesheet in parser.stylesheets:
                self.check_resource(stylesheet.get("href", ""), current_route, current_route, "Stylesheet")
        actual_paths = set(self.build.rglob("404.html"))
        self.check(actual_paths == expected_paths, "Unerwartete oder fehlende 404-Dateien im Build")

    def run(self):
        for language in LANGUAGES:
            for slug in SLUGS:
                self.check_public_page(language, slug)
        self.check_sitemap()
        self.check_admin()
        self.check_sources()
        self.check_not_found()
        self.check(not (self.build / "es/index.html").exists(), "Unerwünschte /es/-Alias-Seite vorhanden")
        return self.errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("base_url")
    parser.add_argument("--require-no-placeholders", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    checks = Checks(root, args.build_dir, args.base_url, args.require_no_placeholders)
    errors = checks.run()
    if checks.placeholder_count:
        print(f"Hinweis: {checks.placeholder_count} eckige Platzhalter/Redaktionshinweise in {len(checks.placeholder_files)} Dateien; vor Livegang ersetzen.")
    if errors:
        for error in errors:
            print(f"FEHLER: {error}", file=sys.stderr)
        print(f"{len(errors)} Prüfung(en) fehlgeschlagen.", file=sys.stderr)
        return 1
    print(f"OK: {len(LANGUAGES) * len(SLUGS)} Inhaltsseiten in {len(LANGUAGES)} Sprachen; Navigation, Sprachlinks, Canonical/Alternates, interne Links, Ressourcen, Sitemap, robots, Admin und Security-Header geprüft.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
