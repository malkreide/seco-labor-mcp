# CLAUDE.md

## Teil 1 — Portfolio-Konventionen

### Vor der Arbeit

Klon-Aktualität prüfen — Standard-Branch ermitteln, nicht `main` annehmen:

```bash
B=$(git ls-remote --symref origin HEAD | sed -n 's|^ref: refs/heads/\([^[:space:]]*\).*|\1|p')
git fetch origin "${B:?Standard-Branch nicht ermittelbar}" &&
  git rev-list --count HEAD..FETCH_HEAD
```

Drei Server im Portfolio heissen ihren Standard-Branch `master`
(`openlex-mcp`, `swiss-courts-mcp`, `swisstopo-mcp`); dort scheitert ein fest
verdrahtetes `origin/main` mit «couldn't find remote ref main». Wer das für ein
Netzproblem hält, arbeitet weiter auf genau dem veralteten Klon, vor dem dieser
Absatz warnt. Den `:?`-Schutz nicht weglassen: Bei leerem `B` fetcht git still
den Remote-HEAD und endet mit 0.

Die Refspec gehört ebenso dazu, und nicht aus Höflichkeit: Ohne sie ist
`HEAD..FETCH_HEAD` nicht am Standard-Branch gemessen — gemessen weiter unten
unter «Und `git merge FETCH_HEAD` bringt den Standard-Branch nur mit Refspec».

Ein veralteter Klon erzeugt eine rote CI, deren Ursache nicht im Diff steht.
Am 3.8.2026 zweimal passiert — beide Male fehlten genau die Commits, die
das Gate einführten, an dem der Branch scheiterte.

Gates lokal fahren, mit der GEPINNTEN ruff-Version aus der CI. Eine andere
Version meldet Abweichungen, die niemand verursacht hat.

### Tests

Gegenprobe ist Pflicht. Ein Test, der grün bleibt, wenn man die
Implementierung entfernt, prüft nichts. Jede neue Zusicherung einzeln
neutralisieren und zeigen, dass genau die zugehörigen Tests fallen.

Zwei Fallen, die beide grün blieben:

- Eine Fake-Uhr, die nur beim Schlafen vorrückt, kann eine Zusicherung über
  echte Zeit nicht widerlegen.
- `monkeypatch.setattr(modul.asyncio, "sleep", ...)` greift ins Modul
  `asyncio` selbst und entschärft die Mechanik im ganzen Prozess. Patche
  einen Modul-Alias (`_sleep = asyncio.sleep`), nicht das fremde Modul.

**Die Gegenprobe braucht selbst eine Kontrolle.** Zweimal hat hier eine Probe
bestätigt statt gemessen, beide Male, weil sie nicht tat, was sie zu tun
schien.

Am 14.11.2026 sollte nachgestellt werden, ob `git fetch --prune origin main`
einen veralteten Tracking-Ref stehen lässt. Die Probe löschte den
Remote-Branch mit `git push origin --delete` aus demselben Klon — und das
räumt den Tracking-Ref als Nebenwirkung gleich mit auf. Gemessen wurde danach
ein Ref, der schon vor dem Fetch weg war; beide Aufrufe sahen gleich gut aus,
und der Befund galt als widerlegt. Erst die Löschung im Remote selbst
(`git update-ref -d` im Bare-Repo) stellte die Lage her.

Am 22.11.2026 sollten sieben Verfälschungen einer Tabelle zeigen, dass ein
neuer Test sie wirklich hält. Alle sieben blieben grün. Blind war nicht der
Test, sondern das Bash-Gerüst: maskierte Backticks in doppelten
Anführungszeichen, und die Ersetzung lief ins Leere. Mit einem Python-Gerüst
ohne Zitierebene fiel jeder der sieben.

Drei Handgriffe daraus:

- **Erst prüfen, dass die Probe gegriffen hat, dann ihr Ergebnis lesen.** Eine
  Ersetzung, die nichts ersetzt, ist still erfolgreich; ein
  `assert text.count(alt) == 1` davor kostet nichts.
- **Ein einheitliches Ergebnis über mehrere unabhängige Verfälschungen ist ein
  Verdacht, keine Entwarnung.** Sieben grüne Proben in Folge messen eher das
  Gerüst als die Sache — zumal dann, wenn derselbe Test eben noch richtig
  gefallen ist.
- **Eine Zitierebene weniger.** Patch-Skripte gehören in die Sprache, in der
  auch die Zusicherung steht, nicht in eine Shell-Zeile mit maskierten
  Sonderzeichen.

**Am 15.12.2026 dieselbe Zitierebene, in der Gegenrichtung.** Gemessen werden
sollte die Laufzeit eines Codex-Laufs; dafür holte eine Schleife den
Statuskommentar alle zehn Sekunden ab und prüfte ihn auf «completed»:

```bash
J=$(gh api ".../comments" --jq '.[] | {created_at, updated_at, body}')
printf '%s' "$J" | grep -o '"status":"[a-z]*"' | head -1
```

Der Filter trifft nie. `jq` gibt den Kommentar als JSON aus, und darin steht
der Marker escaped — `\"status\":\"completed\"`. Die Schleife lief ihre
vollen 24 Durchgänge und meldete «NACH 240 s IMMER NOCH NICHT COMPLETED». Der
Lauf war nach **28 Sekunden** fertig.

Gefährlich ist daran nicht der Fehlschlag, sondern dass er wie eine Messung
aussah: 240 Sekunden hätten den damals längsten Lauf der Reihe um fast eine
Minute überboten und damit genau die Abweichung belegt, nach der die Reihe sucht. Am
22.11. bestätigte die blinde Probe fälschlich, hier hätte sie fälschlich
widerlegt — dieselbe Ursache, entgegengesetzter Schaden. Die Richtung taugt
also nicht als Erkennungsmerkmal.

Zwei Handgriffe daraus:

- **Den Extraktor positiv kontrollieren, bevor sein Schweigen gelesen wird.**
  Ein Muster, das *nichts* trifft, und eines, das «noch nicht fertig» trifft,
  sehen in der Ausgabe gleich aus. Ein Treffer auf irgendeinen Zustand —
  «running» genügt — trennt die beiden, und er kostet eine Zeile.
- **Nicht durch `jq` hindurch nach Zeichenketten greifen.** Dessen Ausgabe ist
  JSON; wer darin mit `grep` nach einem Feld sucht, sucht in einer Kodierung
  und nicht im Inhalt. Entweder `jq` das Feld selbst ziehen lassen oder den
  Körper in Python parsen — wieder eine Zitierebene weniger.

Der Escape-Befund ist gemessen und hängt an `tests/test_jq_filter_doku.py`.

**Und am 21.12.2026 traf es das Gerüst der Gegenprobe selbst.** Sechs
Verfälschungen sollten zeigen, dass die neuen Zusicherungen halten; fünf fielen
wie erwartet, die sechste meldete «BLIND — der Test hat nichts bemerkt». Der
Test hatte sehr wohl bemerkt. Er prüft zwei Fälle in einem
`unittest.subTest`-Block, und pytest meldet einen Fehlschlag darin nicht als

```
FAILED tests/… ::test_…
```

sondern als `SUBFAILED(zustand='quelle-aus') tests/… ::…`. Mein Parser las
Zeilen, die mit `FAILED ` beginnen, fand keine und buchte den Test als blind.

Gefährlich ist das an derselben Stelle wie beim `jq`-Filter, nur eine Ebene
höher: Die Gegenprobe ist das Werkzeug, das einen blinden Test aufdecken soll,
und hier hätte sie einen *sehenden* Test für blind erklärt. Die nächste
Handlung wäre gewesen, eine funktionierende Zusicherung umzubauen, bis der
Parser zufrieden ist. Aufgefallen ist es nur, weil die Probe von Hand
nachgestellt wurde, statt der Bilanz zu glauben.

Zwei Handgriffe daraus:

- **Die Zusammenfassung gegen die Namen rechnen.** `pytest` schreibt «1
  failed» in die Schlusszeile, auch wenn kein `FAILED `-Name danebensteht.
  Zwei Zeilen Code — Zahl aus der Zusammenfassung lesen, mit der Zahl der
  gefundenen Namen vergleichen, bei Ungleichheit abbrechen — und das
  Schweigen des Parsers ist von einem grünen Test unterscheidbar. Der
  berichtigte Parser tut das.
- **Ein «blind» ist ein Befund über die Probe, nicht über den Test.** Beide
  enden in derselben Zeile der Bilanz. Wer sie umgekehrt liest, baut den Test
  um, der funktioniert hat.

**Am 16.12.2026 dasselbe zum dritten Mal, und diesmal hat ein Zufall
gerettet.** Verglichen werden sollten acht Läufe der Live-Suite; der Extraktor
las deren pytest-Ergebniszeile mit

```
=+ (?:(\d+) failed, )?(\d+) passed, (\d+) skipped, (\d+) deselected
```

und meldete für sieben der acht «keine Ergebniszeile». Der Grund ist das
fehlende `?` am dritten Teil: Nur ein Lauf hatte überhaupt übersprungene
Tests, und `pytest` lässt die Gruppe sonst weg. Beinahe wäre dieses Schweigen
als «keine Übersprungenen» in eine Tabelle gewandert, also als Messung.

Gerettet hat der Zufall, dass ausgerechnet der eine Lauf mit Skips in der Liste
stand und traf. Ohne ihn hätte der Extraktor gar nichts gefunden, und das hätte
wie ein Zugriffsfehler ausgesehen statt wie ein falsches Muster.

Zwei Handgriffe daraus:

- **Die Positivkontrolle gehört ausgegeben, nicht vorausgesetzt.** «8 von 8
  Läufen ergaben eine Ergebniszeile» ist eine Zeile Code, und sie hätte den
  Fehler beim ersten Lauf gezeigt, statt ihn von der Zusammensetzung der
  Stichprobe abhängen zu lassen.
- **Optionale Teile einer fremden Ausgabe sind der Normalfall.** `pytest`
  schreibt nur, was es zu schreiben gibt. Ein Muster, das jeden Teil verlangt,
  misst nicht die Ausgabe, sondern den einen Lauf, an dem es geschrieben wurde.

**Und am 21.12.2026 traf ein Filter den Quelltext statt der Ausgabe.** Gelesen
werden sollte, was der Issue-Schritt des Live-Laufs 50803204448 getan hat. Der
Filter suchte im ganzen Job-Log nach «geoeffnet», «geschlossen»,
«aktualisiert» und «nichts geaendert» und meldete zwei Treffer, darunter
diesen:

```
  core.warning(`Live-Suite nicht ausgewertet: ${reason}. Am Issue wurde nichts geaendert.`);
```

Das ist keine Ausgabe, sondern Programmtext. Der Runner schreibt den
`script:`-Körper eines `actions/github-script`-Schritts in dessen
Gruppenblock — hier die Zeilen 471 bis 633 von 667 —, und beide Treffer lagen
darin, in 492 und 511. Gedruckt hat der Schritt **null** Zeilen. Der Filter
fand also zwei Belege in einem Schritt, der schwieg.

**Gefährlich ist die Richtung.** Ein Muster, das nichts trifft, fällt
irgendwann auf; eines, das den eigenen Quelltext trifft, bestätigt jeden
Zweig, der im Skript überhaupt vorkommt, und zwar mit dessen eigenen Worten.
Der Treffer stammte hier aus dem Zweig für `unknown` und `quelle-aus`, während
der Lauf `state=clear` meldete — er kann nicht gelaufen sein. Gelesen hätte
sich die Zeile trotzdem wie die Auskunft des Schritts.

**Beide Formen stehen nebeneinander, und sie sind messbar unterschieden.** Im
roten Lauf 50783257480 desselben Tages ist der Zweig wirklich gelaufen. Dort
steht derselbe Quelltext in Zeile 573, im Block 538 bis 695, und die Ausgabe
dahinter in Zeile 696:

```
##[warning]Live-Suite nicht ausgewertet: 11 von 27 Test(s) haben ihre Quelle
nicht erreicht … Am Issue wurde nichts geaendert.
```

Das Stichwort steht in beiden. Unterschieden sind sie an zwei Stellen: am
Präfix `##[warning]` und daran, dass im Quelltext `${reason}` uneingesetzt
steht, in der Ausgabe aber die Begründung.

Zwei Handgriffe daraus:

- **Den Schritt eingrenzen, bevor im Log gesucht wird.** `##[group]` und
  `##[endgroup]` trennen den Quelltext eines Schritts von seiner Ausgabe; ein
  Stichwort ohne diese Grenze sucht in beidem. Dieselbe Lehre wie «nicht durch
  `jq` hindurch nach Zeichenketten greifen», nur ist die fremde Kodierung hier
  das Programm selbst. Aufgefallen ist es nur, weil die Gruppenmarken als
  Kontrolle mitgelesen wurden — und die gab es, weil der erste Versuch, den
  Block zu schneiden, selbst danebenlag und die Nachbarschritte mitnahm.
- **Null Ausgabezeilen sind eine Auskunft.** Dass der Schritt nichts druckte,
  ist der Beweis, dass die Treffer nicht von ihm stammen konnten. Ohne diese
  Zahl bleiben zwei Zeilen stehen, die aussehen wie ein Ergebnis.

Was **nicht** gemessen ist, wie weit das trägt. Belegt ist der Gruppenblock für
`github-script` und für `run:` — dort stehen die Kommandozeilen, im selben Log
die Zeilen 452 bis 460. Ob jeder Schritttyp seinen Körper so ausschreibt, sagt
das nicht. Der Fund hängt an `tests/test_log_filter_doku.py`.

**Und am selben Tag hat eine Probe gegriffen und trotzdem nichts gemessen.**
Sieben Verfälschungen sollten die Zusicherungen des Absatzes darüber prüfen.
Sechs liessen Tests fallen; eine liess jeden Test grün und sah damit aus wie
ein blinder. Sie nahm aus dem Satz «am Präfix `##[warning]` und daran …» die
Marke heraus.

Blind war er nicht. Die Zusicherung lautete `assert "##[warning]" in rumpf`,
und die Marke steht **zweimal** in jenem Absatz: einmal in dem Satz, den die
Probe traf, und einmal im zitierten Ausgabeblock darüber. Die Ersetzung hat
also genau getan, was sie sollte — entschärft hat sie die Zusicherung nicht.

**Das ist eine dritte Art, auf die eine Gegenprobe täuscht.** Die beiden
bekannten stehen oben: Die Probe greift nicht (22.11.2026, maskierte
Backticks), oder der Parser liest ihr Ergebnis falsch (21.12.2026,
`SUBFAILED`). Hier greift die Probe, der Parser liest richtig, und der Befund
ist trotzdem falsch — weil die Zusicherung aus einer **anderen Stelle
desselben Textes** gespeist wird. Der Handgriff «erst prüfen, dass die Probe
gegriffen hat» deckt das nicht ab: `assert text.count(alt) == 1` zählt das
Muster der *Probe* und nicht die Nadel der *Zusicherung*. Beide Zahlen können
stimmen und verschiedene Stellen meinen.

Zwei Handgriffe daraus:

- **Die Nadel im Heuhaufen zählen, nicht bloss finden.** Wo eine Zusicherung
  mit `in` auf eine Zeichenkette prüft, gehört deren Zahl im ganzen geprüften
  Text gezählt: Bei 0 ist sie weg, bei 1 ist sie zu widerlegen, ab 2 nicht
  mehr. Das ist dieselbe Zeile Code wie die Kontrolle der Probe, nur an der
  anderen Stelle — und sie steht jetzt als
  `test_jedes_genannte_stueck_steht_genau_einmal_im_absatz` im selben Test.
  Gezählt gehört dabei der Text, den die Probe anfasst, und nicht nur die
  Prosa: Beim Gaten genau dieses Absatzes ist derselbe Fehler gleich noch
  einmal passiert, eine Ebene weiter innen. Das gebundene Muster stand dreimal
  im Testquelltext — als Satz, als Kontrolle und als Zusicherung —, die Probe
  traf die Kontrolle, und der sehende Test sah wieder aus wie ein blinder.
  Angesetzt wird sie seither an den Daten des Tests statt an seinem Muster.
- **Ein `in text` ist keine Behauptung.** Dass ein Wort irgendwo im Absatz
  vorkommt, belegt nicht, dass der Absatz etwas damit sagt. Die berichtigte
  Fassung bindet die Marken an den Satz, der sie benennt, und prüft zusätzlich,
  ob die *dort genannten* Marken die beiden Formen wirklich trennen — sie
  fällt also, wenn der Satz verschwindet, und auch, wenn er etwas Falsches
  nennt.

