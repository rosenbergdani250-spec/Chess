# Chess

Statische, mehrsprachige Website für persönlichen Schachunterricht in Kuba und online. Spanisch ist die Standardsprache; Englisch, Französisch, Deutsch und Italienisch sind ebenfalls enthalten.

## Aktueller Stand

- 40 Inhaltsseiten in fünf Sprachen mit gemeinsamer Navigation und Sprachumschalter
- Hugo-Templates, responsives klassisches Design und lokale Bilder ohne externe Frontend-Dienste
- Decap CMS mit Sprachumschaltung, Medienupload und Editorial Workflow
- Cal.com-Anbindung als externer Buchungslink; standardmäßig deaktiviert
- Security-Header, CSP, HSTS, `robots.txt`, Sitemap und hreflang-Angaben
- Automatisierte Build-, Link-, Sprach-, Ressourcen- und Strukturtests

**Noch kein produktionsfertiger Auftritt:** Persönliche Angaben, Preise, Rechtstexte und Buchungsdetails sind Platzhalter. Die produktive CMS-Anmeldung und ein Hosting sind noch nicht eingerichtet. Es wurde nichts veröffentlicht.

## Technik

- [Hugo](https://gohugo.io/) 0.173.1, ohne Theme oder JavaScript-Framework
- [Decap CMS](https://decapcms.org/) 3.20.0, lokal unter `static/admin/` inklusive Lizenzdateien
- [Cal.com](https://cal.com/) für die Terminbuchung über einen erst beim Klick geöffneten externen Link
- Python 3.11+ für die Tests; keine Python-Zusatzpakete erforderlich
- Node.js nur für den optionalen lokalen Decap-Proxy

## Lokal ansehen

Voraussetzungen: Hugo 0.173.1 und Git. Im Repository-Verzeichnis:

```bash
hugo server --bind 127.0.0.1 --baseURL "http://127.0.0.1:1313/"
```

Die Website ist dann unter `http://127.0.0.1:1313/` erreichbar. Der Server wird ausdrücklich nur an Loopback gebunden.

## CMS lokal verwenden

Voraussetzung: eine aktuelle Node.js-Version mit `npx`. In einem zweiten Terminal im Repository-Verzeichnis:

**Achtung:** Der folgende Start verwendet `MODE=git`, weil die Konfiguration den Editorial Workflow aktiviert. Decap erzeugt dabei **lokale Commits und Branches**. Vor jedem Push unbedingt `git status` und `git log` prüfen; ein Push erfolgt nicht automatisch.

```bash
MODE=git BIND_HOST=127.0.0.1 ORIGIN=http://127.0.0.1:1313 npx --yes decap-server@3.12.1
```

Danach `http://127.0.0.1:1313/admin/` öffnen. Der lokale Proxy hat **keine Authentifizierung** und darf niemals über `0.0.0.0` oder eine öffentliche Adresse erreichbar gemacht werden. `BIND_HOST=127.0.0.1` und die Origin-Begrenzung gehören deshalb zu jedem lokalen Start. Der `fs`-Modus ohne lokale Commits ist möglich, unterstützt aber den hier aktivierten Editorial Workflow nicht.

Die produktive Anmeldung ist **noch nicht konfiguriert**. Die Datei `static/admin/config.yml` verwendet derzeit die Netlify-OAuth-Basis-URL. Vor der produktiven Nutzung muss entweder die Netlify-Authentifizierung nach der [Decap-GitHub-Anleitung](https://decapcms.org/docs/github-backend/) eingerichtet oder `base_url` auf einen eigenen OAuth-Proxy umgestellt werden. Dabei auch die CSP in `static/_headers` anpassen. Niemals OAuth-Secrets, Tokens oder Passwortdateien ins Repository legen.

## Inhalte pflegen

Im CMS gibt es zwei Bereiche:

- **Einstellungen:** Name, E-Mail, Stadt, Zeitzone, Cal.com-URL und Aktivierung der Online-Buchung
- **Seiten:** Texte, SEO-Beschreibung, Menütitel, Karten, optionale Bilder und Markdown-Inhalt; oben wird die Sprache gewählt

Spanisch (`es`) ist die Basissprache. Technische Felder wie Sortierung und Sichtbarkeit werden zwischen den Sprachen dupliziert; Texte und Karten werden je Sprache übersetzt. Die Dateinamen müssen in allen Sprachordnern gleich bleiben, damit Hugo die Übersetzungen miteinander verknüpft.

Vor dem Livegang müssen alle eckigen Platzhalter ersetzt werden, insbesondere:

`[NAME]`, `[CITY]`, `[DURATION]`, `[PRICE]`, `[PRICE_PER_PERSON]`, `[BOOK_TITLE]`, `[TOPIC]`, `[PUBLICATION_DATE]`, `[LANGUAGES]`, `[STATUS]`, `[ADDRESS]`, `[EMAIL]` und `[HOSTING_PROVIDER]`.

Auch die übrigen eckigen Klammern mit Redaktionthinweisen in den Texten müssen entfernt oder durch echte Angaben ersetzt werden. Die Seitentitel in `hugo.toml` und die Werte in `data/settings.yaml` ebenfalls prüfen. Keine echten Qualifikationen, Erfolge oder rechtlichen Zusicherungen erfinden.

## Cal.com einrichten

1. In Cal.com Veranstaltungstypen für Probestunde, Einzelunterricht und Online-Unterricht anlegen.
2. Verfügbarkeiten und Zeitzone prüfen; voreingestellt ist `America/Havana`.
3. Die öffentliche Buchungs-URL in den CMS-**Einstellungen** als `calcomUrl` eintragen.
4. **Online-Buchung aktivieren** einschalten und die Buchungsseite in allen Sprachen testen.
5. Datenschutzerklärung und Impressum mit den tatsächlichen Anbieterdaten ergänzen und rechtlich prüfen lassen.

Die Website bindet Cal.com nicht als iframe ein. Bis ein Besucher den Buchungslink öffnet, werden keine Cal.com-Skripte oder Cookies von dieser Website geladen. Nach dem Klick gelten die Bedingungen und Datenschutzhinweise des Anbieters.

## Build und Tests

```bash
hugo --gc --minify --baseURL "https://www.example.org/" --destination public --panicOnWarning
python3 tests/test_site.py public "https://www.example.org"
```

Die Domain im Build-Befehl und im Testaufruf durch die echte Domain ersetzen. Die Tests prüfen 40 Inhaltsseiten und fünf 404-Seiten, Navigation, Sprachlinks, Canonical- und hreflang-Angaben, interne Links, lokale Ressourcen, Bild-Alternativtexte, Sitemap, `robots.txt`, Admin-Dateien und Security-Header.

Für die Livegang-Prüfung nach dem Ersetzen aller Platzhalter:

```bash
python3 tests/test_site.py public "https://www.example.org" --require-no-placeholders
```

Der Test erkennt zentrale Platzhalter und eckige Redaktionshinweise in den Inhaltsdateien; Markdown-Links werden dabei nicht als Platzhalter gewertet. Generierte Verzeichnisse wie `public/` und `resources/` nicht committen.

## Veröffentlichung

Der vorgesehene Weg ist Netlify; `netlify.toml` enthält Build-Befehl, Hugo-Version und Publish-Verzeichnis. Nach dem Merge des Pull Requests in `main`:

1. Repository in Netlify verbinden und die Einstellungen aus `netlify.toml` übernehmen.
2. Eigene Domain verbinden und HTTPS erzwingen. `DEPLOY_PRIME_URL` muss die gewünschte öffentliche URL liefern, damit Canonical- und Sitemap-Adressen stimmen.
3. Die in `static/_headers` definierten Header sowie die Public-CSP in den erzeugten HTML-Seiten nach dem Deployment tatsächlich im Browser oder mit `curl -I` kontrollieren. Andere Hosts müssen Admin-CSP, HSTS und die übrigen Header gegebenenfalls separat konfigurieren.
4. Produktive CMS-Anmeldung einrichten und mit einem weniger privilegierten Redaktionskonto testen.
5. Erst danach die Platzhalter-Seite durch die geprüften echten Inhalte ersetzen.

Es wurde kein Deployment ausgelöst. Ein Deployment, eine Domain-Änderung oder eine produktive Konfiguration bedarf einer gesonderten Freigabe.

## Sicherheit und Betrieb

- Die öffentliche Website ist statisch: kein PHP, keine Datenbank und kein serverseitiger Login.
- Öffentliche Seiten laden keine Skripte, Schriften, Bilder oder Analysen von Drittanbietern.
- Öffentliche Seiten erhalten eine strenge CSP über ein Meta-Element; `X-Content-Type-Options`, `X-Frame-Options`, Referrer-Policy, Permissions-Policy und HSTS stehen in `_headers`.
- Decap benötigt zur Laufzeit `unsafe-eval`. Diese Ausnahme steht ausschließlich in den CSP-Regeln für `/admin` und `/admin/*`, niemals in der Public-CSP. Die Admin-CSP wird über `_headers` ausgeliefert; der Host muss diese Datei unterstützen.
- GitHub-Konto mit 2FA schützen, `main` mit Branch Protection und Review-Pflicht absichern und CMS-Zugriffe auf die notwendigen Personen beschränken.
- Das Repository ist derzeit öffentlich. Keine Secrets, privaten Entwürfe oder sensiblen Personendaten committen; bei Bedarf die Sichtbarkeit ändern und den Hosting-Zugang entsprechend einrichten.
- Hugo und Decap CMS regelmäßig kontrolliert aktualisieren. Für Decap ist die Version in `static/admin/VERSION.txt` dokumentiert; nach einem Update Build, Tests und CMS-Anmeldung erneut prüfen.
- Der Git-Verlauf dient als zusätzliche Sicherung. Zusätzlich regelmäßige externe Backups des Repositories und der Hosting-Konfiguration einrichten.

## Sprache erweitern

1. In `hugo.toml` einen Sprachblock mit `locale`, `label`, `title`, `contentDir` und `params.description` ergänzen.
2. Einen Ordner `content/<code>/` mit denselben Dateinamen wie in den vorhandenen Sprachen anlegen und alle Texte übersetzen.
3. `i18n/<code>.toml` mit denselben Schlüsseln wie die anderen Sprachdateien anlegen.
4. Den Code in `static/admin/config.yml` unter `i18n.locales` ergänzen.
5. Den Code auch in `tests/test_site.py` unter `LANGUAGES` ergänzen und Build sowie Tests ausführen.

## Projektstruktur

- `content/<sprache>/`: redaktionelle Seiten und Übersetzungen
- `data/settings.yaml`: globale Kontakt- und Buchungseinstellungen
- `layouts/`: Hugo-Templates und wiederverwendbare Bereiche
- `assets/css/`: responsives Design
- `i18n/`: Oberflächentexte der Templates
- `static/admin/`: Decap CMS, Konfiguration und Lizenzdateien
- `static/_headers`: Security- und Cache-Header
- `tests/test_site.py`: automatisierte Ausgabe- und Strukturprüfungen
- `docs/BETREIBER.md`: kurze Schritt-für-Schritt-Anleitung für den Betreiber

Details zur redaktionellen Bedienung stehen in [docs/BETREIBER.md](docs/BETREIBER.md).
