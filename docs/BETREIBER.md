# Anleitung für den Betreiber

Diese Anleitung ist für die redaktionelle Arbeit gedacht. Technische Details stehen in der [README](../README.md).

## 1. Zuerst verstehen

Die Website ist als Entwurf angelegt. Sie enthält bereits alle Seiten und fünf Sprachen, aber noch keine echten persönlichen Angaben. Die Buchung ist deaktiviert und die CMS-Anmeldung für das öffentliche Hosting ist noch nicht eingerichtet.

Vor der Veröffentlichung müssen insbesondere Name, Stadt, Biografie, Qualifikationen, Preise, Buchinformationen, Kontaktdaten, Impressum und Datenschutzerklärung ergänzt werden. Rechtstexte sollten fachlich geprüft werden.

## 2. Texte ändern

1. Die lokale Website und den lokalen CMS-Proxy nach der README starten.
2. `http://127.0.0.1:1313/admin/` öffnen.
3. **Seiten** auswählen und die gewünschte Seite öffnen.
4. Oben die Sprache wählen. Spanisch ist die Basissprache.
5. Titel, Einleitung und Inhalt bearbeiten. Bei **Karten** können die drei Angebotstexte geändert werden.
6. Speichern und die geänderte Seite in der Website kontrollieren.
7. Dieselbe Seite in jeder anderen Sprache prüfen und fehlende Übersetzungen ergänzen.

Die Dateinamen nicht eigenmächtig ändern. Gleiche Dateinamen in den Sprachordnern sorgen dafür, dass der Sprachumschalter die richtige Übersetzungsseite öffnet.

Unter **Einstellungen** werden die globalen Angaben gepflegt: Name, E-Mail, Stadt, Zeitzone und Cal.com. Diese Angaben gelten für alle Sprachen.

## 3. Platzhalter ersetzen

Nach eckigen Klammern suchen. Großgeschriebene Angaben wie `[NAME]` oder `[PRICE]` sind zentrale Platzhalter. Längere Klammertexte sind Redaktionshinweise und müssen ebenfalls durch echte Inhalte ersetzt oder gelöscht werden.

Wichtige zentrale Platzhalter:

- `[NAME]`: Name des Schachlehrers
- `[CITY]`: Stadt in Kuba
- `[DURATION]`, `[PRICE]`, `[PRICE_PER_PERSON]`: Kursdauer und Preise
- `[BOOK_TITLE]`, `[TOPIC]`: Buchtitel und Thema
- `[PUBLICATION_DATE]`, `[LANGUAGES]`, `[STATUS]`: Buchdetails
- `[ADDRESS]`, `[EMAIL]`, `[HOSTING_PROVIDER]`: Kontakt-, Rechts- und Hostingangaben

Die Werte in `data/settings.yaml` und die Seitentitel in `hugo.toml` nicht vergessen. Keine erfundenen Abschlüsse, Turniererfolge oder Kundenstimmen veröffentlichen.

## 4. Terminbuchung aktivieren

1. Bei Cal.com ein Konto und die gewünschten Veranstaltungstypen einrichten.
2. Zeiten und Zeitzone festlegen. Die Website verwendet voreingestellt `America/Havana`.
3. Im CMS unter **Einstellungen** die öffentliche Cal.com-URL eintragen.
4. **Online-Buchung aktivieren** einschalten.
5. Eine Testbuchung durchführen und Bestätigungs-E-Mail, Zeitzone und Stornierungsprozess prüfen.
6. Die Datenschutztexte an die tatsächliche Cal.com-Nutzung anpassen.

Ohne URL und Aktivierung zeigt die Buchungsseite einen Hinweis, dass die Online-Buchung noch eingerichtet wird. Es wird kein falscher Buchungslink angezeigt.

## 5. Sprachen pflegen

Jede Seite existiert in Spanisch, Englisch, Französisch, Deutsch und Italienisch. Nach einer Änderung an der Basissprache müssen die anderen Fassungen fachlich geprüft werden. Nicht nur wortwörtlich übersetzen: Preise, Zeiten, Links und rechtliche Angaben müssen ebenfalls übereinstimmen.

Eine neue Sprache erfordert zusätzliche technische Einstellungen in `hugo.toml`, `static/admin/config.yml`, `i18n/` und `tests/test_site.py`. Die genaue Reihenfolge steht in der README unter **Sprache erweitern**.

## 6. Vor dem Livegang

- [ ] Alle eckigen Platzhalter und Redaktionshinweise ersetzt
- [ ] Biografie und Qualifikationen bestätigt
- [ ] Preise, Währung, Zahlungsbedingungen und Zeitzone geprüft
- [ ] Buchung mit einer Testbuchung geprüft
- [ ] Impressum und Datenschutzerklärung fachlich geprüft
- [ ] Eigene Domain und HTTPS eingerichtet
- [ ] Produktive CMS-Anmeldung eingerichtet und mit einem Redaktionskonto getestet
- [ ] GitHub mit 2FA und `main` mit Branch Protection gesichert
- [ ] Build und `python3 tests/test_site.py public "https://www.example.org" --require-no-placeholders` erfolgreich; Domain im Befehl ersetzen
- [ ] Security-Header auf der öffentlichen Domain kontrolliert
- [ ] Externe Backups eingerichtet

## 7. Regelmäßiger Betrieb

Inhalte über den Editorial Workflow als Entwurf bzw. Pull Request pflegen und vor dem Veröffentlichen prüfen. Hugo und Decap CMS kontrolliert aktualisieren. Nach jedem Update Website, Sprachlinks, Buchung und CMS-Anmeldung testen. Niemals Zugangstoken oder OAuth-Secrets in Inhaltsdateien, CMS-Konfiguration oder Commit-Nachrichten ablegen.