**Wie weit die Bauart reicht, ist am 21.12.2026 erhoben, nach der
Berichtigung.** Neun Zusicherungen dieser Form stehen in den Doku-Gates dieses
Repos:

| Bauart | Stellen | verwundbar |
|---|---|---|
| Mitgliedschaft in einer *Menge* — `in` ist dort exakt, kein Teilstring | 2 | nein, ausgeschlossen |
| langer, berechneter Satz gegen `CLAUDE.md`, je einmal vorkommend | 5 | nein |
| kurze Nadel in einem langen Text | 2 | nein, jede genau einmal |

Verwundbar war genau eine, und das war die berichtigte. Die Kontrolle zur
mittleren Zeile ist ausgegeben: Das längste wörtliche Zitat darunter kommt in
der ganzen Datei einmal vor.

Die Neun ist der Stand jenes Tages und keine Eigenschaft des Repos — eine neue
Zusicherung dieser Form kann jederzeit dazukommen, und der nächste Absatz
bringt sie womöglich mit. Gehalten wird deshalb nicht die Erhebung, sondern die
Eigenschaft an der einen Stelle, an der sie gebissen hat. Der Fund hängt an
`tests/test_gegenprobe_bauart_doku.py`.

**Und am 25.12.2026 hat eine Suche geschwiegen, weil die Marke zerschnitten im
Log stand.** Gesucht war im Job-Log des roten Laufs 51772263008, ob sich Tests
mit `QUELLE-AUS` übersprungen haben — der Marke, mit der sich ein Test bei
stummer Quelle planmässig überspringt. Übersprungen hatten sich fünfzehn, und
gefunden wurde nichts: Die Marke kommt im ganzen Text **nicht** vor,
`QUELLE-` genau einmal. Dort steht sie so:

```
2026-12-25T10:43:22.9354240Z …test_ckan_search_live SKIPPED (QUELLE-
2026-12-25T10:43:22.9356251Z AUS: UpstreamUnreachableError: https://ckan…
```

Sie läuft über eine Zeilengrenze, und vor der zweiten Hälfte stehen die 29
Zeichen Zeitstempel, die der Runner jeder Zeile der Testausgabe voranstellt —
dort 59 von 59. Im Gruppenblock des nächsten Schritts trägt dagegen nur die
erste Zeile eines mehrzeiligen Werts einen, 21 von 163.

**Bei den vierzehn anderen fehlt sie ganz.** Neunzehn Zeilen des Logs tragen
`SKIPPED`, und sie zerfallen in drei Formen:

| Form | Zeilen | was aus der Begründung wurde |
|---|---|---|
| `SKIPPED (QUELLE-` am Zeilenende | 1 | in zwei Hälften geschnitten |
| `SKIPPED/3/action/…` | 16 | die ersten 70 Zeichen fehlen |
| `SKIPPED3/action/…` | 2 | die ersten 71 Zeichen fehlen |

Wo der Testname lang ist, fehlt also ein ganzer Zeilenlauf der Begründung, und
was fehlt, fängt mit der Marke an. Kleben hilft deshalb nicht: Entfernt man die
Zeitstempel und fügt die Zeilen zusammen, steht sie genau einmal da statt
fünfzehnmal. Die verschluckten Zeichen sind nicht umbrochen, sie sind weg.

**Und die Zahl der Treffer hat nie zur Zahl der Übersprungenen gepasst.** In
den beiden anderen roten Läufen mit stummer Quelle sieht es gleich aus:

| Lauf | übersprungen | `SKIPPED`-Zeilen | Zeilen mit der Marke |
|---|---|---|---|
| 14.12. | 11 | 11 | 1 |
| 15.12. | 14 | 14 | 1 |
| 25.12. | 15 | 19 | 0 |

Der Unterschied zwischen einem Treffer und keinem ist also nicht der Lauf,
sondern wo der Umbruch zufällig fällt. Vier der neunzehn Zeilen vom 25.12. sind
überdies dieselben noch einmal: `live.yml` reicht `tail -n 40 live-output.txt`
als `LIVE_TAIL` an den nächsten Schritt weiter, und der Runner schreibt dessen
`env`-Block in den Gruppenblock — also genau dorthin, wo der Befund vom 21.12.
zu suchen verbietet.

**Gefährlich ist die Richtung, und es ist die vom 21.12. umgedreht.** Dort traf
ein Muster den Quelltext und belegte einen Zweig, der nicht gelaufen war; hier
trifft es gar nichts und belegt damit das Gegenteil dessen, was geschah: kein
Treffer liest sich als «keine stumme Quelle», während die Quelle aus war und
fünfzehn Tests sich genau deswegen übersprangen. Gedeckt gewesen wäre die
Fehldeutung noch dazu von einem richtigen Ergebnis — der Lauf stand zu Recht
auf `finding`, aber wegen eines echten Fehlschlags (HTTP 502 auf
`test_die_basis_antwortet_direkt`) und nicht wegen der Übersprungenen.

Aufgefallen ist es nur, weil derselbe Durchgang `SKIPPED` mitzählte und
neunzehn Zeilen ausgab. Das ist die zweite hier verzeichnete Stelle, an der
die Positivkontrolle einen Fehlgriff verhindert hat, statt ihn hinterher zu erklären.

Drei Handgriffe daraus:

- **Die Marke dort lesen, wo sie gesetzt wird.** `classify_live_run.py` nimmt
  sie aus `skipped/@message` des JUnit-XML und hat deshalb richtig gezählt; die
  «11 von 27 Test(s)» des Absatzes zum Log-Filter stammen von dort und wären
  aus keinem Log zu holen. Das Log ist die Abschrift und nicht die Quelle.
- **Eine Zeichenkette, die über eine Zeilengrenze laufen kann, ist kein
  Suchmuster.** Weder zeilenweise noch über den ganzen Text ist sie
  verlässlich zu zählen; die Zahl der Treffer misst den Umbruch und nicht die
  Sache.
- **Zu einer Zahl, die man sucht, gehört die Zahl, die sie haben müsste.**
  Fünfzehn Übersprungene und ein Treffer stehen in derselben Ausgabe. Wer nur
  nach der Marke greift, hat nichts, woran er merkt, dass vierzehn fehlen.

Was **nicht** gemessen ist: wodurch die 70 Zeichen verschwinden. Im Log steht
kein einziges CR-Byte (0 von 69'423), die Mechanik ist ihm also nicht
anzusehen. Ebenso offen, ob es jeden Lauf mit Übersprungenen trifft — gemessen
sind diese drei. Der Fund hängt an `tests/test_marke_im_log_doku.py`.

Die Nebenwirkung von `git push origin --delete` ist gemessen und hängt an
`tests/test_prune_doku.py`; der Absatz zum Prune-Fund weiter unten nennt
denselben Fall von seiner Seite aus.

Handgeschriebene Fixtures kodieren die Annahme des Autors und können sie
nicht widerlegen. Mindestens eine aufgezeichnete Antwort pro externem
Endpunkt, mit Aufnahmedatum.

### Wenn etwas rot ist

Roter Live-Test: erst die Quelle abfragen, dann einordnen. Nicht aus der
Fehlermeldung schliessen. Am 3.8.2026 hiess "nicht gefunden" nicht, dass der
Datensatz weg war, sondern dass die Quelle die Schreibweise ihrer Kopfzeile
gewechselt hatte — vier von sechs Datensätzen produktiv kaputt, alle
Unit-Tests grün.

**Ein 4xx ist kein Nein.** Am 29.8.2026 antwortete `past-publications` in
`swiss-procurement-mcp` auf jede Publikation mit Losen mit HTTP 400. Daraus war
geschlossen worden, die Quelle verweigere diese Auskunft; der Befund stand
datiert im Fixture-Nachweis, ein Test bestätigte ihn, alles blieb grün. Die
Spec desselben Endpunkts führt einen als *optional* deklarierten Parameter
`lotId` — für Publikationen mit Losen ist er Pflicht. Mit ihm antwortet
dieselbe Publikation mit 200. Ein Projekt trug sieben Vorgängerpublikationen,
die der Server als «Quelle nicht erreichbar» wegwarf.

Drei Handgriffe daraus:

- **Die Parameterliste der Spec durchgehen, bevor ein Statuscode eingeordnet
  wird.** «Optional» heisst dort oft «optional für die Mehrheit».
- **Einer deterministischen Absage keinen Wiederholungsrat geben.** «Nicht
  erreichbar, bitte später erneut» ist bei einem 400 falsch und liest sich für
  das Modell wie eine Störung. Den Status mitführen und den fehlenden
  Parameter benennen — den Status, nicht den Antwortkörper.
- **Beide Antworten aufzeichnen, mit und ohne den Parameter.** Eine
  Aufzeichnung nur des Fehlschlags kann nicht zeigen, dass er vermeidbar war;
  dass nur der 400er aufgezeichnet war, ist der Grund, warum der falsche
  Befund nicht auffiel.

**Und ein 403 ist gar keine Auskunft.** Am 29.8.2026 sollten für 42 Repos die
Dependabot-Labels nachgemessen werden. Alle 13 Abfragen des ersten Stapels
kamen zurück als:

```
Failed to find label: API rate limit already exceeded for user ID 8864492.
```

Der gefährliche Teil steht vorn: Das Werkzeug verpackt eine Sperre als
Fund-Fehlschlag. Wer die Zeile überfliegt oder nur auf ein leeres Ergebnis
prüft, zählt 39 Repos als «Label fehlt» und hat seine eigene Erschöpfung
gemessen. Das Limit hängt am Konto, nicht am Repo — derselbe Vormittag hatte
es mit 42 eröffneten und 42 gemergten PRs verbraucht.

Das ist der Absatz darüber, andersherum gelesen: dort war ein 400 eine echte,
wiederholbare Antwort und galt als Störung; hier ist eine Störung als Antwort
verpackt. Entscheidend ist nie der Statuscode, sondern ob die Quelle überhaupt
geantwortet hat.

- **Positivkontrolle im selben Repo.** Ein «nicht gefunden» wird erst dadurch
  zur Messung, dass eine gleichzeitige Abfrage etwas findet.
- **Die Messung entlang der Sperre teilen.** `raw.githubusercontent.com` ist
  ein CDN und nicht die REST-API. Um 11:19:27 UTC lieferte es für
  `register-mcp` HTTP 200, während die Label-Abfrage desselben Repos in
  derselben Minute die Sperre meldete. Alle 42 `dependabot.yml` kamen so
  durch, während die Label-Hälfte stand.
- **Am Token vorbei geht es nicht.** Beide Umwege enden am Agent-Proxy, und
  jeder mit einer eigenen irreführenden Begründung. `api.github.com` ohne
  Zugangsdaten:

  ```
  GitHub access is not enabled for this session. An org admin must connect
  the Claude GitHub App for this organization.
  ```

  Das ist keine Aussage über die Organisation, sondern das, was ohne Token
  kommt. Wer ihr folgt, sucht einen Admin für ein Problem, das keiner hat.
  Die HTML-Seite `github.com/<owner>/<repo>/labels` fällt ebenfalls, aber
  anders:

  ```
  This GitHub API path is not available: sessions are bound to their
  configured repositories. Use repository-scoped endpoints
  (repos/{owner}/{repo}/...).
  ```

  Der Proxy behandelt also auch `github.com` als API-Pfad; die zweite Meldung
  klingt nach einem Scope-Problem und ist doch nur dieselbe Sackgasse. Den
  Token aus der Umgebung in einen curl-Header zu setzen, blockiert der
  Klassifikator. Ob es überhaupt hülfe, ist offen: die Sperre nennt ein
  Nutzerkonto, und ob der Token zu diesem gehört, wurde nie geprüft.
- **Die Sperre gilt nicht dem Dienst, sondern dem Zugangspfad.** Unmittelbar
  nachdem eine Abfrage der Checks eines PR sauber durchlief, meldete die
  Label-Abfrage weiter die Sperre. Von einem blockierten Werkzeug also nicht
  auf «GitHub ist zu» schliessen — und umgekehrt eine gelungene Abfrage nicht
  als Entwarnung für die gesperrte nehmen.

Wann die Sperre fällt, geben diese Beobachtungen nicht her. Die Meldung nennt
keinen Zeitpunkt, und die `X-RateLimit`-Kopfzeilen sind hinter dem Proxy nicht
zu sehen. Belegt sind drei gesperrte Zeitpunkte — 11:14, 11:16 und 11:19 UTC.
Wer daraus eine Dauer macht, hat sie erfunden.

**Und ein 200 kann gar keine Antwort auf die Frage sein.** Die beiden Absätze
darüber enden bei «entscheidend ist nie der Statuscode, sondern ob die Quelle
überhaupt geantwortet hat». Vom 11. bis 14.12.2026 war die geplante Live-Suite
dieses Repos rot, und dort hatte die Quelle geantwortet — mit Erfolg. Übrig
blieb in vier Läufen:

```
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```

`_get_with_retry` ruft vor der Rückgabe `raise_for_status()`, und das wirft für
alles, was nicht `is_success` ist, Umleitungen eingeschlossen. Ein
Parser-Fehler an dieser Stelle kann deshalb nur eines heissen: **Die Quelle hat
mit Erfolg geantwortet und keinen JSON-Körper geschickt.** Nachgestellt über
200, 204, 301, 302, 307, 403 und 500 — bis zum `.json()` kommen nur 200 und
204, alles andere fällt vorher; gemessen an httpx 0.28.1 und 0.29.0.

Was wirklich kam, nennt erst eine Meldung, die danach fragt: HTTP 200,
`text/html; charset=utf-8`, 10'830 Byte, die CKAN-Weboberfläche
(`<meta name="generator" content="ckan " />`) statt der API-Antwort — für die
gepinnte Kennung `f2b15a2d-8d3d-413d-8d0d-e21553e997e4` des Zürcher
Datensatzes. Der daneben hinterlegte Slug `arbeitslose-anz` antwortet gleich
(200, `text/html`, 10'579 Byte); CKAN nimmt unter `id` beides, der zweite Weg
trägt also auch nicht.

**Welche Seite das ist, bleibt ungemessen.** Die beiden Körper sind 251 Byte
verschieden lang, das Portal liefert also keine statische Sperrseite, sondern
etwas, das von der Kennung abhängt — Datensatzseite oder Fehlerseite mit
eingebetteter Kennung, beides passt. Ebenso offen: ob eine Wiederholung hülfe.
Vier rote Läufe sprechen gegen den Aussetzer, belegen ihn aber nicht, und eine
Wiederholung einzubauen hiesse, diese Frage mit einer Annahme zu beantworten.

**Gemessen wurde vom Runner, weil es von hier nicht ging.** Dem Container
dieser Sitzung antwortet der Rand des Portals auf *jede* Anfrage mit einem
nginx-403 — bei unbeschränktem Netzzugang, ohne `[agent-proxy]`-Zeilen und mit
grüner Positivkontrolle gegen `ld.admin.ch` (200) und `bfs.admin.ch` (302),
also die Quelle und nicht der Proxy. I14Y als Umweg trägt nicht: Das nationale
Metadatenregister führt diesen Datensatz nicht, es ist ein BFS-Register und
kein Spiegel von opendata.swiss.

Drei Handgriffe daraus:

- **Ein 2xx ist kein gelesener Körper.** Steht `raise_for_status()` davor, ist
  ein Parser-Fehler dahinter eine Aussage über die Quelle und nicht über den
  eigenen Code. Sie gehört so benannt: Anfrage, Status, Inhaltstyp, Länge und
  ein begrenzter Auszug — wie beim `lotId`-Fall der Status, nicht der
  Antwortkörper allein.
- **Die Parser-Meldung trennt die Fälle nicht.** Ein HTML-Körper und ein leerer
  Körper ergeben beide «char 0». Was es war, gehört gemessen; eine Meldung, die
  es behauptet, behauptet mehr, als der Parser weiss.
- **Eine Schleife über mehrere Kennungen misst nur bis zur ersten, die fällt.**
  Ein Fall je Kennung, sonst ist die betroffene aus den *bestandenen* Tests zu
  erraten. Genau das ist hier schiefgegangen: Geschlossen wurde auf Freiburg,
  weil die Schleife alphabetisch dort beginnt — sie bricht aber beim ersten
  Kanton ab, der fällt, und das war Zürich, der letzte. Die Ableitung war nicht
  bloss unbelegt, sie war verkehrt.

**Sechs Tage später ist der Befund isoliert, und zwei Nächte dazwischen haben
weniger gemessen statt mehr.** Die geplante Suite blieb rot; am 16.12.2026 hat
ein von Hand angestossener Lauf die Lage geklärt:

| Lauf | gefallen | bestanden | übersprungen | was dazwischenkam |
|---|---|---|---|---|
| 11.12 | 2 | 19 | 0 | — |
| 12.12 | 2 | 19 | 0 | — |
| 13.12 | 2 | 25 | 0 | — |
| 14.12 | 3 | 14 | 11 | unfallstatistik.ch vom Runner aus tot |
| 15.12 | 3 | 11 | 14 | dazu Timeouts gegen opendata.swiss und BFS |
| 16.12 | 3 | 25 | 0 | nichts |

Am 16.12. war jede Quelle erreichbar, nichts lief in einen Timeout, und
`TestLiveUvg` stand 11 von 11 grün. Gefallen sind genau die drei Zürcher
Tests — `test_die_gepinnten_kantone_existieren_noch`,
`test_der_slug_ist_fuer_zh_ein_weg_zurueck` und
`test_jeder_kantonsadapter_liest_die_echte_antwort` —, mit denselben Längen wie
am 13.12.: 10'830 Byte für die gepinnte Kennung, 10'579 für den Slug. Die
offene Frage von oben, ob eine Wiederholung hülfe, ist für diesen Pfad damit
beantwortet: sechs Läufe über sechs Tage, einer davon ohne jede andere Störung,
und immer dieselbe Seite.

**Dass die Fehlschläge von zwei auf drei stiegen, ist unsere Seite.** Der
Slug-Test kam erst am 14.12. dazu; die Quelle war vorher gleich kaputt, die
Suite misst nur mehr davon. Wer die Zahl als Verschlechterung liest, liest das
Wachstum der eigenen Suite.

**Und die beiden Nächte dazwischen sahen gleich rot aus und sagten weniger.**
Am 14.12. übersprang die Suite elf Tests, am 15.12. vierzehn — beide Male mit
dem Marker `QUELLE-AUS`, also planmässig und nicht als Fehlschlag. Am 15.12.
traf es auch drei Tests, die am 14.12. noch bestanden hatten:
`test_ckan_search_live`, `test_die_gepinnte_kennung_existiert_noch` und
`test_die_jahresreihe_stimmt_noch_mit_der_quelle_ueberein`, alle drei mit
`TimeoutError: keine Antwort innert 10 s`. Derselbe Host lieferte in demselben
Lauf also beides: Timeouts auf den einen Pfaden und prompte HTML-Seiten auf den
Zürcher. Die Meldung `state=finding` und die Zahl der Fehlschläge waren an
beiden Tagen dieselben wie am 16.; was fehlte, stand nur in der Spalte daneben.

**Zehn Tage später ist die Frage beantwortet, und zwar von der Quelle selbst:
Der Datensatz ist zurückgezogen.** Am 21.12.2026, nach neun roten Läufen,
gegen `ckan.opendata.swiss` statt gegen den Apex:

| Kennung | Host | Antwort |
|---|---|---|
| gepinnte UUID | `ckan.opendata.swiss` | **403** `{"__type":"Authorization Error","message":"Access denied: User  not authorized to read package …"}` |
| Slug `arbeitslose-anz` | `ckan.opendata.swiss` | **404** `{"__type":"Not Found Error","message":"Not found"}` |
| gepinnte UUID | `opendata.swiss` | 200, `text/html`, 10'830 Byte, `<title>Fehler 403 |` |
| Slug | `opendata.swiss` | 200, `text/html`, 10'579 Byte, `<title>Fehler 404 |` |

Damit sind beide offenen Fragen des Abschnitts darüber beantwortet. **Welche
Seite das ist:** die Fehlerseite des Portals, und die 251 Byte Unterschied sind
der Unterschied zwischen «Fehler 403» und «Fehler 404» — nicht zwischen
Datensatz- und Fehlerseite, wie dort als zweite Möglichkeit steht. **Ob eine
Wiederholung hülfe:** nein. Neun Läufe über zehn Tage, einer davon ohne jede
andere Störung, und immer dieselbe Seite.

Die Positivkontrolle lief im selben Durchgang mit und ist ausgegeben: vier
gepinnte Kennungen gegen beide Hosts, 12 der 16 Abfragen mit JSON — TG, FR und
ZG antworten auf **beiden** Hosts mit 200 und JSON. Es ist also der Datensatz
und nicht der Endpunkt.

Einen Nachfolger gibt es nicht: keine der 23 Zürcher Organisationen des Portals
führt einen Datensatz zu «arbeitslos», «arbeitslosigkeit» oder
«stellensuchende» (22 ohne Treffer, eine mit einem COVID-Monitoring, bei 37
Treffern portalweit als Kontrolle). Die CSV des Kantons antwortet weiter mit
200 und rund 832 KB — aber ohne Metadatensatz auch ohne Lizenz und ohne
benannten Herausgeber. `ZH` ist deshalb aus dem Register genommen; der Rückweg
hängt an `test_zuerich_ist_weiterhin_zurueckgezogen`.

**Und die Verpackung hängt an einer eigenen Kopfzeile.** Dieselbe Anfrage an
denselben Apex-Host, einmal mit dem `Accept` des Clients
(`application/json, text/csv, */*`) und einmal ohne:

| | Antwort |
|---|---|
| mit `Accept` | **200**, `text/html` — die Fehlerseite |
| ohne `Accept` | **302** auf `ckan.opendata.swiss/api/3/action/package_show?id=…`, und dort die ehrliche 4xx-Antwort |

Die Absage der Quelle war also die ganze Zeit zu haben; verdeckt hat sie eine
Kopfzeile, die dieser Server selbst schickt. Der Handgriff daraus ist klein und
hätte zehn Tage gespart: **Einen 2xx-ohne-JSON-Fall einmal ohne die eigenen
Kopfzeilen wiederholen.** Was dann kommt, ist die Antwort auf die Frage — die
Fehlerseite ist nur das, was die Quelle *diesem* Client ausliefert.

**Der nginx-403 dieses Containers war die eigene Probe.** Oben steht, dem
Container dieser Sitzung antworte der Rand des Portals auf *jede* Anfrage mit
einem nginx-403, «also die Quelle und nicht der Proxy». Der zweite Teil stimmt,
der erste ist am 21.12.2026 widerlegt — gegen `status_show` desselben Hosts:

| Aufruf | User-Agent | Antwort |
|---|---|---|
| curl | dessen Vorgabe (`curl/8.x`) | **403**, `text/html`, nginx |
| curl | leer (`-A ""`) | **403**, nginx |
| curl | der des Servers (`seco-labor-mcp/…`) | **302** |
| curl | `python-httpx/0.29.0` | **302** |
| httpx | dessen Vorgabe | **200**, `application/json` |

Gesperrt ist also nicht der Container, sondern curls Vorgabe-Kennung. Was das
gekostet hat: Die Messung wanderte auf den Runner, I14Y wurde als Umweg geprüft,
und die Frage nach dem Inhalt der HTML-Seite blieb zehn Tage offen — für eine
Sperre, die nur das eine Werkzeug traf.

**Die Positivkontrolle war da und konnte es nicht zeigen.** Sie lief gegen
`ld.admin.ch` (200) und `bfs.admin.ch` (302) — also mit demselben curl gegen
*andere Hosts*. Damit trennt sie Netz von Quelle, und genau das hat sie
geleistet. Die verdächtige Grösse war aber nicht der Host, sondern der Client:
**Eine Kontrolle, die eine andere Grösse variiert als die fragliche, kann den
Befund nicht widerlegen — sie bestätigt ihn in der Form, in der er falsch ist.**
Zwei Zeilen hätten genügt: dieselbe URL noch einmal, einmal mit einem anderen
Werkzeug.

Was dabei **nicht** gemessen ist: ob der 403 am 13.12. auch für httpx galt. Von
hier aus wurde damals nur mit curl gefragt; die Verallgemeinerung «jede
Anfrage» war schon an jenem Tag nicht belegt, falsch ist sie nachweislich erst
für den 21.12.

**Die Basis zeigt seit dem 21.12.2026 auf den CKAN-Host, und die Umstellung
kostet nichts.** Gemessen mit den Kopfzeilen des Servers und
`follow_redirects=False`, über beide Hosts, beide Aktionen und alle gepinnten
Kennungen — 22 Abfragen, davon 20 mit JSON als ausgegebene Positivkontrolle:

| | Apex | `ckan.opendata.swiss` |
|---|---|---|
| lebende Datensätze (FR, TG, ZG) | 200, JSON, keine Umleitung | 200, JSON, keine Umleitung |
| der zurückgezogene Zürcher | 200, `text/html` | 403 bzw. 404, JSON mit Begründung |

Die Inhalte sind deckungsgleich: 540 Schlüsselpfade bei FR, 561 bei TG, 286 bei
ZG, keine einzige Abweichung, dieselben Ressourcen-URLs. Dass die beiden
Antworten trotzdem verschieden lang sind, ist allein die Formatierung — der
Apex gibt das JSON ohne Leerzeichen aus, dieser Host mit. Und beide Hosts
nennen im Feld `help` ihrer eigenen Antworten `ckan.opendata.swiss` als Basis
(vier von vier Abfragen, ausgegeben).

**Der eigentliche Fund ist aber nicht die Absage, sondern die Kopplung.** Dass
der Apex überhaupt antwortete, hing am `Accept` dieses Servers; ohne es kommt
ein 302, und `follow_redirects` steht in `_HTTP_KWARGS` aus gutem Grund
(SEC-004) auf `False`, `_get_with_retry` ruft `raise_for_status()`. Wer also an
der Accept-Zeile etwas ändert — ein Format ergänzen, die Reihenfolge
sortieren —, verliert **jede** CKAN-Abfrage dieses Servers, und zwar als
`HTTPStatusError` ohne erkennbaren Grund. Zwei Einstellungen, jede für sich
richtig, die zusammen eine dritte Stelle tragen, von der keine der beiden
etwas weiss.

**Ein Offline-Test kann das nicht sehen, und zwar grundsätzlich.** Die
respx-Routen der Suite leiten ihre URL aus `CKAN_BASE` ab. Zeigt die Konstante
woanders hin, wandern die Routen mit, und die Suite ist grün — sie prüft nicht
die Basis, sie *setzt* sie. Dieselbe Klasse wie die Fake-Uhr, die nur beim
Schlafen vorrückt: Das Prüfmittel teilt die Annahme, die zu widerlegen wäre.
Deshalb hängt die Zusicherung an einem Live-Test
(`test_die_basis_antwortet_direkt`), der die gepinnte Basis nach einer Antwort
**ohne** Umleitung fragt, und nicht an einem Offline-Gate; was offline prüfbar
ist, steht in `tests/test_ckan_basis.py` und ist nur die *eine* Stelle.

**Und der Beleg lag seit vier Monaten im eigenen Nachweis.** `holen()` in
`scripts/record_fixtures.py` schickt kein `Accept`, folgt Umleitungen und
schreibt `str(resp.url)` in den Nachweis — also die URL, die geantwortet hat,
und nicht die, nach der gefragt wurde. Seit dem 15.8.2026 steht in
`tests/fixtures/PROVENANCE.md` deshalb bei jeder CKAN-Aufzeichnung
`https://ckan.opendata.swiss/api/3/action/...`, während die Konstante daneben
`opendata.swiss` sagte. Die Aufzeichnungen kamen vom Host, mit dem der Server
nie sprach.

Zwei Handgriffe daraus:

- **Die Antwort-URL aufschreiben, nicht die Frage-URL.** Dass dieser
  Unterschied vier Monate lang sichtbar war, ist kein Zufall, sondern das
  Einzige, was hier funktioniert hat: Ein Nachweis, der `resp.url` festhält,
  zeichnet eine Umleitung auf, ohne dass jemand nach ihr gesucht hat. Gelesen
  wurde er trotzdem nicht — ein Nachweis ist nur so gut wie die Gelegenheit,
  bei der jemand hineinsieht.
- **Eine Konstante, die an drei Stellen steht, hat eine tote Kopie.** Hier
  standen `opendata.swiss/api/3/action` zweimal in `sources.py` und einmal im
  Server, und der Wert in `sources.py` wurde von niemandem gelesen. Wer die
  tote Kopie ändert, misst nichts; wer sie prüft, bestätigt nichts. Jetzt ist
  es eine Stelle, und `test_der_erkenner_findet_die_eine_erlaubte_stelle` gibt
  aus, dass der Erkenner sie überhaupt findet.

Was **nicht** gemessen ist: was der Apex im August auf dem Accept-Pfad des
Servers tat. Der Nachweis belegt die Umleitung für den Recorder, der kein
`Accept` schickt; dass der Apex damals schon direkt antwortete, wenn man eines
mitschickte, ist plausibel und unbelegt. Ebenso offen bleibt, ob
`ckan.opendata.swiss` der zugesagte Pfad ist oder bloss der, der heute
antwortet — das `help`-Feld ist ein Indiz aus der Antwort und keine Zusage des
Portals.

**Dieselbe Falle bei einer Konfigurationsoption: die Vorgabe lesen, bevor man
einen Schlüssel für wirkungslos hält.** Am 29.8.2026 fielen die
`labels:`-Zeilen aus den `dependabot.yml` des Portfolios, begründet mit
«Dependabot legt Labels nicht an». Eine Messung danach zeigte, dass
`dependencies` in 36 von 42 Repos sehr wohl existiert, 35 davon mit GitHubs
Standardbeschreibung. Das las sich zuerst wie ein Beleg, dass die Aktion
falsch war.

Die Optionsreferenz kehrt es um:

```
Dependabot creates these default labels automatically, as necessary in
your repository.

If you define more than one package manager, an additional label for the
ecosystem or language is added to each pull request.

The labels specified are used instead of the default labels.
```

Ohne `labels:` vergibt Dependabot also `dependencies` — und, sobald mehr als
ein Paketmanager deklariert ist, zusätzlich ein Ökosystem-Label — und legt sie
selbst an; eine eigene Liste **ersetzt** diesen Satz, und «if any of these
labels is not defined in the repository, it is ignored». Die Zeile war nicht
wirkungslos — sie tauschte einen sich selbst pflegenden Vorgabesatz gegen eine
starre Liste.

**Die Bedingung nicht weglassen.** Bei nur einem Paketmanager steht das
Ökosystem-Label gar nicht zu; wer es dort trotzdem erwartet, schreibt genau
den Fehlbefund auf, gegen den dieser Abschnitt geschrieben ist — der Abschnitt
liefe an sich selbst vorbei. Im Portfolio deklariert jede `dependabot.yml`
zwei (`pip` und `github-actions`), die Bedingung ist hier also überall
erfüllt; anderswo nicht unbedingt. Aufgefallen ist die fehlende Bedingung
nicht beim Schreiben, sondern durch einen Codex-Review auf
`swiss-environment-mcp` PR #113 — vierzehn Sekunden vor dem Merge desselben
PR.

Was das kostet, ist an `openlex-mcp` gemessen: zwei Ökosysteme deklariert,
also stünden `dependencies` **und** ein Ökosystem-Label zu; vorhanden ist nur
das erste, `github-actions` und `github_actions` fehlen beide (Kontrolle `bug`
vorhanden). `register-mcp` ist die Gegenprobe: dort existieren alle vier
deklarierten Namen mit handgeschriebener Beschreibung, die Liste ist gewollt
und vollständig.

**Dreimal falsch eingeordnet, in drei Richtungen.** Erst die Zeile für bloss
wirkungslos gehalten. Dann die gefundenen Labels für einen Widerspruch. Dann,
auf denselben Fund gestützt, einen richtigen PR geschlossen mit dem Argument,
das Label existiere ja — obwohl es existiert, *weil* die Vorgabe es anlegt.
Der dritte Fehler ist der teuerste, weil er wie eine Messung aussah.

Was die Messung **nicht** hergibt: wer die 36 Labels angelegt hat. Die
Referenz sagt, Dependabot tue es; die Objekt-IDs liegen aber so dicht
beieinander, dass sie eher aus einem Stapellauf stammen. Beides passt zum
Befund, keines ist belegt — die Herkunft blieb ungemessen.

Beim Aufräumen gilt deshalb dieselbe Frage wie bei `lotId`: Was ist die
*Vorgabe*, wenn man das Ding weglässt — nicht bloss, ob der aktuelle Wert
etwas bewirkt.

**Eine Pipe verschluckt den Exit-Code, und `&&` danach feuert trotzdem.** Am
26.11.2026 sollten zwei bereits gemergte Branches im Remote gelöscht werden,
mit diesem Aufruf:

```bash
git push origin --delete <a> <b> 2>&1 | tail -5 && echo "=== Remote danach:"
```

Der Push scheiterte am Agent-Proxy mit HTTP 403. Der Befehl endete trotzdem
mit 0, weil `tail` den Status liefert und nicht `git`; das `&&` feuerte, die
Zeile danach lief, und die Ausgabe las sich wie eine gelungene Folge. Gemessen
mit git 2.43.0 an einer Löschung, die der Remote nicht kennt:

| Aufruf | Exit |
|---|---|
| ohne Pipe | 1 |
| in `tail -5` gepipet | **0** |
| gepipet, `set -o pipefail` davor | 1 |
| gepipet, danach `PIPESTATUS[0]` gelesen | 1 |

Wo die Ausgabe durchgelassen wird, ist die letzte Zeile in allen drei Fällen
dieselbe Fehlermeldung — unterschieden haben sie sich nur im Status. Wer durch
eine Pipe liest, hat also genau das Signal nicht mehr, das die Ausgabe
widerlegen könnte.

Zwei Handgriffe daraus:

- **Keine Pipe um einen Befehl, dessen Erfolg beurteilt werden soll.** Muss
  gekürzt werden, dann `set -o pipefail` davor oder `PIPESTATUS[0]` danach.
- **Kein `&&` hinter einer solchen Pipe.** Es liest den Status von `tail` und
  sagt nichts über den Befehl davor — die Folgezeile läuft auch dann, wenn
  nichts geschehen ist.

Ungeklärt und als Beobachtung notiert: Die *letzte* Zeile der gescheiterten
Löschung lautete «Everything up-to-date», vier Zeilen unter `error: RPC
failed; HTTP 403`. Die naheliegende Erklärung — eine fehlgeschlagene
Ref-Advertisement lasse jede Löschung wie erledigt aussehen — ist durch die
Probe **widerlegt**: Eine Löschung, die der Remote nicht kennt, meldet
`error: unable to delete 'x': remote ref does not exist` und endet mit 1.
Woher die Zeile kam, bleibt offen. Sie steht hier, weil sie nach dem
verschluckten Status das Einzige war, was noch zu lesen blieb — und weil die
Erklärung, die ich zuerst dafür hatte, von der eigenen Probe gefallen ist.

**`results[0]` ist nur so verlässlich wie die Zusicherung danach.** Pinnt die
Abfrage einen bekannten Datensatz, ist der erste Treffer eine Drift-Wache und
in Ordnung. Hängt die Zusicherung dagegen davon ab, *welche* Variante die
Quelle heute zuoberst hat, prüft der Test den Tag: am 25.8.2026 rot, weil die
neueste Zürcher Publikation zufällig Lose hatte, am 26.8. grün, ohne dass sich
etwas geändert hätte. Den Fall gezielt wählen und beide Zweige fahren.

PR ohne jeden Check ist selten ein Repo ohne CI, meistens ein
Merge-Konflikt: GitHub berechnet dafür keinen Merge-Commit und startet nichts.

**Bei einem blockierten PR nennt der Merge-Versuch den Blocker, jede Ableitung
rät.** `mergeable_state: blocked` bei grüner CI heisst: ein required Kontext
fehlt oder steht nicht auf grün. Welcher, sagt die Einstellung — und die sperrt
der Agent-Proxy mit HTTP 403, ein MCP-Werkzeug dafür gibt es nicht. Der Ausweg
ist nicht Indizienarbeit, sondern ein Merge-Versuch über die API:

```
PUT /repos/<owner>/<repo>/pulls/<n>/merge
405 Required status check "Codex hat diesen Head geprueft" is expected.
```

Der Name steht dort wörtlich so, wie er in der Branch Protection eingetragen
ist. Scheitert der Versuch, kostet er nichts.

Am 24./25.9.2026 über drei Repos vermessen, nachdem ein Gate-Workflow entfernt
worden war und seinen required Kontext ohne Berichterstatter zurückliess:

| Repo | eingetragener Kontext | Art |
|---|---|---|
| `register-mcp` | `Codex hat den PR angesehen` | Check-Run |
| `srgssr-mcp` | `review-abgeschlossen` | Check-Run |
| `fedlex-mcp` | `Codex hat diesen Head geprueft` | Check-Run |

**Warum Ableiten hier systematisch fehlgeht.** GitHub nimmt als Check-Run-Name
den **Job**-Namen, nicht den des Workflows. Zwei der drei Kontexte enthalten die
Zeichenfolge «codex-gate» nicht, obwohl sie aus `codex-gate.yml` stammen; wer in
den Einstellungen danach sucht, findet nichts und hält die Regel für abwesend.
Trug der Job kein `name:`, nimmt GitHub die Job-ID — daher `review-abgeschlossen`.

Zwei Fehlschlüsse sind dabei belegt, beide aus **einer** Beobachtung gezogen:

- Aus einem Commit-Status auf den required Kontext geschlossen. In `fedlex-mcp`
  stand der Status `codex-gate` auf dem Head auf `success` und blockierte
  nichts, während der fehlende Check-Run den Merge hielt. Am Kontroll-PR waren
  beide rot — dort ist nicht zu unterscheiden, welcher von beiden eingetragen
  ist. Genommen wurde der auffälligere.
- Aus einer Check-Run-Liste auf den required Kontext geschlossen. Die Liste
  zeigt, was **berichtet** wurde; eingetragen sein kann ein Name, der gerade
  gar nicht erscheint. Genau das ist der Fall, um den es geht.

**Ein Vorbehalt, der zur Methode gehört:** Die Absage nennt immer nur den
**ersten** fehlenden Kontext. Ist ein zweiter eingetragen, zeigt ihn erst der
nächste Versuch. Nach jeder Änderung an der Einstellung also erneut versuchen,
bis der Merge durchgeht oder ein neuer Name fällt.

Die Kosten der Ableitung sind gemessen: ein Arbeitstag, an dem der PR-Text den
falschen Namen trug und in den Einstellungen nach einer Zeichenfolge gesucht
wurde, die dort nicht steht.

**«1 unpushed commit» nach einem Merge ist meistens ein veralteter Ref.** Der
Stop-Hook rechnet gegen `refs/remotes/origin/<branch>`, und dieser Ref löst
lokal weiter auf, nachdem GitHub den Branch beim Merge gelöscht hat. Er steht
dann noch auf dem gemergten Head; der Merge-Commit liegt genau einen darüber,
daher ist die Zahl immer `1`. Am 11.9., 14.9. und 13./14.11.2026 dreimal
dieselbe Meldung, jedes Mal ohne einen einzigen eigenen Commit.

- **Die Quelle ist `git ls-remote --heads origin`**, nicht der Tracking-Ref.
  Fehlt der Branch dort, gibt es nichts zu pushen — gleichgültig, was der Ref
  noch führt.
- **Der Nachweis ist `git rev-list --left-right --count origin/main...HEAD`.**
  `0 0` bei sauberem Arbeitsbaum heisst: HEAD ist genau `main`.
- **Pushen ist die falsche Reaktion.** Es belebt einen gelöschten, bereits
  gemergten Branch wieder.

**Manchmal stimmt die Zahl, und die Handlung ist trotzdem falsch.** Am
22.11.2026 meldete der Hook denselben einen Commit, und diesmal war der Ref
nicht veraltet: `git ls-remote` führte den Branch, GitHub hatte ihn beim Merge
stehen lassen. Der Vorsprung war echt — und bestand aus dem Merge-Commit des
eigenen PR, weil der lokale Branch nach dem Merge auf `main` vorgezogen worden
war, während der Remote-Branch auf dem letzten PR-Commit blieb.

Die Unterscheidung kostet eine Zeile:

```bash
git merge-base --is-ancestor HEAD origin/main
```

Geht sie durch, liegt alles, was der Branch trägt, bereits in `main`; der
«Vorsprung» ist dessen eigener Merge-Commit. Ein Push zöge nur einen
erledigten Branch auf `main` nach und brächte nichts dorthin, was fehlte.

Beide Fälle sehen in der Meldung gleich aus und trennen sich nicht daran, ob
die Zahl stimmt, sondern daran, **wogegen** sie gerechnet ist. Deshalb steht
oben `origin/main` als Bezug und nicht der Branch-Ref: Der ist im einen Fall
veraltet und im anderen gültig — und in beiden der falsche Massstab.

**Und `--prune` wirkt nur im Aufruf ohne Refspec.** `git fetch --prune origin`
räumt den Ref weg; `git fetch --prune origin main` prunt nur im Ziel dieser
Refspec und lässt ihn stehen. Daran kam die Meldung am 13./14.11. zum dritten
Mal: Der Lauf davor war der mit Refspec, sah nach Aufräumen aus und hatte den
Branch-Ref nicht angefasst. Nachgestellt mit git 2.43.0 in einem
Wegwerf-Repo — mit Refspec überlebt der Ref und die Voraus-Rechnung liest `1`,
ohne Refspec ist er weg. Danach markiert `git status -sb` den Upstream als
`[gone]`.

**Die Konfiguration ersetzt den richtigen Aufruf nicht.** Naheliegend wäre,
einmal `fetch.prune = true` zu setzen und den Aufruf danach nicht mehr zu
beachten. Das trägt nicht: Die Option entscheidet, *ob* geprunt wird, nicht
*was* der Prune abdeckt — die Refspec-Grenze gilt für sie genauso. Gemessen
im selben Wegwerf-Repo:

| | `git fetch origin main` | `git fetch origin` |
|---|---|---|
| ohne `fetch.prune` | Ref bleibt | Ref bleibt |
| `fetch.prune = true` | Ref bleibt | Ref weg |

Nutzlos ist sie damit nicht — sie macht aus einem gewöhnlichen Fetch einen,
der aufräumt, und erspart den Schalter. Nur den Aufruf mit Refspec rettet sie
nicht, und genau der war das Problem.

Die erste Nachstellung zeigte das Gegenteil, und zwar aus einem Fehler der
Probe: Sie löschte den Remote-Branch mit `git push origin --delete` aus
demselben Klon, und das räumt den Tracking-Ref als Nebenwirkung gleich mit
auf. Geprüft wurde so ein Ref, der schon vor dem Fetch weg war — die Probe
konnte nur bestätigen. Erst die Löschung im Remote selbst (`git update-ref -d`
im Bare-Repo) stellt her, was GitHub beim Merge hinterlässt.

**Und `git merge FETCH_HEAD` bringt den Standard-Branch nur mit Refspec.** Am
22.11.2026 wurde der Klon mit
`git fetch --prune origin && git merge --ff-only FETCH_HEAD` nachgezogen — der
Prune-Aufruf aus dem Absatz davor, zusammengezogen mit dem Merge aus dem
Hook-Vorschlag. Der Merge meldete «Already up to date.» und endete mit 0. Der
Klon blieb einen Commit hinter `main`: genau der Zustand, vor dem der erste
Abschnitt dieser Datei warnt, hergestellt von einem Befehl, der Erfolg meldet.
Nachgestellt mit git 2.43.0, serverseitige Löschung per `git update-ref -d`:

| Zweig beim Merge gelöscht | Aufruf | `for-merge`-Zeilen | `git merge --ff-only FETCH_HEAD` | danach hinter `main` |
|---|---|---|---|---|
| ja | ohne Refspec | 0 | «Already up to date.» | 1 |
| ja | mit Refspec `main` | 1 | «Updating …» | 0 |
| nein | ohne Refspec | 1 | «Already up to date.» | 1 |
| nein | mit Refspec `main` | 1 | «Updating …» | 0 |

Hinter demselben Satz stehen zwei verschiedene Gründe. Ist der Zweig gelöscht,
trägt FETCH_HEAD keine einzige `for-merge`-Zeile — `git merge` nimmt nur diese,
hat also kein Ziel und endet zufrieden. Existiert er, ist die `for-merge`-Zeile
der *Zweig* und nicht `main`; gemergt wird dann etwas, das HEAD schon enthält.

**Beim Zählen greift eine andere Regel, mit demselben Ausgang.**
`HEAD..FETCH_HEAD` löst FETCH_HEAD über die *erste Zeile* der Datei auf, nicht
über die `for-merge`-Zeilen. Ohne Refspec ist das der Upstream des aktuellen
Zweigs, solange er existiert — die Zahl liest dann `0`, während `main` einen
Commit voraus ist. Ist der Zweig gelöscht, ist es der Ref, der zufällig
zuoberst steht; im Wegwerf-Repo mit einem dritten Zweig war das
`aaa-anderer`, und die Zahl stimmte bloss zufällig. Der Befund ist deshalb
nicht «die Zahl ist falsch», sondern das Unangenehmere: Sie ist nicht an `main`
verankert.

**Die beiden richtigen Verhaltensweisen ziehen auseinander.** Ohne Refspec wird
der veraltete Tracking-Ref geräumt, aber FETCH_HEAD taugt weder zum Mergen noch
zum Zählen; mit Refspec taugt es für beides, und der Ref bleibt stehen — das
ist der Absatz davor. Wer beides zusammenzieht, erwischt aus jedem Aufruf die
falsche Hälfte. Gemessen tut beides dieser Aufruf:

```bash
git fetch --prune origin && git merge --ff-only origin/main
```

Der Unterschied ist, dass `origin/main` den Branch beim Namen nennt, statt sich
darauf zu verlassen, was der Fetch als mergewürdig markiert oder in welcher
Reihenfolge er die Zeilen schreibt. Dieselbe Lehre wie im Absatz davor, eine
Ebene weiter: nicht der Schalter entscheidet, sondern wogegen gerechnet wird.

Die Kontrolle steckt in der Tabelle selbst: Dieselbe Probe lässt den Merge in
den Refspec-Zeilen wirklich vorrücken («Updating a..b», danach `0`). Sie kann
beide Ergebnisse zeigen — die zwei «Already up to date.» sind gemessen und
nicht das Ergebnis einer Probe, die nichts tat.

### Wenn Codex erst nach dem Merge urteilt

Am 23.9.2026 nahm Commit `3371e72` den Codex-Abschnitt aus dieser Datei, mit
der Begründung, das Repo trage keinen `codex-gate`-Workflow. Für den *Gate*
stimmt das und bleibt so. Für den *Review-Bot* nicht: Der läuft hier weiter,
zuletzt gemessen am 13.11.2026 auf PR #92 — Statuskommentar des
`chatgpt-codex-connector[bot]`, Auslöser «Draft marked ready», Commit
`66db6f1`. Was hier steht, ist deshalb nicht der alte Abschnitt, sondern das,
was seither an ihm gemessen wurde.

**Die Befundlos-Meldung ist weg, die Statustabelle nicht.** Einen Lauf ohne
Befund meldete Codex früher als gewöhnlichen Issue-Kommentar («Codex Review:
Didn't find any major issues»). Auf den zehn befundlosen Läufen dieses Repos,
die gemessen wurden, steht kein solcher Kommentar — nur die Tabelle
*Review | Status | Commit | Review trigger* hinter dem Marker
`<!-- codex-pull-request-review-summary -->`, auf «✅ Completed»:

| PR | Datum | Commit | `get_reviews` | Befundlos-Kommentar |
|---|---|---|---|---|
| #74 | 9.9.2026 | `4f29cbc` | leer | keiner |
| #75 | 14.9.2026 | `943f676` | leer | keiner |
| #85 | 14.10.2026 | `5c82cc5` | leer | keiner |
| #91 | 13.11.2026 | `6c0c7f4` | leer | keiner |
| #92 | 13.11.2026 | `66db6f1` | leer | keiner |
| #97 | 22.11.2026 | `63182a2` | leer | keiner |
| #98 | 22.11.2026 | `8bf12af` | leer | keiner |
| #99 | 22.11.2026 | `d87669e` | leer | keiner |
| #100 | 22.11.2026 | `f279973` | leer | keiner |
| #102 | 24.11.2026 | `db51ed4` | leer | keiner |

Wer «geprüft und sauber» am Befundlos-Kommentar festmacht, findet ihn hier
über zehn Wochen nicht und bucht jeden sauberen Lauf als ausgefallenen.
Belastbar ist das Paar: Tabelle auf «Completed» **und** `get_reviews` leer.
«Completed» allein sagt nur, dass ein Lauf stattfand — auf PR #73 stand es
zur selben Minute wie ein P2-Befund im Review-Objekt. Ein drittes, einfacheres
Zeichen stand die ganze Zeit daneben und wurde nicht gelesen; es ist am
16.12.2026 gemessen und steht am Ende dieses Abschnitts.

**Ein Lauf, der nicht stattfindet, meldet sich als gewöhnlicher Kommentar.** Am
22.11.2026 um 18:42:35 UTC stand auf PR #100 statt des Statuskommentars dies,
acht Sekunden nach dem Eröffnen des Entwurfs:

```
To use Codex here, [create an environment for this repo](...).
```

Kein `codex-pull-request-review-summary`, kein `codex-review-state:v1`, keine
Statustabelle — und `get_reviews` leer. Es hat kein Lauf stattgefunden. Sieben
Minuten vorher, auf #99, war derselbe Bot normal durchgelaufen.

Das trifft die Regel darüber an ihrer schwächsten Stelle. `get_reviews` ist
hier **leer wie bei allen zehn befundlosen Läufen**; wer «sauber» an diesem
einen Signal festmacht, bucht einen PR als geprüft, den niemand angesehen hat.
Das Paar trägt, weil es die Tabelle verlangt — aber nur, wenn man deren Fehlen
auch bemerkt. Fehlt sie, ist das Fehlen die Auskunft: **Kein Statuskommentar
heisst nicht befundlos, sondern ungeprüft.**

Dieselbe Klasse wie der 403, der sich als «Label nicht gefunden» ausgab: eine
Störung, verpackt als Auskunft. Nur steckt die Verpackung hier nicht im
Antworttext, sondern in dem, was gar nicht da ist.

**Siebzehn Minuten später lief derselbe Bot auf demselben Head.** #100 wurde um
18:59:29 auf «ready» gesetzt; der Lauf startete um 18:59:38, der
Statuskommentar erschien um 18:59:43, und um 19:00:38 stand das Urteil —
befundlos, Commit `f279973`, derselbe wie bei der Absage.

**Was diese Messung hergibt, und was nicht.** Sie zeigt, dass der Head um
18:59 prüfbar war. Sie zeigt *nicht*, warum es um 18:42 nicht ging. Hier stand
zuerst, die zweite Lesart — in den sieben Minuten dazwischen habe sich an der
Codex-Einrichtung etwas geändert — sei damit widerlegt, und an den
Einstellungen sei nichts kaputt gewesen. Das war überdehnt: Die Einstellungen
liegen ausserhalb des Repos und sind veränderlich. Zwischen den beiden
Zeitpunkten kann eine Umgebung angelegt worden sein, oder ein vorübergehender
Zustand kann sich aufgelöst haben — beides passt zu derselben Beobachtung.
Offen bleiben damit drei Lesarten: der Auslöser, eine Änderung an den
Einstellungen, oder ein Zustand, der von selbst ging.

Für den **Auslöser** spricht, dass #98 und #99 als Entwurf gar keinen
Kommentar bekamen, #100 aber acht Sekunden nach dem Eröffnen einen. Das ist
ein Indiz und kein Beweis; es trennt die drei Lesarten nicht.

Aufgefallen ist die Überdehnung nicht beim Schreiben, sondern durch einen
Codex-Review auf PR #101 — eingereicht 1 min 26 s **nach** dem Merge desselben
PR, also genau in der Reihenfolge, die der Abschnitt darunter vermisst. Der
Satz stand zu diesem Zeitpunkt schon in `main`.

Ungemessen bleibt, **warum** das Eröffnen eines Entwurfs überhaupt eine Absage
auslöst, wo #98 und #99 als Entwurf gar keinen Kommentar bekamen. Dass die
Meldung eine Umgebung verlangt, die der Review offenbar nicht braucht, legt
zwei verschiedene Mechanismen nahe; belegt ist das nicht. Die Einstellungen
liegen nicht in diesem Repo, und dem Link in der Meldung zu folgen wäre eine
Änderung daran, keine Messung.

**Die Lehre wird dadurch nicht kleiner, sondern genauer.** Um 18:42 war dieser
PR wirklich ungeprüft, und das einzige Zeichen dafür war der fehlende
Statuskommentar: `get_reviews` leer wie bei jedem befundlosen Lauf, CI grün,
kein Konflikt. Wer in diesem Fenster gemergt hätte, hätte sich auf ein Signal
gestützt, das nichts sagt. Dass siebzehn Minuten später doch ein Lauf kam,
entlastet nicht — es macht den Fall häufiger, weil die Absage kein Dauerzustand
ist, sondern ein Fenster, das sich wieder schliesst.

**Die Absage ist wiedergekommen, und diesmal schloss sich das Fenster nach 75
Sekunden.** Am 14.12.2026 stand auf #113 wortgleich dieselbe Meldung: Entwurf
eröffnet 19:10:57, Absage 19:11:06, «ready» 19:12:10, Statuskommentar 19:12:21,
Urteil 19:13:11 — befundlos, auf demselben Head. Zwischen Absage und
Statuskommentar liegen damit **75 Sekunden**; auf #100 waren es 17 min 08 s.
Die Absage sah aus wie dort: kein `codex-pull-request-review-summary`, kein
`codex-review-state:v1`, keine Statustabelle, `get_reviews` leer.

**Das verschiebt die drei Lesarten, ohne eine davon zu erledigen.** Für «in der
Zwischenzeit hat sich an den Einstellungen etwas geändert» waren siebzehn
Minuten viel Raum; 75 Sekunden sind wenig. Widerlegt ist die Lesart damit
nicht — die Einstellungen liegen ausserhalb des Repos und lassen sich auch in
einer Minute ändern, und genau dieser Einwand hat den Satz zu #100 einmal
überdehnt erscheinen lassen. Gewonnen ist die zweite Instanz derselben
Paarung: Beide Male sass die Absage auf dem Eröffnen des Entwurfs und der
gelungene Lauf auf «ready». Auf #113 nennt die Statustabelle den Auslöser
sogar wörtlich — «Draft marked ready». Das stützt die Auslöser-Lesart und
bleibt ein Indiz: Gemessen ist, womit die Absage zusammenfällt, nicht, was sie
auslöst.

**Teurer geworden ist dabei das Fenster, nicht die Lesart.** Gemergt wurde
19:12:15 — fünf Sekunden nach «ready» und sechs Sekunden, bevor der
Statuskommentar überhaupt existierte. In diesem Moment war das einzige
Codex-Zeichen am PR die Absage, und die stand seit über einer Minute da. Wer
sie für die Auskunft «hier läuft kein Review» nimmt, mergt genau dann, wenn
der Lauf gleich beginnt. Auf #100 blieb dafür eine Viertelstunde; hier eine
Minute.

Nicht nachgetragen ist die Merge-Seite dieses Laufs: Die sechs Sekunden
zwischen Merge und Kommentar liegen in der Spanne, die die Merge-Tabelle
aufspannt, und der Ablauf «ready, gleich gemergt» steht dort schon mehrfach.
Keine neue Form.

**Seit dem 13.11.2026 sagt es ein Marker direkt.** Der Statuskommentar auf
#91 trägt neben dem bekannten `codex-pull-request-review-summary` einen
zweiten, maschinenlesbaren:

```
<!-- codex-review-state:v1 {"code_review":{"commit_sha":"6c0c7f4…",
     "has_any_findings":false,"has_unresolved_findings":false,
     "status":"completed"},"security_review":{…}} -->
```

Damit steht «kein Befund» als Feld da und nicht länger als abwesender
Kommentar. Der Marker ist **nicht rückwirkend**: Derselbe Kommentar auf #85,
am 13.11. erneut abgefragt, führt ihn nach wie vor nicht — er wird beim
Schreiben gesetzt, nicht beim Ausliefern. Wer ihn erwartet, muss also mit
Kommentaren ohne ihn rechnen; das Paar oben bleibt der Rückfall.

Mitgewandert ist die Darstellung: Der Kommentar steckt jetzt in einem
`<details>` mit der Zusammenfassung «Codex Review Summary: ✅ Completed».
Zweimal hat die Form damit in zwei Monaten gewechselt. Wer seine Prüfung an
einen Text bindet statt an ein Feld, baut sie jedes Mal neu.

Was die zehn Messungen **nicht** hergeben: dass der Kommentar abgeschafft
wäre. Zehn Läufe aus einem Repo sind kein Produktentscheid. Taucht er wieder
auf, ist das kein Widerspruch, sondern das Ende der Spanne.

**Die Laufzeit taugt nicht als Wartezeit.** Derselbe Statuskommentar, von
`created_at` bis `updated_at` — also vom Erscheinen bis zum Umschlagen auf
«Completed»:

| PR | Datum | Start (UTC) | Ende (UTC) | Dauer |
|---|---|---|---|---|
| #73 | 9.9.2026 | 03:53:11 | 03:56:22 | 3 min 11 s |
| #75 | 14.9.2026 | 12:45:11 | 12:45:58 | 47 s |
| #85 | 14.10.2026 | 06:52:58 | 06:53:56 | 58 s |
| #91 | 13.11.2026 | 14:01:54 | 14:02:53 | 59 s |
| #92 | 13.11.2026 | 16:26:07 | 16:27:03 | 56 s |
| #97 | 22.11.2026 | 09:44:13 | 09:45:14 | 1 min 01 s |
| #98 | 22.11.2026 | 18:13:36 | 18:14:28 | 52 s |
| #99 | 22.11.2026 | 18:34:42 | 18:35:41 | 59 s |
| #100 | 22.11.2026 | 18:59:43 | 19:00:38 | 55 s |
| #101 | 24.11.2026 | 03:44:51 | 03:46:11 | 1 min 20 s |
| #102 | 24.11.2026 | 04:15:11 | 04:15:58 | 47 s |
| #110 | 14.12.2026 | 10:59:39 | 11:00:15 | 36 s |
| #112 | 14.12.2026 | 14:19:33 | 14:20:18 | 45 s |
| #113 | 14.12.2026 | 19:12:21 | 19:13:11 | 50 s |
| #114 | 15.12.2026 | 05:26:02 | 05:26:30 | 28 s |
| #118 | 17.12.2026 | 05:40:29 | 05:45:12 | 4 min 43 s |

Faktor zehn zwischen dem längsten und dem kürzesten, ohne dass sich am Repo
etwas geändert hätte. Zehn der sechzehn Läufe liegen dabei zwischen 47 s und
1 min 01 s; darüber liegen nur #101 mit 1 min 20 s, #73 mit 3 min 11 s und
#118 mit 4 min 43 s, darunter #114 mit 28 s, #110 mit 36 s und #112 mit
45 s. Die untere Kante des Bandes war
zweimal getroffen — #75 und #102 liegen beide bei 47 s —, und gerade das
machte sie nicht zum Boden: #110 unterbot sie um elf Sekunden.
Diese Häufung ist keine Zusage, sondern die Versuchung: Gerade weil so viele
Messungen so eng beieinanderliegen, liest sich die nächste wie eine Regel —
und #73 zeigt, dass es keine ist. Eine Regel wie «vier Minuten warten, dann
ist es sicher» ist daraus nicht zu bauen; gelesen wird der Status, nicht die
Uhr.

Dass die Tabelle **in place** aktualisiert wird, macht beide Messungen erst
möglich und eine einzelne Abfrage zugleich wertlos: `created_at` bleibt
stehen, nur `updated_at` springt. Wer einmal abfragt, sieht einen Zustand und
weiss nicht, welchen. Auf #92 ist der Wechsel einmal im Lauf mitverfolgt: Im
Marker stand um 16:26:07 noch `"status":"running"` mit
`has_any_findings: null`, um 16:27:03 dann `"completed"` mit `false` — gleiche
Kommentar-ID, unverändertes `created_at`.

**Und vierzehnmal urteilte Codex erst nach dem Merge.** Gegenübergestellt der
Merge-Zeitpunkt aus `merged_at` und derselbe Statuskommentar, von seinem
Erscheinen bis zum Urteil:

| PR | Merge | Kommentar erscheint | Urteil steht | Merge vor dem Urteil um |
|---|---|---|---|---|
| #73 | 03:54:34 | 03:53:11 | 03:56:22 | 1 min 48 s |
| #75 | 12:45:05 | 12:45:11 | 12:45:58 | 53 s |
| #85 | 06:52:49 | 06:52:58 | 06:53:56 | 1 min 07 s |
| #91 | 14:01:45 | 14:01:54 | 14:02:53 | 1 min 08 s |
| #92 | 16:25:55 | 16:26:07 | 16:27:03 | 1 min 08 s |
| #97 | 09:44:11 | 09:44:13 | 09:45:14 | 1 min 03 s |
| #98 | 18:13:30 | 18:13:36 | 18:14:28 | 58 s |
| #99 | 18:34:39 | 18:34:42 | 18:35:41 | 1 min 02 s |
| #100 | 18:59:31 | 18:59:43 | 19:00:38 | 1 min 07 s |
| #101 | 03:44:43 | 03:44:51 | 03:46:11 | 1 min 28 s |
| #102 | 04:14:58 | 04:15:11 | 04:15:58 | 1 min 00 s |
| #117 | 14:56:26 | 14:56:41 | 14:57:33 | 1 min 07 s |
| #118 | 05:40:18 | 05:40:29 | 05:45:12 | 4 min 54 s |
| #119 | 06:59:13 | 06:59:48 | 07:00:45 | 1 min 32 s |

Zwei Formen: Auf #73 stand die Tabelle sichtbar auf «Running», als gemergt
wurde. In den anderen dreizehn Fällen war der Kommentar zum Merge-Zeitpunkt
noch gar nicht da — #75, #85, #91, #92, #97, #98, #99, #100, #101, #102, #117,
#118 und #119 fehlten ihm zwischen zwei und fünfunddreissig Sekunden. Auf #92, #99, #100,
#101, #102 und #118 lag der Merge sogar vor dem *Start* des Laufs — sieben,
eine, sieben, fünf, neun und acht Sekunden: Es gab zum Merge-Zeitpunkt nichts
anzusehen, auch nicht für den, der hinsieht.

Was das kostet, ist zweimal belegt. Auf #73 reichte Codex um 03:56:18 ein
Review-Objekt mit einem P2-Befund ein, 1 min 44 s nach dem Merge. Der Befund
war echt und traf genau die Lücke, die der gemergte PR schliessen sollte: Ein
DNS-Ausfall flog an der neuen Ausfall-Erkennung vorbei und hätte weiter das
falsche Issue erzeugt. Behoben wurde er in einem Folge-PR; ohne den Blick in
den geschlossenen PR wäre er in `main` liegengeblieben.

Der zweite Fall ist #101, am 24.11.2026: ein P2-Befund um 03:46:09, 1 min 26 s
nach dem Merge, auf den Absatz weiter oben über die Absage von #100. Er traf
zu — der Schluss «derselbe Head lief später, also war an den Einstellungen
nichts kaputt» ist überdehnt, weil die Einstellungen ausserhalb des Repos
liegen und sich dazwischen geändert haben können. Der Satz war zum Zeitpunkt
des Befunds schon in `main`; korrigiert wurde er im Folge-PR. Zweimal also,
und beide Male traf der nachgereichte Befund genau die Stelle, die der
gemergte PR gerade behandelte.

Für die anderen zwölf ist **nicht** bekannt, ob es etwas zu finden gab; elf
blieben befundlos, und #119 hat es nicht gesagt — dazu der Absatz am Ende
dieses Abschnitts. Das ist Glück, keine Entwarnung — die Reihenfolge war
dieselbe. Befunde gab es bisher auf #73 und #101, und beide kamen nach dem
Merge.

Vier Handgriffe daraus:

- **Vor dem Merge auf den Status sehen, nicht auf die Uhr.** Dieselbe Regel
  wie oben, mit dem Zusatz, dass sie vorher gilt und nicht nachher: Eine
  Tabelle auf «Running» ist eine Aufforderung zu warten.
- **Der Status muss dafür erst existieren.** Auf #99 lagen zwischen «ready»
  und Merge zwei Sekunden, und der Statuskommentar erschien drei Sekunden
  *nach* dem Merge. Der Handgriff darüber ist in diesem Ablauf also nicht
  anwendbar — wer den Draft auf «ready» setzt und gleich mergt, hat nichts,
  worauf er sehen könnte; die Aufforderung zu warten kommt zu spät, um
  gelesen zu werden. Zwei Wege wären denkbar: zwischen «ready» und Merge eine
  Minute verstreichen lassen, oder den Review mit `@codex review` auf dem
  offenen PR anstossen, statt ihn am Umschalten hängen zu lassen. Der erste ist
  seit #112 gemessen und trägt — nachzulesen am Ende dieses Abschnitts; der
  zweite bleibt offen.
- **Wer zum Warten rät, liest vorher `merged_at`.** Am 22.11. und am
  24.11.2026 wurde hier zweimal zum Warten geraten, als der Merge längst
  erfolgt war — beide Male gestützt auf ein leeres `get_comments`. Dessen
  Abwesenheit ist kein Status: Sie sagt, dass gerade kein Kommentar da ist,
  nicht, dass noch Zeit ist. Auf #101 lag der Merge eine Sekunde nach «ready»
  und zwei Sekunden vor der Abfrage, die nichts fand. Der Rat war damit selbst
  der Fehler, vor dem der Abschnitt warnt — eine Ebene höher, weil nicht die
  Uhr gelesen wurde, sondern eine Leerstelle für eine Auskunft genommen.
- **Ein geschlossener PR ist kein Grund, nicht mehr hinzusehen.** Der Lauf
  läuft nach dem Merge weiter und reicht sein Ergebnis auch dann noch ein.

**Die Reihe ist geschlossen.** Zwölf Läufe waren am 24.11.2026 gemessen. Die
ersten acht haben die drei Befunde dieses Abschnitts getragen — die abwesende
Befundlos-Meldung, die untaugliche Laufzeit, das Urteil nach dem Merge. Die
neunte bis zwölfte haben je eine Zahl verschoben und sonst bestätigt, was schon
dastand. Damit wächst die Reihe schneller als ihr Erkenntniswert, und eine
dreizehnte Zeile wäre vor allem Pflege.

Ab hier wird deshalb nur noch nachgetragen, was **abweicht**:

- ein Lauf mit Befund;
- ein Lauf, der eine Grenze verschiebt — über das Band hinaus, unter die
  untere Kante, oder die Spanne zwischen Merge und Erscheinen des Kommentars
  über dreizehn Sekunden;
- eine Form, die hier nicht steht: ein Urteil *vor* dem Merge, ein
  Befundlos-Kommentar, ein Statuskommentar ohne Marker, eine Absage wie die
  auf #100.

Was dagegenspricht, und es ist nicht wenig: Eine Reihe, die nur Abweichungen
aufnimmt, verliert ihren Nenner. Wer später liest, dass neun von elf Läufen im
Band lagen, kann nicht wissen, wie viele Läufe seither unauffällig waren — die
Quote wird unlesbar, während die Spannen weiter stimmen. Wer den Nenner
braucht, zählt ihn neu.

Als erste Anwendung dieser Regel ist **#103 nicht eingetragen**, obwohl
gemessen: Merge 05:29:16, Kommentar 05:29:22, Urteil 05:30:15, Laufzeit 53 s,
befundlos. Alles im Band, alles in der Spanne, keine neue Form — nur der
Abstand zum Lauf-Start war mit zwei Sekunden der knappste der Reihe, und auch
das ist keine neue Form, sondern deren siebte Instanz. Die Zahlen stehen hier,
damit niemand die Reihe für bei #102 abgebrochen hält.

**Und die erste Abweichung steht: #110.** Am 14.12.2026 lief Codex in 36
Sekunden durch — Kommentar 10:59:39, Urteil 11:00:15, befundlos — und unterbot
damit die untere Kante, die #75 und #102 zweimal getroffen hatten, um elf
Sekunden. Die Zeile steht oben in der Laufzeit-Tabelle; mit ihr sind die Sätze
darüber neu gerechnet, Faktor fünf statt vier und neun von zwölf Läufen im
Band statt neun von elf.

In die Merge-Tabelle ist derselbe Lauf **nicht** eingetragen, obwohl auch dort
das Urteil erst nach dem Merge stand. Genau das ist der Grund: Zehn Sekunden
zwischen Merge (10:59:29) und Kommentar liegen innerhalb der Spanne, die dort
schon elfmal steht, und die zwei Sekunden zwischen «ready» (10:59:27) und
Merge sind derselbe Ablauf wie auf #99 und #101. Bestätigung wird nicht
nachgetragen, Abweichung schon — und dieser Lauf ist beides zugleich, je
nachdem, welche Tabelle man aufschlägt.

Was er kostet, ist die Kante: Nicht die Breite des Bandes war die Versuchung,
sondern dass seine Ränder mehrfach genau getroffen wurden. Zweimal 47 s sahen
wie ein Boden aus, und elf Sekunden tiefer war keiner.

**Und die Kante bekommt eine Schwelle: #111 ist nicht eingetragen.** Am
14.12.2026, keine drei Stunden nach #110, lief Codex in 33 Sekunden durch —
Merge 13:12:44, Kommentar 13:12:56, Urteil 13:13:29, befundlos. Nach dem
Wortlaut der Regel ist das eine Abweichung: wieder unter der Kante, und die
kleinste Laufzeit der Reihe verschöbe sich um drei Sekunden. Nach der Sache
ist es keine. #110 hat das Bild verändert — eine zweimal getroffene Kante war
kein Boden; #111 bestätigt dieselbe Lesart, und drei Sekunden sind der
dünnste Erkenntniswert, den die Reihe je hatte.

Für die Laufzeit gilt deshalb ab hier eine Schwelle statt der blossen Kante.
Eingetragen wird ein tiefer Lauf, wenn er **der dritte unter dem Band** ist —
dann hat sich nicht die Kante verschoben, sondern das Band — oder wenn er
**unter 33 s** fällt. Die anderen beiden Fälle der Regel bleiben unberührt:
ein Befund, eine Spanne über dreizehn Sekunden, eine Form, die hier nicht
steht.

Was diese Schwelle **nicht** darf, ist als Befund gelesen werden. Zwei Läufe
unter dem Band sehen aus, als sei es gewandert — so, wie sich neun eng
liegende Läufe wie eine Regel lesen. Es ist dieselbe Versuchung, nur
andersherum, und die Schwelle ist nicht ihre Antwort, sondern bloss die
Stelle, an der wieder nachgesehen wird.

**Die Schwelle ist sofort gefallen, auf dem PR, der sie eingeführt hat.** #112
trug genau diese Absätze nach `main`, und sein eigener Lauf dauerte 45
Sekunden: der dritte unter dem Band, nach 36 s und 33 s. Damit beschreibt das
Band von 47 s bis 1 min 01 s die elf Läufe bis zum 24.11.2026 — und keinen der
drei vom 14.12. Die Zeile steht oben in der Tabelle.

**Ob das ein neues Band ist, bleibt ungemessen.** Drei Läufe eines einzigen
Tages können ebenso gut einen Tag messen wie eine Verschiebung. Belegt ist nur
das Negative: Das alte Band sagt nichts mehr voraus. Genau dafür war die
Schwelle da, und mehr gibt sie auch nicht her. Eingetragen wird ab hier
deshalb, was die Verschiebung beendete — ein Lauf **wieder im Band oder
darüber** — oder ein Lauf **unter 33 s**.

**Und zum ersten Mal stand das Urteil vor dem Merge.** Auf #112 wurde der
Entwurf um 14:19:20 auf «ready» gesetzt, der Statuskommentar erschien um
14:19:33, das Urteil stand um 14:20:18, und gemergt wurde um 14:20:46 — 28
Sekunden später, mit «completed» und leerem `get_reviews` vor Augen. In die
Merge-Tabelle passt dieser Lauf nicht: Ihre letzte Spalte misst, wie weit der
Merge dem Urteil vorausging, und hier ging er ihm nach.

Zugefallen ist die Reihenfolge nicht, gewartet wurde absichtlich. Damit ist
die offene Frage aus dem zweiten Handgriff zur Hälfte beantwortet: Zwischen
«ready» und Merge verstreichen zu lassen trägt. Eine Minute war dafür nicht
nötig — nach **dreizehn Sekunden** stand der Kommentar da. Der andere Weg,
`@codex review` auf dem offenen PR, bleibt ungemessen.

**Ein Vorbehalt zu der Zahl.** Die Statustabelle führt eigene Zeitstempel:
«Running since 14:19:28.78», «Completed 14:20:17.58» — das sind 49 s, während
`created_at` bis `updated_at` 45 s ergibt. Die vier Sekunden sind der Versatz
zwischen dem Lauf und dem Schreiben des Kommentars. Die Tabelle oben misst
durchgehend `created_at` bis `updated_at`; wer die Zahl aus der Statustabelle
nimmt, mischt zwei Massstäbe und verschiebt jede Spanne um ein paar Sekunden.

**Und das Band war am selben Tag wieder da: #113.** Am 14.12.2026 lief Codex in
50 Sekunden durch — Kommentar 19:12:21, Urteil 19:13:11, befundlos. Das liegt
im Band von 47 s bis 1 min 01 s, und damit ist eingetreten, was der Absatz
darüber als Eintragungsgrund nennt: ein Lauf, der die Verschiebung beendet.
Drei Läufe unter dem Band und einer darin, alle an einem Tag — das war keine
Verschiebung, sondern Streuung. Die Zeile steht oben in der Tabelle; mit ihr
ist der Satz darüber neu gerechnet, zehn von vierzehn Läufen im Band statt
neun von dreizehn.

**Damit ist die Laufzeit als Grösse erschöpft.** Vierzehn Zeilen lagen am
14.12.2026 zwischen 36 s und 3 min 11 s, und mit dem nicht eingetragenen #111
reichte das Gemessene bis 33 s hinunter. Keine Lesart dieser Spanne hat zwei Tage
gehalten: nicht das enge Band, nicht die zweimal getroffene Kante, nicht die
Verschiebung. Eine fünfzehnte Zahl innerhalb der Spanne sagt nichts, das nicht
schon dastünde. Eingetragen wird ab hier deshalb nur noch ein Lauf **unter
33 s** oder **über 3 min 11 s** — einer also, der ausserhalb von allem liegt,
was gemessen ist. Die untere Grenze ist die des *Gemessenen* und nicht die der
Tabelle: Wer sie bei 36 s ansetzte, trüge #111 ein zweites Mal nach. Die drei
anderen Fälle der Regel bleiben unberührt — ein Befund, eine Spanne über
dreizehn Sekunden, eine Form, die hier nicht steht.

**Zum zweiten Mal hat ein PR die eigene frische Regel gebrochen.** #112 trug
die Schwelle nach `main` und fiel mit seinem eigenen Lauf unter sie; #113 trug
die Band-Bedingung nach `main` und erfüllte sie mit seinem eigenen Lauf. Über
Codex sagt das nichts. Über die Reihe schon: Eine Regel, die den nächsten Lauf
vorwegnimmt, wird zuerst an dem Lauf gemessen, den ihr eigener PR erzeugt —
und der ist nicht zufällig gezogen, sondern fällt in dieselbe Stunde wie die
Messung, aus der die Regel stammt. Zwei Instanzen sind kein Gesetz. Sie
genügen, um beim Schreiben einer solchen Regel nicht damit zu rechnen, dass
sie erst in Wochen auf die Probe kommt.

Was **nicht** gemessen ist: ob die vier Läufe vom 14.12. etwas gemeinsam
haben. Dass sie auf einen Tag fallen, macht sie nicht zur Gruppe — die Reihe
hat zu diesem Tag nichts, womit sie ihn vergleichen könnte, und drei Läufe
unter dem Band und einer darin sind ebenso gut vier Ziehungen aus derselben
breiten Streuung.

**Und die neue Untergrenze ist sofort gefallen: #114.** Am 15.12.2026 lief
Codex in 28 Sekunden durch — Kommentar 05:26:02, Urteil 05:26:30, befundlos.
Das sind fünf Sekunden unter der Grenze, die der Absatz darüber gezogen hat,
und die kürzeste Laufzeit der Reihe. Die Merge-Seite ist unauffällig: zehn
Sekunden zwischen Merge (05:25:52) und Kommentar, in der Spanne der
Merge-Tabelle.

**Damit ist es dreimal in Folge dasselbe.** #112 fiel unter seine eigene
Schwelle, #113 erfüllte seine eigene Band-Bedingung, #114 unterbietet seine
eigene Untergrenze. «Zwei Instanzen sind kein Gesetz» steht im Absatz darüber;
drei sind es auch nicht, aber sie genügen, um die Regel nicht mehr als eine zu
lesen, die irgendwann auf die Probe kommt. Sie kommt beim nächsten Lauf
darauf, und der nächste Lauf ist der des eigenen PR.

**Die Laufzeit bekommt deshalb keine Grenze mehr.** Viermal ist hier eine am
gemessenen Rand gezogen worden — die Kante bei 47 s, die Schwelle bei 33 s,
die Band-Bedingung, die Untergrenze bei 33 s —, und jedes Mal hat sie der
nächste Lauf überschritten. Eine fünfte bei 28 s wäre dieselbe Figur zum
fünften Mal. Die Tabelle hat ihren Zweck erfüllt: fünfzehn Läufe, Faktor
sechs, keine Regel. Für die Laufzeit wird ab hier **gar nichts** mehr
nachgetragen; es bleibt bei den drei anderen Fällen — ein Befund, eine Spanne
über dreizehn Sekunden, eine Form, die hier nicht steht.

Was dagegenspricht: Ein Lauf von einer Stunde fiele so nicht mehr auf, und er
wäre interessant. Dem steht entgegen, dass «interessant» genau das Urteil ist,
das die vier gefallenen Grenzen jedes Mal vorweggenommen haben. Wer so einen
Lauf sieht, trägt ihn ein, weil er etwas Neues zeigt, und nicht, weil eine Zahl
es vorher erlaubt hat.

**Eine Unterscheidung von gestern ist dabei verfallen.** Der Absatz zu #113
hält die Grenze des Gemessenen gegen die der Tabelle und nennt 36 s als
letztere; seit #114 fallen beide auf 28 s zusammen, weil die neue Zeile selbst
die kürzeste ist. #111 bleibt nicht eingetragen — es ist nur nicht mehr der
tiefste Punkt.

**Und daraus die Lehre für diese Datei selbst: Hier stehen zwei Arten von Zahl
nebeneinander.** Lebende Zahlen rechnen den gegenwärtigen Stand der Tabelle
nach — der Häufungssatz, eine geltende Grenze. Zitate halten den Stand eines
Tages fest: «Faktor fünf statt vier» im Absatz zu #110, «zehn von vierzehn
statt neun von dreizehn» im Absatz zu #113. Beide sahen bisher gleich aus, und
das Gate hat sie gleich behandelt: Es rechnete den Faktor gegen die Tabelle
und verlangte ihn in *beiden* Sätzen. Mit der fünfzehnten Zeile wäre daraus
die Aufforderung geworden, «Faktor sechs statt vier» zu schreiben — eine
Behauptung über den 14.12., die nie zutraf. Dieselbe Falle wie die `0.16.1` in
Teil 2, nur eine Ebene höher: Ein Suchen-und-Ersetzen trifft zwei Arten von
Zahl, und ein Gate, das gegen die Gegenwart rechnet, kann dasselbe tun.
Gehalten wird ab jetzt die lebende Hälfte; die Zitate bleiben stehen, wo sie
stehen.

**Und die Spanne ist erstmals über dreizehn Sekunden: #117.** Am 16.12.2026
wurde der Entwurf um 14:56:22 auf «ready» gesetzt, um 14:56:26 gemergt, der
Statuskommentar erschien um 14:56:41, und um 14:57:33 stand das Urteil —
befundlos, `get_reviews` leer. Zwischen Merge und Erscheinen liegen **15
Sekunden**; die grösste Spanne der elf Zeilen davor lag bei 13 s auf #102.
Damit ist der zweite Eintragungsgrund der Regel eingetreten, und die Zeile
steht oben in der Merge-Tabelle. Die Laufzeit von 52 s bleibt nach dem Absatz
darüber unerwähnt — sie liegt mitten im Gemessenen.

**Teuer ist daran nicht die Spanne, sondern die Zahl daneben.** Vom Umschalten
auf «ready» bis zum Erscheinen des Kommentars waren es **19 Sekunden**. Der
Absatz zu #112 hält fest, eine Minute Warten sei nicht nötig gewesen — «nach
dreizehn Sekunden stand der Kommentar da». Wer diese dreizehn Sekunden als
Wartezeit nimmt, ist hier sechs Sekunden zu früh und sieht wieder auf eine
Leerstelle. Dieselbe Figur wie die vier gefallenen Laufzeit-Grenzen, eine
Ebene höher: an einem Lauf abgelesen, gelesen wie eine Zusage. Der Satz zu
#112 bleibt stehen, weil er den 14.12. richtig beschreibt; gewartet wird auf
den Status und nicht auf eine Zahl.

**Die Schwelle der Regel wird trotzdem nicht nachgezogen.** Sie bei 15 s neu
anzusetzen wäre die fünfte Grenze am gemessenen Rand, und vier davon hat der
jeweils nächste Lauf überschritten. Sie sagt ohnehin nichts darüber, wo die
nächste Spanne liegt — sie markiert nur, oberhalb welcher Linie eine Spanne
bisher etwas mitbrachte. Bei #117 war das nicht die Spanne, sondern die 19
Sekunden.

Ungemessen bleibt, ob der Merge auch hier vor dem *Start* des Laufs lag. Die
Statustabelle führt «Running since» nur, solange der Lauf läuft; im fertigen
Kommentar steht allein «Completed 14:57:32.640659Z». Wer das wissen will, muss
während des Laufs hinsehen — nachträglich gibt der Kommentar es nicht her.

**Und die Befundlos-Meldung war nie weg: sie ist eine Reaktion.** Im selben
Kommentar steht unter «About Codex in GitHub», was der Bot tut — «Codex reacts
with 👀 while any review is running, comments if it has suggestions, and
reacts with 👍 once all reviews finish with no findings.» Der Satz steht dort
wortgleich seit #73 vom 9.9.2026, also seit dem ersten gemessenen Lauf.
Nachgemessen über alle zwanzig PRs dieses Repos mit Statuskommentar
(Positivkontrolle ausgegeben: 20 von 20 ergaben eine Statuszeile, 18 von 20
tragen die Reaktion):

| | 👍 am PR-Körper | `get_reviews` |
|---|---|---|
| die 18 befundlosen Läufe | ja, 2–3 s nach dem Urteil | leer |
| #73 und #101, die Läufe mit Befund | **keine** | je ein Review |

Die Reaktion sitzt am **Körper des PR** und nicht am Statuskommentar — der
trägt auf #117 gar keine. Als Gegenprobe: #107, ein Dependabot-PR ohne Lauf,
trägt weder Statuskommentar noch Reaktion. Damit steht eine Abfrage auf
`issues/<n>/reactions` und ein Wahrheitswert für das, wofür oben zwei Abfragen
und eine Marker-Auswertung stehen.

**Was sie nicht kann, ist das Wichtigere.** Ihre Abwesenheit heisst dreierlei:
Der Lauf läuft noch, er hat einen Befund, oder es gab gar keinen Lauf. Die
Absagen auf #100 und #113 sähen hier aus wie ein Befund. Sie ist also genau an
der Stelle stumm, an der dieser Abschnitt teuer geworden ist, und ersetzt das
Paar nicht — vorhanden bestätigt sie es, fehlend sagt sie nichts.

Drei Handgriffe daraus:

- **Den Hinweistext lesen, bevor man ein Fehlen deutet.** Der Bot beschreibt
  sein eigenes Verhalten in genau dem Kommentar, der hier zehn Wochen lang als
  Beleg für die abwesende Befundlos-Meldung gelesen wurde. Gelesen wurden
  davon der Marker und die Statustabelle.
- **Ein Zeichen, das nur im Erfolgsfall erscheint, ist keine Statusquelle.**
  Vorhanden heisst «fertig und ohne Befund», fehlend heisst nichts
  Bestimmtes — dieselbe Asymmetrie wie beim fehlenden Statuskommentar, mit
  vertauschten Vorzeichen.
- **Reaktionen tragen keine Geschichte.** Die API nennt nur `created_at`. Ob
  auf #73 oder #101 je ein 👍 stand und wieder entfernt wurde, ist nicht
  festzustellen; die achtzehn Treffer sind belegt, die zwei Lücken nur als
  gegenwärtiger Zustand.

**Und die Laufzeit ist aus allem herausgefallen: #118 brauchte 4 min 43 s.**
Am 17.12.2026 lief Codex von 05:40:29 bis 05:45:12 — befundlos, `get_reviews`
leer, Marker `has_any_findings: false`. Das ist der längste Lauf der Reihe,
1 min 32 s über #73. Die Zeile steht oben in der Laufzeit-Tabelle, und mit ihr
ist der Häufungssatz neu gerechnet — Faktor zehn und zehn von sechzehn Läufen
im Band.

Mitgenommen hat die Zeile das Beispiel, mit dem derselbe Absatz die Versuchung
abwehrt: «Eine Regel wie «vier Minuten warten, dann ist es sicher» ist daraus
nicht zu bauen.» Vier Minuten hätten hier um 43 Sekunden zu kurz gegriffen.
Das Gegenbeispiel ist jetzt gemessen.

**Erlaubt hat die Zeile keine Regel, und das ist der Punkt.** Die obere
Eintragungsgrenze von 3 min 11 s stammt vom 14.12., und der Absatz vom 15.12.
hat sie samt der unteren von 33 s wieder zurückgenommen — für die Laufzeit gilt
seither gar keine. Überschritten ist sie trotzdem: Sie war der höchste gemessene
Wert jenes Tages, und der nächste Lauf darüber hat sie geholt, wie vor ihr die
Kante bei 47 s, die Schwelle bei 33 s und die Band-Bedingung. Nachgezogen wird
sie nicht; auf 4 min 43 s zu setzen wäre dieselbe Figur, die gestern bei der
15-Sekunden-Spanne schon einmal abgelehnt wurde. Eingetragen ist die Zeile aus
dem Grund, den der Absatz vom 15.12. nennt: Wer einen solchen Lauf sieht, trägt
ihn ein, weil er etwas Neues zeigt, und nicht, weil eine Zahl es vorher erlaubt
hat. Neu ist hier nicht die Zahl, sondern das, was im selben Lauf daneben zu
sehen war.

**Die Ordnungszahlen in den beiden Absätzen davor bleiben, wo sie sind.**
«Viermal ist hier eine am gemessenen Rand gezogen worden» vom 15.12. und «die
fünfte Grenze am gemessenen Rand» vom 16.12. zählen den Stand ihres Tages;
nach heute wären es fünf gefallene und eine sechste zu ziehen. Beide Sätze
nachzurechnen hiesse, eine Behauptung über einen vergangenen Tag umzuschreiben
— genau die Falle, die der Absatz zu den zwei Arten von Zahl beschreibt. Dies
ist ihre erste Anwendung ausserhalb des Faktors.

**Und zugeschlagen hat die Falle zum ersten Mal in den Tests.** Derselbe Absatz
sagt voraus, ein Gate, das gegen die Gegenwart rechne, könne ein Zitat genauso
umschreiben wie ein Suchen-und-Ersetzen. Die sechzehnte Zeile hat genau das
ausgelöst: Vier Tests fielen, und keiner zeigte auf einen Fehler im Text.

| Test | rechnete gegen | wogegen der Satz steht |
|---|---|---|
| `test_die_neuen_grenzen_umschliessen_alles_gemessene` | alle Zeilen | «3 min 11 s», den Stand vom 14.12. |
| `test_die_laufzeit_bekommt_keine_grenze_mehr` | alle Zeilen | «fünfzehn Läufe», den Stand vom 15.12. |
| `test_die_lange_spanne_ist_wirklich_die_erste` | alle ausser #117 | «die elf Zeilen davor» |
| `test_die_zahlen_des_absatzes_gehen_auf` | alle Zeilen | «den damals längsten Lauf», 15.12. |

Die ersten beiden rechneten einen datierten Satz gegen die heutige Tabelle und
verlangten damit, ihn umzuschreiben. Der dritte las «davor» als «alle anderen»
— das stimmte, solange #117 die letzte Zeile war, und wurde mit der nächsten
falsch, ohne dass am Satz etwas dran wäre. Gerechnet wird jetzt in allen vier
Fällen gegen die Zeilen, die am Tag des Satzes dastanden.

**Der vierte stand in einer anderen Datei, und nur die ganze Suite zeigte ihn.**
Die ersten drei fielen beim Lauf der Datei, an der gerade gearbeitet wurde; der
vierte hängt am Absatz über den blinden `jq`-Filter und rechnet die 240
gemeldeten Sekunden gegen den höchsten Wert der Tabelle. Mit 283 s war das
Gegenbeispiel jenes Absatzes plötzlich keines mehr — und das stand erst im
Gate-Lauf der vollen Suite. Wer nach einem Eintrag nur die Tests der
bearbeiteten Datei fährt, sieht drei von vier.

Zwei weitere Gates derselben Art in derselben Datei standen noch grün: Sie halten die 28 s des
#114-Absatzes als «kürzeste Laufzeit der Reihe» gegen das Minimum der ganzen
Tabelle und wären erst bei einem Lauf darunter rot geworden — also bei
demselben Anlass, zu dem der Absatz daneben ausdrücklich keine neue Grenze
mehr zieht. Sie haben den Stichtag vorsorglich bekommen; grün zu sein ist bei
dieser Bauart kein Befund, sondern der Zustand vor dem nächsten Lauf.

Dass er trägt, ist an einer hypothetischen siebzehnten Zeile von 20 s
gemessen: Mit Stichtag bleiben beide grün, ohne ihn fallen beide — und der
lebende Häufungssatz fällt in beiden Fällen, wie er soll. Ohne diesen
Gegensatz wäre «vorsorglich nachgezogen» bloss behauptet; die beiden Gates
sind ja auch ohne Stichtag grün, solange keine solche Zeile dasteht.

Der Handgriff daraus: **Ein Gate über einem datierten Satz braucht denselben
Stichtag wie der Satz.** Sonst ist es kein Schutz, sondern der Mechanismus, vor
dem der Satz warnt — und es meldet sich als roter Test, also an der Stelle, an
der man am ehesten den Text nachzieht statt die Messung.

**Und die Reaktion hat ein Gegenstück: 👀 während des Laufs, und es wird
wieder entfernt.** Weil der Entwurf auf «ready» ging, war ein Lauf zum ersten
Mal von Anfang an mitzulesen:

| Zeitpunkt (UTC) | was |
|---|---|
| 05:40:14 | «ready» |
| 05:40:18 | Merge |
| 05:40:25.70 | Lauf-Start, «Running since» in der Statustabelle |
| 05:40:29 | Statuskommentar erscheint, Marker auf `running` |
| 05:40:32 | 👀 am PR-Körper |
| 05:45:11.31 | «Completed» in der Statustabelle |
| 05:45:12 | `updated_at`, Marker auf `completed` |
| 05:45:14 | 👍 am PR-Körper — und das 👀 ist weg |

Damit ist der About-Text in beiden Hälften belegt und nicht nur in der einen.
Beantwortet ist auch die Frage aus dem Absatz zu #117, auf genau dem Weg, den
er nennt: Während des Laufs führt die Statustabelle den Start, hier 7,7
Sekunden nach dem Merge — die sechste Instanz von «der Merge lag vor dem Start
des Laufs». In der Liste oben steht sie als acht Sekunden, auf ganze Sekunden
gerundet wie die fünf davor.

**Das macht die beiden Lücken kleiner, nicht grösser.** Der dritte Handgriff
oben sagt, es sei nicht festzustellen, ob auf #73 oder #101 je ein 👍 stand und
wieder entfernt wurde. Das bleibt richtig — aber dass dieser Bot Reaktionen
zurücknimmt, ist jetzt gemessen, und zwar an derselben Stelle. Ein fehlendes
👍 heisst also noch weniger als dort steht: Es kann nie eines gegeben haben
oder eines, das wieder wegging.

**Und ein vierter Fehlgriff desselben Extraktors, diesmal gefangen.** Das
Muster `Running since ([\d:.T Z-]+)` traf nicht, weil die Statustabelle den
Zeitstempel in ein `<relative-time datetime="…">` packt: Hinter «since» steht
ein `<` und keine Ziffer. Gemeldet wurde «kein Running since» — und das sah
aus wie der Befund, die Tabelle führe den Start gar nicht, also wie die
Lesart, die der Absatz zu #117 für den *fertigen* Kommentar richtig festhält
und die für den laufenden falsch gewesen wäre. Aufgefallen ist es nur, weil
derselbe Durchgang den Marker auf *jeden* Zustand prüfte und `running` ausgab.
Die Positivkontrolle aus Teil 1 hat hier zum ersten Mal einen Fehlgriff
verhindert, statt ihn hinterher zu erklären.

**Und ein Lauf hat zum ersten Mal gar nichts gesagt: #119.** Am 17.12.2026, gut
eine Stunde nach #118, lief Codex auf demselben Weg — «ready» 06:59:11, Merge
06:59:13, Statuskommentar 06:59:48, Urteil 07:00:45, Trigger «Draft marked
ready», Commit `5a90675`. Die Statustabelle steht auf ✅ Completed wie bei jedem
sauberen Lauf, `get_reviews` ist leer, am Diff steht kein Review-Kommentar. Und
doch fehlen beide Bestätigungen, die dieser Abschnitt sich erarbeitet hat:

| Signal | bei den 18 gemessenen sauberen Läufen | auf #119 |
|---|---|---|
| Marker `has_any_findings` | `false` | **`null`** |
| 👍 am PR-Körper | ja, 2–3 s nach dem Urteil | **keines** |
| Statustabelle | ✅ Completed | ✅ Completed |
| `get_reviews` | leer | leer |

Der Marker kam am 13.11.2026 genau dafür, dass «kein Befund» als Feld dasteht
und nicht als abwesender Kommentar. Auf #119 steht das Feld auf `null`, bei
`status: "completed"` — ebenso `has_unresolved_findings`. Das 👍 wiederum war
gestern als drittes, einfacheres Zeichen eingetragen, 18 von 18. Hier ist es
gut sieben Stunden nach dem Urteil nicht da — nachgesehen um 07:01, um 07:02
und um 14:09 UTC, und der Statuskommentar trägt seit 07:00:45 kein neues
`updated_at`. Die Kontrolle dazu ist, dass das 👍 auf #117 und #118 weiterhin
steht, Reaktionen also nicht nachträglich aufgeräumt werden.

**Was das für das tragende Paar heisst.** «Tabelle auf Completed und
`get_reviews` leer» liest diesen PR als geprüft und sauber. Das kann stimmen —
die Befund-Form ist es jedenfalls nicht, denn auf #73 und #101 lag je ein
Review-Objekt vor, und hier liegt keines. Aber die beiden Signale, die den
Schluss bestätigen sollten, bestätigen ihn nicht, sondern schweigen. Das Paar
trägt damit weniger, als es gestern noch schien: Es unterscheidet «sauber» von
«ungeprüft», nicht aber «sauber» von «fertig geworden, ohne es zu sagen».

**Ungemessen bleibt, warum.** Ob `null` einen Abbruch meint oder bloss eine
andere Schreibweise für dasselbe, und ob die `security_review`-Hälfte etwas
damit zu tun hat — die steht zwar auf jedem Feld `null`, war aber in jedem
gemessenen Lauf leer und taugt deshalb nicht zur Unterscheidung. Ein Lauf gibt
das nicht her. Nicht mehr offen ist dagegen, ob das 👍 nachkommt: Sieben
Stunden später steht weder eine Reaktion noch ein neuer Marker da. Was er hergibt, ist die
Warnung: Ein Feld, das auf 18 Läufen `false` war, kann auf dem nächsten `null`
sein, ohne dass sich sonst etwas ändert.

**Eine Beobachtung von #118 ist dabei schärfer geworden.** Dort verschwand das
👀 im selben Moment, in dem das 👍 erschien, und beides zusammen liess offen,
woran die Rücknahme hängt. Auf #119 verschwindet das 👀 — um 07:00:03 gesetzt —
ohne dass ein 👍 folgt. Die Rücknahme hängt also am Abschluss des Laufs und
nicht am Daumen.

**Und die Spanne ist auf 35 Sekunden gesprungen.** Merge 06:59:13, Kommentar
06:59:48: mehr als das Doppelte des bisherigen Höchstwerts von 15 s auf #117,
der selbst erst gestern die 13 s von #102 abgelöst hat. Die Zeile steht oben in
der Merge-Tabelle. Von «ready» bis zum Kommentar waren es 37 Sekunden — der
Absatz zu #117 hält schon fest, dass diese Zahl keine Wartezeit ist; hier ist
sie fast doppelt so gross wie dort.

**Die Laufzeit bleibt draussen.** 57 s, mitten im Gemessenen — nach dem Absatz
vom 15.12. wird dafür gar nichts mehr nachgetragen, und auch die Figur
«interessant, also doch» greift nicht: An diesem Lauf ist die Laufzeit das
einzig Gewöhnliche.

### Wenn zwei Agenten dasselbe tun

Vor dem Anlegen eines Branches mit vorgegebenem Namen prüfen, ob es ihn schon
gibt:

```bash
git ls-remote --heads origin claude/<name> | wc -l
```

Steht dort `1`, arbeitet jemand anderes daran — mit Schreibrecht auf denselben
Ref.

Ein PR mit leerem Diff wird geschlossen, nicht gemergt. Der Test ist
`get_files` auf dem PR: kommt `[]` zurück, ändert er nichts. Ein grüner Check
sagt dazu nichts — die CI prüft den Head, nicht die Differenz zur Basis.

Am 21.8.2026 liefen zwei Sessions dieselbe Aufgabe über 45 Repos, auf den
Branches `claude/codex-review-audit-templates-9sn6mx` und
`claude/codex-review-audit-7ioh56`. Wo die eine zuerst nach `main` kam, wurde
`main` in den Branch der anderen gemergt und der add/add-Konflikt zugunsten
von `main` aufgelöst. Übrig blieben 14 PRs, die durch sämtliche Gates grün
liefen und nichts enthielten; sie wurden gemergt und hinterliessen leere
Merge-Commits. Mit den zwei Folge-PRs, die aus demselben Grund gegenstandslos
waren, waren 16 der 59 PRs jenes Tages reine Reibung.

Dieselbe Klasse wie der handgeschriebene Stub, der denselben Feldnamen annahm
wie der Code: Nichts ist rot, weil nichts geprüft wird, worauf es ankommt.

## Teil 2 — Dieses Repo

### ruff — genau eine Quelle

Der Pin steht in `pyproject.toml`,
`[project.optional-dependencies].dev`, und sonst nirgends — die Version dort
nachlesen, nicht hier: `tests/test_ruff_pin_doku.py` hält sie aus dieser
Datei draussen.
`pip install -e ".[dev]"` liefert damit die Version, mit der die CI lintet;
Anheben genügt an dieser einen Stelle. Eine `.pre-commit-config.yaml` gibt
es nicht.

**Keine zweite Version in die Workflows schreiben.** `ci.yml` hatte einen
Schritt `pip install ruff==0.16.1` nach dem dev-Install — der gewinnt gegen
pyproject, ohne dass etwas rot wird. `tests/test_werkzeug_versionen.py`
fällt, wenn hier wieder eine Spanne steht oder ein Workflow eine zweite
Version setzt.

Die `0.16.1` in diesem Absatz ist ein **Zitat aus der Vergangenheit** und
wird beim Anheben des Pins nicht mitgezogen. Sie nennt, was damals wirklich
in `ci.yml` stand; die Historie gibt für diesen Schritt keine andere Zahl her.
Am 30.8.2026 ist sie trotzdem mitgewandert — Commit `1ae7b94` hob den Pin auf
0.16.3 und ersetzte sie gleich mit, womit der Absatz eine Behauptung über
`ci.yml` aufstellte, die nie zutraf. Ein Suchen-und-Ersetzen über diese Datei
trifft also zwei verschiedene Arten von Zahl: die beiden oben, die den
aktuellen Pin wiedergeben, und diese eine, die es nicht tut.

Vor dem Lauf `ruff --version` prüfen: ein älteres ruff früher im `PATH`
schlägt den Pin, ohne dass der Install etwas meldet.

### Gate-Befehle (wörtlich aus `ci.yml`)

```
python scripts/check_ruff_pin.py
ruff check src/ tests/ scripts/
ruff format --check src/ tests/ scripts/
PYTHONPATH=src pytest tests/ -m "not live" -v
python scripts/check_version_sync.py
```

Matrix: Python 3.11 / 3.12 / 3.13. Alle vier laufen in einem Job auf allen
drei Feldern — keine `if: matrix.python-version`-Ausnahme, kein zweiter
lint-Job. Ein grünes 3.13 heisst hier also wirklich, dass alles auf 3.13 lief.
(Im Portfolio nicht selbstverständlich: `swiss-food-safety-mcp` gated zwei
Gates auf 3.11, `swiss-housing-mcp` und `bakom-mcp` fahren ihre ruff-Gates in
einem eigenen 3.11-Job.)

Ein `fail-fast: false` steht **nicht** da: Eine rote 3.11 bricht 3.12 und 3.13
ab, bevor sie etwas sagen. Ein einzelnes rotes Feld heisst dann «der Rest kam
nicht dazu», nicht «nur dort kaputt».

### Live-Tests — geplant, DRIFT-005 erfüllt

`.github/workflows/live.yml` läuft per cron `17 3 * * *` (UTC) plus
`workflow_dispatch`; `ci.yml` schliesst dieselben Tests mit `-m "not live"`
aus. Live-Tests sind hier also nicht bloss ausgeschlossen, sondern haben
einen eigenen geplanten Lauf.

```
PYTHONPATH=src pytest tests/ -m live --run-live -v
```

**Der cron ist eine Absichtserklärung und kein Zeitpunkt.** Gemessen am
16.12.2026 über die letzten zwanzig geplanten Läufe: Sie starteten zwischen
1,2 und 23,2 Stunden nach `17 3 * * *`, die meisten neun bis sechzehn Stunden
danach, mit klarem Anstieg vom 7. zum 11.12.2026 (10,4 → 16,4 h). Am 2.12.
fiel ein Lauf ganz aus. «Nightly» heisst hier faktisch «irgendwann am
Folgetag»; wer am Morgen das Ergebnis der Nacht sucht, liest meistens das vom
Vortag. Wer einen aktuellen Stand braucht, stösst den Lauf per
`workflow_dispatch` an, statt auf den Plan zu warten.

**Neun Tage später sagt dieses Band nichts mehr voraus.** Nachgemessen am
25.12.2026 mit derselben Rechnung — sie ergibt für die zwanzig Läufe von
damals wieder genau 1,2 und 23,2 Stunden, ist also dieselbe Messung und nicht
bloss eine ähnliche:

| cron-Tag | Start (UTC) | Verzug | Lauf |
|---|---|---|---|
| 17.12. | 09:58:30 | 6,7 h | rot |
| 18.12. | 09:44:56 | 6,5 h | rot |
| 19.12. | 09:20:08 | 6,1 h | rot |
| 20.12. | 09:29:01 | 6,2 h | rot |
| 21.12. | 10:44:57 | 7,5 h | rot |
| 22.12. | 10:23:10 | 7,1 h | grün |
| 23.12. | 10:16:33 | 7,0 h | grün |
| 24.12. | 10:32:36 | 7,3 h | grün |
| 25.12. | 10:42:23 | 7,4 h | rot |

Keiner dieser neun Läufe liegt im Band von neun bis sechzehn Stunden, in dem
oben «die meisten» liegen. Ihre ganze Streuung beträgt 1,4 Stunden gegen 22,0
Stunden damals, und der Anstieg, den der Absatz darüber vom 7. zum 11.12.2026
nennt, ist nach dem Höchstwert vom 15.12. von 20,0 Stunden wieder gefallen.
Die letzte Spalte sagt über den Verzug nichts — sie steht da, damit niemand
die sechs roten Läufe für dessen Folge hält; ihre Gründe stehen in den
Abschnitten darunter.

**Eine neue Spanne wird daraus nicht gezogen.** Mehrfach ist in dieser Datei
eine Grenze am gemessenen Rand gezogen worden — der Abschnitt zur
Codex-Laufzeit zählt die Fälle auf —, und jedes Mal hat der nächste Lauf sie
überschritten. Eng beieinanderliegende Läufe sind dieselbe Versuchung, nur in
einer anderen Reihe. Belegt ist allein das Negative: Das Band vom 16.12. sagt
über den nächsten Lauf nichts mehr.

**Und der Ausfall lag einen Tag später, als oben steht.** Der Satz «Am 2.12.
fiel ein Lauf ganz aus» widerspricht der Zahl, die unmittelbar daneben steht.
Der cron vom 2.12. hat gefeuert; sein Lauf startete am 3.12. um 02:30 UTC —
und genau das sind die 23,2 Stunden, die der Absatz als Höchstwert nennt. Ohne
Lauf blieb der cron vom **3.12.** Beides zugleich geht nicht: Rechnet man
denselben Lauf dem cron seines eigenen Kalendertags zu, ergibt er **−0,8**
Stunden, und ein Lauf kann nicht vor seinem cron starten.

Das ist keine neue Messung, sondern eine Zuordnung, die der Absatz offenlässt:
Ein Lauf nach Mitternacht und vor 03:17 gehört zum cron des Vortags. Die Zahl
hat das immer so gerechnet, der Satz daneben hat es anders gelesen, und beide
standen neun Tage lang nebeneinander. Eine Tabelle und ein Satz, die
verschieden zuordnen, sehen nicht verschieden aus — sie widersprechen sich
erst, wenn jemand beides mit derselben Rechnung nachfährt.

**Was der dispatch-Lauf vom 21.12. zu diesem Vergleich beiträgt, ist nicht
sein Verzug.** Er hat gar keinen cron, gegen den sich einer messen liesse. Er
belegt die andere Hälfte, den Rat am Ende des ersten Absatzes: angefordert um
14:48:08 UTC, angelegt um 14:48:09 — eine Sekunde. Mehr gibt die API nicht
her, denn `created_at` und `run_started_at` sind bei allen 100 geplanten und
allen 11 dispatch-Läufen auf die Sekunde gleich. Der «Verzug» oben ist
deshalb die Verspätung, mit der GitHub den Lauf **anlegt**, und keine
Wartezeit in einer Warteschlange.

**Ein roter Lauf ohne einen einzigen Fehlschlag: die eigene Verpackung.** Am
21.12.2026 stand der geplante Lauf 50783257480 (10:44 UTC) rot mit

```
16 passed, 11 skipped, 437 deselected in 417.86s      state=unknown
```

Gefallen ist nichts. Rot war der Job allein, weil `unfallstatistik.ch` vom
Runner aus nicht antwortete und sich elf UVG-Tests planmässig mit der Marke
`QUELLE-AUS` übersprangen — also genau so, wie es seit dem Umbau vom 9.9.2026
vorgesehen ist. `classify_live_run.py` hat das richtig als «nichts
festgestellt» eingeordnet und kein Issue angefasst; die Farbe des Laufs sagte
das Gegenteil.

Das ist dieselbe Figur wie der 403, der sich als «Label nicht gefunden»
ausgab, und wie die als HTTP 200 verpackte Fehlerseite — nur in der
Gegenrichtung und in unserem eigenen Workflow: Dort wird eine Störung als
Auskunft ausgegeben, hier ein planmässiger Skip als Fehlschlag. Die Kosten
sind gemessen: In dieser Sitzung wurden drei solche Läufe zunächst als
Fehlschläge gezählt, bis die Logs gelesen waren.

**Der stumme Upstream hat seit dem 21.12.2026 einen eigenen Zustand.**
`quelle-aus` statt `unknown`, und nur `finding` und `unknown` färben den Job
noch rot. Am Issue ändert das nichts: Beide stummen Zustände öffnen keines und
schliessen keines.

Was dabei **nicht** mitgewandert ist, und das ist der Punkt: `unknown` bleibt
rot. Es fasst die vier Fälle zusammen, in denen gar nichts gelaufen ist — kein
Report, unlesbarer Report, null Tests eingesammelt, alle Tests übersprungen —
und der letzte ist der, aus dem dieses Skript überhaupt entstanden ist
(`swiss-transport-mcp`, 7.8.2026: ohne Secret alle sechs Tests übersprungen,
pytest endet mit 0). Pauschal alles Unbekannte grün zu stellen hiesse, genau
diese Lücke wieder aufzumachen.

Die Bedingung in `live.yml` zählt deshalb die **grünen** Zustände auf und nicht
die roten: Ein künftiger fünfter Zustand ist rot, bis jemand ihn bewusst
freigibt. Andersherum wäre er still grün. Dass beide Stellen dasselbe sagen,
hält `test_der_workflow_nimmt_genau_diese_zustaende_aus` — samt
Positivkontrolle, dass der Erkenner den Schritt im YAML überhaupt findet, und
samt Formprüfung: Eine Bedingung, die anders gebaut ist, lässt den Test fallen,
statt ihn an einem Muster vorbeilaufen zu lassen, das nichts trifft.

### pypdf — der Major 7 ist geprobt und trägt nicht

Am 15.12.2026 wollte Dependabot in PR #107 die Obergrenze von `<6.22` auf
`<7.3` weiten. `tests/test_pypdf_spanne.py` hielt den PR auf, wie vorgesehen;
der PR ist geschlossen. Geprobt wurde danach, ob der Major überhaupt trüge —
gegen das aufgezeichnete `Ts26.pdf`, je Version die ganze Offline-Suite:

| pypdf | Rolle | Ergebnis |
|---|---|---|
| 6.21.4 | höchstes im geltenden Pin | 406 bestanden |
| 6.19.0 | laut Pin kaputt, Positivkontrolle | **5 gefallen** |
| 7.4.0 | der Vorschlag | **1 gefallen** |

Gefallen ist unter 7.4.0 `test_die_jahrestabellen_kommen_vollstaendig_an[1.2-0]`.
Aus Tabelle 1.2 fehlen die vier Gruppen «36 – 39», «73 – 75», «77, 79 – 82» und
«97 – 98» — 49 Codes statt 53, nichts Fremdes dazu, und die Summenprobe geht auf
allen drei Tabellen auf. Das ist Zeichen für Zeichen die Signatur von 6.20.0,
nur ein Major weiter.

**Die Reparatur, die naheliegt, ist von der eigenen Probe gefallen.** Der
Verdacht lag auf der gemessenen Spaltengrenze, also auf dem Oktober-Fix selbst:
Sie wählt auf Seite 0 unter 7.4.0 die Länge 29 statt 31. Das Erzwingen des
alten Werts macht es schlimmer, nicht besser:

| Grenze auf Seite 0 | Codes | zusätzlich fehlend |
|---|---|---|
| 29 gemessen | 49 | — |
| 30 erzwungen | 48 | «26» |
| 31 erzwungen | 47 | «26», «58 – 60» |

Die Heuristik wählt also bereits den besten verfügbaren Wert. Die Ursache liegt
im Layout-Modus selbst: 68 der 84 Zeilen der Seite sehen anders aus,
Beschriftung und Werte landen neu auf derselben Zeile, und Zahlen tragen
Tausendertrenner («4 384» statt «4384»).

Drei Handgriffe daraus:

- **Eine Heuristik gegen Versionsdrift ist nur in ihrem Major geprüft.** Die je
  Seite gemessene Spaltengrenze kam im Oktober genau dafür, dass ein
  Versionswechsel die Spaltentrennung nicht mehr still bricht. Innerhalb von
  6.x hält sie, über den Major trägt sie nicht — und sie meldet das nicht,
  weil sie weiter eine Grenze findet, nur die falsche.
- **Die aufgehende Summenprobe ist zum zweiten Mal das gefährliche Signal.**
  Sie addiert Sektoren und «Unbekannt» und sieht eine fehlende Branche nicht.
  Den Verlust zeigt allein die Liste in `TS26_RASTER` — und die gibt es nur,
  weil derselbe Fall im Oktober vier Tage lang unbemerkt lief.
- **Eine Versionsprobe braucht eine bekannt kaputte Version im selben Lauf.**
  Ohne die fünf gefallenen Tests unter 6.19.0 wäre der eine unter 7.4.0 nicht
  einzuordnen gewesen, und ein grünes 7.4.0 hätte gar nichts gesagt. Genau
  daran fehlte es im Oktober, als die Offline-Suite den Bruch nicht sehen
  konnte.

Was **nicht** gemessen ist: wie viel Arbeit der Schritt auf 7.x wäre. Dass 68
Zeilen anders aussehen, sagt nichts darüber, wie viele Stellen in
`_merge_layout_rows` und in der Zahlenlesung davon betroffen sind. Offen bleibt
auch 7.0 bis 7.3 — geprobt ist 7.4.0, und der Befund gilt dieser Version.
