# Plan voor oog-, gezichts- en wenkbrauwbesturing

Status: uitgebreid onderzoeks- en implementatieplan  
Datum: 3 september 2026  
Project: ZaaMotion  
Doelplatformen: macOS eerst, daarna Windows

## 1. Samenvatting en hoofdkeuze

Besturing met de ogen, het gezicht en de wenkbrauwen is technisch mogelijk binnen de huidige codebase. De benodigde ruwe signalen zijn al aanwezig: de Face Landmarker levert 478 gezichtslandmarks, 52 blendshapes en een gezichtstransformatiematrix; ZaaMotion stuurt deze resultaten al via WebSocket naar TouchDesigner.

De drie vormen van besturing zijn echter niet even betrouwbaar:

| Modaliteit | Wat nu haalbaar is | Verwachte betrouwbaarheid | Aanbevolen rol |
|---|---|---:|---|
| Hoofd/gezicht | richting, kanteling en verplaatsing | hoog | standaard cursorbesturing |
| Oogleden | knipperen, lang sluiten, wink, squint | middel/hoog na kalibratie | klik, pauze of moduswissel |
| Wenkbrauwen | binnen/buiten omhoog en links/rechts omlaag | middel na kalibratie | persoonlijke schakelaar |
| Oogrichting | links/rechts/omhoog/omlaag als relatief signaal | middel | grof sturen of bijregelen |
| Exact schermkijkpunt | alleen na persoonlijke meerpuntskalibratie | experimenteel | grote doelen, niet standaard |

De aanbevolen productkeuze is een **hybride face mouse**:

1. hoofdpose of neuspositie beweegt standaard de cursor;
2. de gebruiker kiest zelf één selectieschakelaar: wink, wenkbrauw, dwell of lang knipperen;
3. oogrichting kan optioneel de hoofdbeweging verfijnen of een grof schermgebied kiezen;
4. pure gaze-to-screen-besturing komt als experimentele, gekalibreerde modus;
5. alle functies blijven ook met muis en toetsenbord bereikbaar;
6. systeemevents staan standaard uit en worden pas na kalibratie bewust geactiveerd.

Dit is geen semantisch onderscheid zonder gevolg. MediaPipe kan de iris nauwkeurig lokaliseren, maar de officiële documentatie zegt expliciet dat iris tracking **niet bepaalt waar iemand naar kijkt**. Een schermpositie vraagt dus een aanvullende kalibratie- en regressielaag. Zie [MediaPipe Iris](https://github.com/google/mediapipe/blob/master/docs/solutions/iris.md).

## 2. Doel, doelgroep en afbakening

### 2.1 Productdoelen

De eerste bruikbare versie moet:

- TouchDesigner-parameters continu met hoofd, ogen of gezicht kunnen aansturen;
- de macOS-pointer handsfree kunnen bewegen;
- linkerklik, dubbelklik en slepen veilig kunnen uitvoeren;
- een persoonlijke keuze bieden tussen wink, wenkbrauw en dwell;
- binnen ongeveer één minuut kalibreerbaar zijn;
- onmiddellijk te pauzeren zijn;
- bij trackingverlies nooit een muisknop ingedrukt laten;
- zonder cloudverbinding of opslag van videoframes werken;
- met dezelfde signaallaag later een Windows-backend kunnen gebruiken;
- meetbaar getest worden op nauwkeurigheid, latency en foutieve activaties.

### 2.2 Niet beloven voor versie 1

- pixelnauwkeurige pure oogbesturing met iedere gewone webcam;
- medische of gecertificeerde assistive-technology-prestaties;
- één universele wink- of wenkbrauwdrempel voor iedere gebruiker;
- betrouwbare detectie wanneer ogen of gezicht grotendeels bedekt zijn;
- identieke werking bij sterk tegenlicht, zeer lage resolutie of grote hoofdrotatie;
- identificatie van personen, emotieherkenning of gezondheidsinterpretatie;
- bediening van beveiligde OS-vensters waarvoor synthetische invoer wordt geweigerd.

### 2.3 Aannames

- De primaire gebruiker zit voor één 720p-webcam en één hoofdscherm.
- De eerste implementatie draait in TouchDesigner op macOS, zoals de bestaande handbesturing.
- “Gezichtsbesturing” betekent beweging en bewuste expressies, niet herkenning van identiteit of emotie.
- De gebruiker kan minimaal één van de aangeboden acties betrouwbaar uitvoeren; daarom is alles configureerbaar.
- De gewone muis en het toetsenbord blijven beschikbaar als fallback tijdens ontwikkeling en kalibratie.

## 3. Wat al in de repository aanwezig is

Er hoeft voor de eerste versie geen nieuw visionmodel te worden toegevoegd.

| Bestaand onderdeel | Relevantie |
|---|---|
| `src/faceLandmarks.js` | laadt lokaal `face_landmarker.task`; vraagt blendshapes en transformatiematrix al op |
| `src/main.js` | voert videoinferentie uit en stuurt `faceLandmarkResults` als JSON over de lokale WebSocket |
| `td_scripts/face_tracking/landmarks_to_CHOP_callbacks.py` | zet alle 478 landmarks om naar CHOP-kanalen |
| `td_scripts/face_tracking/landmarks_to_SOP_callbacks.py` | haalt de iriscentra uit landmarks 468 en 473 |
| `td_scripts/face_tracking/blendshapes_to_CHOP_callbacks.py` | maakt de 52 benoemde blendshape-kanalen beschikbaar |
| `td_scripts/face_tracking/transmatrix_to_CHOP_callbacks.py` | ontsluit de gezichtstransformatiematrix |
| `toxes/face_tracking.tox` | bestaande TouchDesigner-interface voor face mesh, blendshapes en matrix |
| `td_scripts/hand_tracking/macos_gesture_control.py` | bewezen patroon voor JSON lezen, state bijhouden en CoreGraphics-events posten |

De [actuele Face Landmarker-documentatie](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker/web_js) bevestigt de drie uitgangstypen. Het huidige project zet `numFaces` op 1, wat ook de beste keuze voor besturing is: volgens Google wordt smoothing alleen toegepast wanneer één gezicht wordt gevolgd.

### 3.1 Relevante bestaande blendshapes

De officiële [Blendshape V2-modelkaart](https://storage.googleapis.com/mediapipe-assets/Model%20Card%20Blendshape%20V2.pdf) noemt onder andere:

- `eyeBlinkLeft`, `eyeBlinkRight`;
- `eyeLookDownLeft`, `eyeLookDownRight`;
- `eyeLookInLeft`, `eyeLookInRight`;
- `eyeLookOutLeft`, `eyeLookOutRight`;
- `eyeLookUpLeft`, `eyeLookUpRight`;
- `eyeSquintLeft`, `eyeSquintRight`;
- `eyeWideLeft`, `eyeWideRight`;
- `browDownLeft`, `browDownRight`;
- `browInnerUp`;
- `browOuterUpLeft`, `browOuterUpRight`;
- bruikbare alternatieven zoals `jawOpen`, `mouthPucker` en `noseSneerLeft/Right`.

De waarden liggen tussen 0 en 1, maar zijn **expressiecoëfficiënten**, geen intentie- of betrouwbaarheidsscores. Een score van 0,8 betekent dus niet “80% zeker dat de gebruiker wil klikken”.

## 4. Onderzoeksbevindingen

### 4.1 Gezicht en hoofd zijn de beste continue aanwijzer

Hoofdbeweging is groter in beeld en minder afhankelijk van de paar pixels waaruit een webcam het oog reconstrueert. Webcam-headtracking wordt al lang gebruikt als muistoegang; de oorspronkelijke [Camera Mouse-studie](https://pubmed.ncbi.nlm.nih.gov/12173734/) vertaalde gevolgde lichaamskenmerken zoals de neus naar cursorbeweging en rapporteerde succesvolle bediening bij een deel van de gebruikers met ernstige motorische beperkingen.

Voor ZaaMotion zijn twee mappings zinvol:

- **Absolute Head**: neutraal hoofd is het schermmidden; yaw en pitch mappen naar X en Y. Dit voelt direct en stopt wanneer het hoofd stopt.
- **Velocity Head**: binnen een deadzone staat de cursor stil; verder van neutraal bepaalt de hoofdhoek de snelheid. Dit bereikt schermranden met kleinere lichamelijke uitslag, maar vraagt meer gewenning.

Aanbevolen standaard voor het prototype: `Absolute Head`, met `Velocity Head` als testoptie. De gebruiker kiest na een korte Fitts-test welke modus betere nauwkeurigheid en minder inspanning geeft.

### 4.2 MediaPipe-oogdata is geen kant-en-klaar schermkijkpunt

De Face Landmarker geeft irislandmarks en eye-look-blendshapes, maar een webcambeeld kent zonder aanvullende informatie niet automatisch de geometrische relatie tussen camera, scherm, hoofd en persoonlijke oogvorm. De oude maar nog relevante officiële [MediaPipe Iris-documentatie](https://github.com/google/mediapipe/blob/master/docs/solutions/iris.md) stelt expliciet dat de irisoplossing niet afleidt waar iemand kijkt.

Daarom zijn er drie niveaus:

1. **Discreet ooggebaar** — links/rechts/omhoog/omlaag boven een persoonlijke drempel. Goed voor menu's, pagina's of parameterstappen.
2. **Hybride correctie** — het hoofd levert de basispositie; de ogen verschuiven de cursor binnen een beperkte lokale zone. Kansrijk, maar moet in een gebruikerstest worden vergeleken met head-only.
3. **Gaze-to-screen** — oog- en hoofdfeatures worden met gekende schermpunten gekoppeld aan X/Y via regressie. Dit vereist kalibratie en validatie.

[WebGazer](https://cs.brown.edu/people/apapouts/papers/ijcai2016webgazer.pdf) bewijst het derde principe in de browser. De oorspronkelijke remote studie rapporteerde voor twee regressiemodellen gemiddeld ongeveer 175 en 210 pixels fout; in de kleine labvergelijking was de gemiddelde hoekfout 4,17°. Dat is een onderzoeksresultaat uit 2016, geen garantie voor dit project. Het ondersteunt vooral de conclusie dat webcam-gaze geschikt kan zijn voor grote doelen of grof aanwijzen, maar niet vanzelf voor kleine desktopcontrols.

WebGazer wordt niet als standaarddependency aanbevolen:

- de huidige repository is MIT, WebGazer is GPLv3;
- de [officiële repository](https://github.com/brownhci/WebGazer) meldt dat maintenance op 24 februari 2026 is beëindigd;
- het zou een tweede face/eye-pipeline naast MediaPipe kunnen introduceren;
- de bestaande MediaPipe-features kunnen voor een kleine eigen kalibratieregressor worden hergebruikt.

WebGazer blijft wel een nuttige referentie en eventueel een los, niet-verscheept onderzoeksprototype na afzonderlijke licentiebeoordeling.

### 4.3 Klikken vraagt een expliciete intentieschakelaar

Kijken naar een knop betekent niet automatisch dat de gebruiker hem wil activeren. Dit is het “Midas touch”-probleem. [Snap Clutch](https://doi.org/10.1145/1344471.1344523) laat zien waarom een expliciete besturingsmodus en een eenvoudige pauzeactie belangrijk zijn.

Aanbevolen selectievolgorde:

1. **Wink met voorkeuroog** — beste eerste kandidaat voor gebruikers die betrouwbaar één oog kunnen sluiten; een gewone bilaterale knippering veroorzaakt dan geen klik.
2. **Wenkbrauwschakelaar** — bijvoorbeeld beide buitenwenkbrauwen optrekken of één gekozen wenkbrauw. Bruikbaar wanneer winking niet prettig is.
3. **Dwell** — volledig handsfree en zonder expressie, maar bewust trager; vereist duidelijke voortgangsfeedback en een instelbare tijd.
4. **Lang bilateraal knipperen** — alleen als bewuste actie met een veel langere duur dan de persoonlijke gewone knippers; niet als standaardklik.
5. **Kaak/mond** — optionele fallback voor gebruikers die oog of wenkbrauw niet afzonderlijk kunnen bedienen.

Een gebruikersprofiel kiest exact één primaire klikactie en hoogstens één secundaire actie. Te veel gelijktijdig actieve gebaren verhogen het risico op botsingen en foutieve opdrachten.

### 4.4 Wenkbrauwen zijn bruikbaar, maar persoonsafhankelijk

De blendshapes bieden binnen- en buitenwenkbrauwen apart. Toch verschilt de rustwaarde en maximale uitslag sterk per persoon. Brillen, pony, belichting, expressie-asymmetrie en meebewegen van de ogen beïnvloeden het signaal. Daarom:

- nooit één globale threshold hardcoderen;
- neutral baseline en comfortabele maximuminspanning meten;
- links, rechts en beide wenkbrauwen apart testen;
- activeren op een genormaliseerde persoonlijke waarde;
- aparte aan- en uitdrempels gebruiken;
- pas op de **release** van het gebaar klikken;
- een cooldown toepassen voordat dezelfde actie opnieuw kan afgaan.

Voorbeeld van normalisatie:

```text
normalized = clamp((filtered - neutral) / (comfortable_max - neutral), 0, 1)
```

Als `comfortable_max - neutral` te klein of instabiel is, wordt die schakelaar tijdens kalibratie afgekeurd in plaats van kunstmatig gevoeliger gemaakt.

### 4.5 Filtering moet jitter én latency meten

Een vaste moving average maakt de cursor stabieler maar introduceert vertraging. Het [1€ Filter-onderzoek](https://gery.casiez.net/publications/CHI2012-casiez.pdf) beschrijft een snelheidsafhankelijk low-passfilter: sterk stabiliseren bij langzame beweging, responsiever worden bij snelle beweging. Dat past goed bij gezichtslandmarks.

Aanpak:

- prototype eerst met timestamp-correcte exponential smoothing als eenvoudige baseline;
- voeg daarna een 1€ filter toe achter een configuratieoptie;
- filter continue assen anders dan binaire expressies;
- gebruik voor gebaren hysterese en minimale duur, niet alleen zware smoothing;
- kies parameters op basis van gemeten jitter en end-to-end latency, niet op gevoel alleen.

### 4.6 Model- en performancebeperkingen

De modelkaart waarschuwt dat slecht licht, beweging, overlap en ruis meer jitter geven. Het gezicht moet grotendeels zichtbaar en voldoende groot zijn; extreme kijkhoeken zijn niet het doelgebied. Dit wordt een live kwaliteitsindicator in plaats van alleen een troubleshooting-opmerking.

Google vermeldt bovendien dat `detectForVideo()` synchroon de UI-thread blokkeert. De huidige `src/main.js` doorloopt actieve modellen sequentieel. Daarom:

- voor face control alleen Face Landmarker activeren;
- nooit alle modellen standaard laten draaien tijdens een latencytest;
- detectietijd, totale vertraging en framedrops loggen;
- pas na profiling de face-inferentie naar een Web Worker verplaatsen;
- output-events op maximaal één keer per vers videoframe baseren;
- verouderde resultaten nooit als nieuwe input herhalen.

Bron: [Face Landmarker voor Web — Run the task](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker/web_js).

## 5. Aanbevolen interactieprofielen

### 5.1 Profiel A — Face Mouse, aanbevolen standaard

| Functie | Standaard | Alternatief |
|---|---|---|
| Cursor X/Y | hoofd yaw/pitch | neus/face-center-translatie |
| Linkerklik | voorkeurswink | wenkbrauw omhoog of dwell |
| Dubbelklik | twee bewuste activaties | apart lang wenkbrauwgebaar |
| Slepen | schakelmodus: activeren, bewegen, opnieuw activeren | long-wink hold |
| Rechterklik | lange wenkbrauwactivatie | dwell-menu |
| Scroll | kijk omhoog/omlaag terwijl scrollmodus actief is | hoofdroll of kaakschakelaar |
| Pauze | lang beide ogen sluiten | mond open houden |
| Noodstop | `Esc` en schermhoek-hold | TouchDesigner-toggle |

“Toggle drag” is toegankelijker en robuuster dan continu een spieractie vasthouden. [WCAG 2.2 over dragging](https://www.w3.org/WAI/WCAG22/Understanding/dragging-movements.html) benoemt expliciet dat drag lastig en foutgevoelig kan zijn voor gebruikers van head pointers en eye-gaze-systemen.

### 5.2 Profiel B — Eyes + switch

- Een gekalibreerde blik kiest een groot schermgebied of verplaatst de cursor grof.
- Hoofdbeweging of korte gaze-correctie verfijnt de positie.
- Wink, wenkbrauw of externe toets bevestigt.
- Doelen krijgen waar mogelijk een magnetische zone of tijdelijke vergroting.

Dit profiel voorkomt dat ieder kijkmoment een klik wordt en is kansrijker dan volledig gaze-only desktopgebruik.

### 5.3 Profiel C — Gaze-only, experimenteel

- Negenpuntskalibratie plus afzonderlijke validatiepunten.
- Dwell met zichtbare voortgang als standaardselectie.
- Instelbare minimumdoelgrootte; richtwaarde voor eigen UI minimaal 44 × 44 CSS-pixels.
- Automatische pauze bij slechte kwaliteit, trackingverlies of te grote hoofdverplaatsing.
- Snelle éénpuntscorrectie plus volledige herkalibratie.
- Niet vrijgeven als “precisiemuis” zonder geslaagde gebruikerstest.

WCAG 2.2 vereist voor gewone webdoelen minimaal 24 × 24 CSS-pixels onder voorwaarden en noemt 44 × 44 als enhanced target size. Voor webcam-gaze is 44 × 44 een verstandiger productminimum, en grotere doelen verdienen de voorkeur. Zie [WCAG 2.2, Input Modalities](https://www.w3.org/WAI/WCAG22/Understanding/input-modalities).

### 5.4 Profiel D — TouchDesigner control

Voor generatieve visuals hoeft een oogsignaal niet naar een systeempointer te worden vertaald. De signaallaag publiceert rechtstreeks:

```text
face_present
tracking_quality
head_yaw head_pitch head_roll
head_x head_y head_z
gaze_x gaze_y gaze_confidence
left_blink right_blink both_blink
left_wink right_wink
brow_inner_up brow_outer_left brow_outer_right
switch_primary switch_secondary
dwell_progress
control_state
```

Let op: `gaze_confidence` is een eigen samengestelde kwaliteitsmaat, niet een hernoemde MediaPipe-blendshape. De maat kan rekening houden met kalibratiefout, face size, oogzichtbaarheid, signaalconsistentie en frameduur.

## 6. Kalibratie-ontwerp

Kalibratie is onderdeel van het product, niet een ontwikkelaarstool.

### Stap 1 — Omgevingscheck, 3–5 seconden

- precies één gezicht zichtbaar;
- gezicht voldoende groot en niet afgesneden;
- beide ogen en wenkbrauwen vindbaar;
- beeld niet extreem donker of overbelicht;
- stabiele framerate en acceptabele frameleeftijd;
- live instructie bij een probleem: dichterbij, licht aanpassen of camera centreren.

### Stap 2 — Neutrale baseline, 2 seconden

Meet robuuste medianen en spreiding voor:

- hoofdpose en face center;
- alle geselecteerde oog- en wenkbrauwblendshapes;
- irispositie relatief aan de ooghoeken en oogleden;
- natuurlijke jitter terwijl de gebruiker stil zit.

Gebruik medianen/percentielen in plaats van alleen gemiddelde en maximum, zodat één foutframe de calibratie niet bepaalt.

### Stap 3 — Comfortabele bewegingsrange

Laat de gebruiker zonder maximale inspanning:

- links, rechts, boven en onder kijken;
- het hoofd links/rechts en boven/onder bewegen;
- beide ogen gewoon knipperen;
- gekozen oog winken;
- wenkbrauwen één of meerdere keren optrekken;
- de alternatieve gezichtsschakelaar uitvoeren.

De wizard toont per kandidaat `geschikt`, `twijfelachtig` of `ongeschikt` op basis van scheiding tussen neutral en actief, herhaalbaarheid en foutactivaties.

### Stap 4 — Pointerkalibratie

Voor head control: centrum en vier randen.  
Voor pure gaze: minimaal negen verspreide schermpunten, ieder met meerdere samples. Gebruik een deel voor fitting en houd aparte punten achter voor validatie; anders meet de wizard alleen hoe goed het model de trainingspunten onthoudt.

Eerste regressiekandidaten:

1. ridge regression met polynomiale termen;
2. kleine piecewise bilineaire mapping;
3. alleen als die onvoldoende zijn: een klein lokaal neuraal model.

Featurevector voor het gaze-experiment:

```text
iris-in-eye X/Y links en rechts
eye-look blendshapes
eye-openheid links en rechts
head yaw/pitch/roll
face translation/scale
bias en eenvoudige interactietermen
```

Train per gebruiker; lever geen universeel gaze-model zonder afzonderlijk dataset- en biasonderzoek.

### Stap 5 — Validatie en acceptatie

Toon nieuwe doelen die niet als trainingspunt zijn gebruikt. Rapporteer:

- mediane en 95e-percentiel schermfout in pixels;
- fout als percentage van schermbreedte/hoogte;
- systematische bias per schermregio;
- jitter tijdens fixatie;
- aantal verloren frames;
- geschatte end-to-end latency.

Het systeem mag niet alleen “kalibratie geslaagd” tonen. Het moet de gemeten kwaliteit tonen en bij onvoldoende resultaat automatisch terugvallen naar head control of grotere targets.

### Stap 6 — Opslag

Sla alleen op:

- numerieke baselines, ranges, filter- en mappingparameters;
- gekozen acties en platforminstellingen;
- scherm- en camera-identificatie die nodig is om te weten of herkalibratie nodig is.

Sla standaard niet op:

- videoframes of screenshots;
- oog- of gezichtscrops;
- ruwe sessielogs met lange tijdreeksen;
- identificerende face embeddings;
- afgeleide emotie- of gezondheidslabels.

## 7. Signaalverwerking en state-machine

### 7.1 Verwerkingsketen

```text
webcamframe
  -> MediaPipe Face Landmarker
  -> landmarks + blendshapes + transformatiematrix
  -> kwaliteitscontrole en timestamp
  -> persoonlijke normalisatie
  -> filtering / hysterese
  -> intentie-state-machine
  -> mapping naar semantische acties
  -> TouchDesigner-kanalen of OS-backend
  -> zichtbare/auditieve feedback
```

De recognizer kent alleen semantische acties zoals `MOVE`, `PRIMARY`, `DRAG_TOGGLE`, `SCROLL`, `PAUSE`. Hij mag geen CoreGraphics- of Windows-code bevatten.

### 7.2 Toestanden

```text
DISABLED
  -> CALIBRATING
  -> ARMED
  -> ACTIVE
  -> DRAGGING
  -> PAUSED
  -> LOST
```

Belangrijkste regels:

- opstarten in `DISABLED`;
- alleen bewust activeren na een neutrale armingperiode;
- in `LOST` onmiddellijk iedere ingedrukte muisknop loslaten;
- na trackingherstel terug naar `ARMED`, niet direct naar `ACTIVE`;
- een klik voltooien op release van de gezichtsschakelaar;
- de pointer mag tijdens een kandidaatactie bewegen, maar de actie moet annuleerbaar zijn;
- een cooldown voorkomt herhalen door signaalfladderen;
- een handmatige `Esc`-noodstop heeft altijd prioriteit;
- pauzestatus blijft zichtbaar, ook als overlays verder uitstaan.

Dit sluit aan op het principe van [WCAG Pointer Cancellation](https://www.w3.org/WAI/WCAG22/Understanding/pointer-cancellation.html): voer een actie bij voorkeur bij release uit en bied annulering of herstel.

### 7.3 Gebaardetectie

Iedere binaire actie gebruikt minimaal:

- een persoonlijke `threshold_on`;
- een lagere `threshold_off` voor hysterese;
- minimale actieve duur;
- maximale duur waar relevant;
- minimale neutral/release-duur;
- cooldown;
- kwaliteitsgate;
- expliciete timestamp op basis van `time.monotonic()`.

Voorlopige startwaarden — **uitsluitend te tunen in tests**:

| Instelling | Startwaarde |
|---|---:|
| debounce actief | 100 ms |
| release stabiel | 100 ms |
| cooldown na klik | 400 ms |
| dwell | 800 ms, instelbaar 400–1500 ms |
| long blink voor pauze | 1000 ms |
| trackingverlies vóór `LOST` | 150 ms |
| her-arming neutraal | 750 ms |

Een natuurlijke blink mag nooit direct dezelfde betekenis krijgen als `PRIMARY`. Als bilateraal knipperen toch wordt gekozen, moet de wizard per gebruiker gewone en bewuste sluitduur meten en aantonen dat ze voldoende te scheiden zijn.

## 8. OS-integratie

### 8.1 Platformonafhankelijke interface

```python
class InputBackend:
    def move_absolute(self, x, y): ...
    def move_relative(self, dx, dy): ...
    def button_down(self, button): ...
    def button_up(self, button): ...
    def scroll(self, dx, dy): ...
    def release_all(self): ...
    def is_authorized(self): ...
```

De state-machine roept alleen deze interface aan. `release_all()` draait bij pauze, exception, trackingverlies, script-stop en TouchDesigner-exit.

### 8.2 macOS P0

Herbruik het CoreGraphics-patroon uit `macos_gesture_control.py`, maar splits eventinjectie van herkenning. Apple documenteert in [CGEvent](https://developer.apple.com/documentation/coregraphics/cgevent) mouse moved, down/up, dragged en scroll wheel-events.

Toevoegen:

- expliciete trustcheck met [AXIsProcessTrustedWithOptions](https://developer.apple.com/documentation/applicationservices/1459186-axisprocesstrustedwithoptions);
- uitleg voor Systeeminstellingen > Privacy en beveiliging > Toegankelijkheid;
- events voor drag en scroll;
- correcte multi-monitorcoördinaten in een latere fase;
- duidelijke foutstatus wanneer toestemming ontbreekt;
- geen herhaalde OS-prompts per frame.

### 8.3 Windows P1

Implementeer dezelfde interface met [`SendInput`](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput). Houd rekening met UIPI: een proces kan geen input injecteren in applicaties met een hoger integriteitsniveau. Test normale desktopapps, elevated apps, schermranden en meerdere monitors afzonderlijk.

## 9. Privacy en beveiliging

Het bestaande lokale/offline ontwerp is de juiste basis. Camerabeelden verlaten de ingebedde browser niet; alleen lokale numerieke resultaten gaan via `ws://localhost` naar TouchDesigner.

Productregels:

- camera alleen starten na expliciete gebruikersactie of duidelijk ingestelde autostart;
- permanente visuele camera/control-indicator;
- geen netwerkfallback, analytics of cloudlogging;
- WebSocket uitsluitend lokaal binden en niet op het LAN publiceren;
- log standaard events en timings, geen frames of crops;
- profielen lokaal en verwijderbaar houden;
- identiteitsvergelijking en face embeddings expliciet buiten scope houden;
- privacytekst precies beschrijven: lokaal betekent niet dat cameradata geen persoonsgegevens kan zijn.

De [AVG, artikel 4(14)](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=celex%3A32016R0679) definieert biometrische gegevens als technisch verwerkte fysieke, fysiologische of gedragskenmerken die unieke identificatie mogelijk maken of bevestigen. Deze functie heeft dat doel niet en moet geen identificatietemplate bouwen. Dat beperkt risico, maar is geen juridisch advies of automatische uitzondering van alle AVG-verplichtingen.

## 10. Uitgebreid implementatieplan

### Fase 0 — Meetbare spike

Doel: bewijzen welke signalen bij de huidige camera werkelijk stabiel zijn.

Werk:

- maak een diagnostisch scherm met ruwe en gefilterde hoofd-, oog- en wenkbrauwsignalen;
- toon timestamp, frameleeftijd, framerate, face size en trackingstatus;
- laat testevents alleen in een log verschijnen, nog zonder OS-injectie;
- neem korte numerieke sessies op voor neutral, head range, natuurlijke blink, wink en brow raise;
- controleer links/rechts en de invloed van `Wflip` expliciet;
- schakel alle andere visiontasks uit tijdens de benchmark.

Deliverables:

- `td_scripts/face_tracking/face_control_core.py`;
- `td_scripts/face_tracking/face_control_diagnostics.py` of equivalent TouchDesigner-paneel;
- compacte JSON-profielstructuur;
- tests met opgeslagen, geanonimiseerde numerieke fixtures — geen beelden.

Exitcriteria:

- geen event bij afwezig gezicht;
- stabiele timestampverwerking op 30 fps;
- gekozen schakelaar heeft in vijf herhalingen duidelijke scheiding tussen neutral en actief;
- links/rechts blijft correct bij beide flipinstellingen.

### Fase 1 — Head pointer op macOS

Doel: betrouwbare cursor zonder klik.

Werk:

- haal yaw/pitch/roll uit de bestaande transformatiematrix;
- implementeer Absolute Head en Velocity Head;
- voeg deadzone, gain, clamp en adaptieve filtering toe;
- implementeer `MacOSInputBackend` met autorisatiecheck;
- voeg `DISABLED`, `ARMED`, `ACTIVE`, `PAUSED` en `LOST` toe;
- bied `Esc`, hoek-hold en TouchDesigner-toggle als stopmethoden;
- herstel nooit automatisch naar actief na trackingverlies.

Exitcriteria:

- cursor stopt binnen één nieuw frame plus verwerkingstijd na pauze;
- geen sprong na kort trackingverlies;
- geen cursorbeweging door verouderde frames;
- systeem blijft bestuurbaar met gewone muis/toetsenbord;
- 10 minuten bediening zonder vastgelopen state of exception.

### Fase 2 — Persoonlijke gezichtsschakelaars

Doel: veilige primaire selectie.

Werk:

- implementeer wink, brow raise, dwell en long blink als losse recognizers;
- voeg calibratiewizard met geschiktheidsmeting toe;
- activeer precies één primaire schakelaar tegelijk;
- klik op release, met hysterese, debounce en cooldown;
- toon kandidaatactie en progressie voordat hij afgaat;
- voeg toggle-drag en expliciete cancel toe;
- roep `release_all()` aan op ieder foutpad.

Exitcriteria per gekozen schakelaar:

- minimaal 30 bedoelde activaties in een test;
- ≥95% bedoelde activaties herkend;
- hoogstens 1 foutieve activatie in 10 minuten normaal kijken/praten;
- geen klik door gewone bilaterale knippers wanneer wink is geselecteerd;
- drag wordt altijd beëindigd bij pauze, verlies of exception.

Deze percentages zijn productdoelen, geen bekende MediaPipe-garanties.

### Fase 3 — Toegankelijke bediening en TouchDesigner-kanalen

Doel: bruikbaarheid buiten een ontwikkelaarsdemo.

Werk:

- publiceer alle semantische kanalen uit §5.4;
- voeg grote instellingen, duidelijke statuskleuren en tekstlabels toe;
- zorg dat alles ook met muis en toetsenbord kan;
- maak dwell-tijd, filtersterkte, gain, deadzone en acties instelbaar;
- bied klikalternatieven voor drag en contextmenu;
- voeg profiel opslaan, resetten en verwijderen toe;
- documenteer cameraopstelling, licht, brilreflecties en permissies.

Exitcriteria:

- volledige setup zonder code wijzigen;
- geen control die alleen via face control bereikbaar is;
- eigen targets minimaal 44 × 44 CSS-pixels waar praktisch;
- pauze-, tracking- en permissiestatus zijn ondubbelzinnig zichtbaar.

### Fase 4 — Eye-assisted pointer

Doel: onderzoeken of ogen head control aantoonbaar verbeteren.

Werk:

- bereken irispositie relatief aan stabiele ooghoek-/ooglidlandmarks;
- combineer dit met eye-look-blendshapes en hoofdpose;
- vergelijk `head-only`, `eye-only` en `head + eye fine adjustment`;
- voeg gaze-clutch toe zodat normaal rondkijken geen cursorbeweging veroorzaakt;
- beperk oogcorrectie tot een lokale radius rond de head-pointer;
- log alleen afgeleide numerieke signalen.

Promotiecriterium:

- hybride modus verlaagt selectietijd of foutpercentage statistisch/praktisch relevant zonder meer false activations of hogere vermoeidheid. Zo niet, blijft de functie experimenteel.

### Fase 5 — Gekalibreerde gaze-to-screen

Doel: experimentele pure oogbesturing voor grote doelen.

Werk:

- bouw negenpuntskalibratie en aparte validatie;
- implementeer ridge/polynomiale regressie lokaal;
- toon heatmap van validatiefout per schermregio;
- detecteer drift via periodieke controlepunten;
- bied éénpuntscorrectie en volledige herkalibratie;
- pas target expansion/snapping alleen in eigen UI toe;
- test bril, verschillende lichtsituaties, zithouding en hoofdbeweging;
- laat de modus weigeren wanneer validatie onvoldoende is.

Voorlopige productgate:

- mediane fout ≤5% van schermdiagonaal;
- 95e-percentielfout ≤10%;
- ≥90% eerste-poging-selectie op doelen van 96 × 96 pixels in de testresolutie;
- geen onbedoelde systeemklik gedurende 10 minuten lezen/scannen;
- herkalibratie in minder dan 60 seconden.

Deze gates moeten na de eerste dataset worden aangescherpt. Ze zijn bewust geen claim dat de huidige webcam dit al haalt.

### Fase 6 — Windows en meerdere schermen

Werk:

- implementeer `WindowsInputBackend` met `SendInput`;
- test DPI-scaling, negatieve virtual-desktopcoördinaten en monitorwissels;
- sla kalibratie per camera-, scherm- en resolutieconfiguratie op;
- valideer UIPI-fouten zichtbaar;
- draai dezelfde functionele en veiligheidstests op macOS en Windows.

### Fase 7 — Performance en productisering

Werk:

- profileer detectie, JSON-serialisatie, WebSocket, TD-cook en OS-eventtijd afzonderlijk;
- verplaats Face Landmarker naar een Web Worker als de hoofdthread de latency domineert;
- verstuur optioneel een compact `faceControlResults`-bericht naast ruwe data;
- verlaag updatefrequentie van diagnostiek zonder besturingsfrequentie te verlagen;
- pin model- en dependencyversies en voeg migratietests toe;
- voeg shutdown-hooks en foutinjectietests toe;
- voer tests met de beoogde gebruikers uit voordat toegankelijkheidsclaims worden gemaakt.

## 11. Test- en meetplan

### 11.1 Unit tests

- matrix naar yaw/pitch/roll bij bekende matrices;
- flip- en coördinatenconversie;
- persoonlijke normalisatie bij normale en bijna-nul range;
- hysterese, debounce, release en cooldown;
- wink versus bilaterale blink;
- state-transities inclusief alle foutpaden;
- `release_all()` idempotent;
- regressiefit en validatiesplit;
- profielmigratie en corrupte profielen.

### 11.2 Replaytests

Gebruik korte numerieke tijdreeksen met timestamps voor:

- normaal kijken en knipperen;
- bedoelde wink;
- brow raise;
- langzaam en snel hoofdbewegen;
- brilreflectie of tijdelijk bedekt oog;
- framegap, vertraagd frame en out-of-order timestamp;
- gezicht verdwijnt tijdens drag;
- flip verandert tijdens pauze.

Verwachte semantische eventreeksen worden als golden fixtures opgeslagen. Geen video nodig.

### 11.3 Pointerbenchmark

Gebruik een multidirectionele Fitts-taak met verschillende doelgroottes en afstanden. Meet:

- movement time;
- first-attempt hit rate en totale error rate;
- effectieve target width en throughput;
- overshoot en aantal correcties;
- selectietijd apart van beweegtijd;
- false activations buiten de taak;
- jitter bij stilhouden;
- NASA-TLX of korte vermoeidheids-/comfortscore;
- voorkeur na head-only, hybrid en gaze-only.

De methode sluit aan bij de evaluatietraditie rond ISO 9241-411; zie [MacKenzie, Towards a standard for pointing device evaluation](https://doi.org/10.1016/j.ijhcs.2004.09.001).

### 11.4 Performancebudget

Voorlopige doelen op een ondersteunde machine:

- bron: 30 fps bij 720p;
- p95 end-to-end beweging-latency ≤100 ms;
- p95 click-event-latency na geldige release ≤100 ms;
- geen groeiende framequeue;
- trackingverlies naar `release_all()` ≤100 ms waar de inputframerate dit toelaat;
- detectie en eventloop blijven realtime volgens de bestaande `realTimeRatio`-meting.

Meet met monotone timestamps per stadium. `Date.now()` alleen is onvoldoende om frameleeftijd en klokverschillen betrouwbaar te analyseren.

### 11.5 Testmatrix

Minimaal variëren:

- macOS en later Windows;
- ingebouwde webcam en externe 720p-camera;
- bril zonder/met reflectie, indien beschikbaar;
- daglicht, warm binnenlicht en matig licht;
- lichte en donkere huidtinten binnen de beschikbare testgroep;
- neutrale en drukke achtergrond;
- 50–80 cm camera-afstand;
- kleine houdingsverandering na kalibratie;
- één en meerdere monitors;
- 100%, 125%, 150% en 200% display scaling waar van toepassing.

Een diverse gebruikerstest is nodig omdat de modelkaart wel evaluatie over gender en huidtinten beschrijft, maar dat geen garantie is voor individuele geschiktheid als assistive switch.

## 12. Risico's en mitigaties

| Risico | Impact | Mitigatie |
|---|---:|---|
| gewone blink wordt klik | hoog | wink als standaard, persoonlijke duur, click-on-release, cooldown |
| Midas touch bij gaze | hoog | clutch/modus, dwellfeedback, pauze, geen click-on-look |
| drag blijft vast | zeer hoog | centrale `release_all()` op verlies, pause, exception en exit |
| kalibratiedrift | hoog | validatiemeter, driftcheck, snelle herkalibratie, head fallback |
| kleine doelen onbereikbaar | hoog | grotere doelen, snapping/expansion in eigen UI, head fine control |
| slechte belichting/bril | middel/hoog | live quality gate, setupfeedback, alternatieve schakelaar |
| gespannen gezicht/vermoeidheid | middel/hoog | comfortabele range, toggle-acties, profielen, sessietest |
| flip keert besturing om | hoog | automatische expliciete fliptest en fixturetests |
| main-thread blokkering | middel | ongebruikte modellen uit, profiling, Worker-fase |
| WebGazer-licentieconflict | hoog | niet shippen als dependency; eigen kleine regressielaag |
| privacyverwachting klopt niet | hoog | lokale verwerking, geen beelden/logs, duidelijke indicator en tekst |
| OS-permissie ontbreekt | middel | trustcheck vóór activeren, setupinstructie, geen stille failure |
| één expressie niet uitvoerbaar | hoog | wink, brow, dwell, mond en externe input als alternatieven |

## 13. Bestandsplan

Voorgestelde structuur; namen mogen tijdens implementatie aan TouchDesigner-conventies worden aangepast:

```text
src/
  faceLandmarks.js                 bestaand; timestamps/compact output later
  faceControlFeatures.js           optioneel bij browser-side featureextractie

td_scripts/face_tracking/
  face_control_core.py             filters, recognizers, states, mapping
  face_control_profile.py          kalibratie en profielvalidatie
  face_control_diagnostics.py      metrics en ontwikkeloutput
  input_backend.py                 abstracte backend
  macos_input_backend.py           CoreGraphics + Accessibility-check
  windows_input_backend.py         SendInput, latere fase
  face_control_callbacks.py        dunne TouchDesigner-koppeling

tests/
  face_control/
    fixtures/                      alleen numerieke afgeleide samples
    test_filters.py
    test_recognizers.py
    test_state_machine.py
    test_calibration.py
    test_coordinates.py
```

De eerste spike mag in één extern Execute DAT-script beginnen om snel te leren. Splits het vóór toevoeging van drag, meerdere backends of profielopslag; anders raken visionlogica, states en destructieve OS-events te sterk verweven.

## 14. Definitie van “klaar” voor versie 1

Versie 1 is pas klaar wanneer:

- één gezicht de macOS-pointer stabiel kan bewegen;
- de gebruiker uit minstens wink, brow en dwell kan kiezen;
- kalibratie en kwaliteitsvalidatie zonder codewijziging werken;
- gewone knippers niet als wink-click worden gezien;
- alle exit- en foutpaden een drag veilig vrijgeven;
- pauze en trackingstatus permanent zichtbaar zijn;
- bediening naast muis en toetsenbord kan bestaan;
- numerieke replay- en state-tests slagen;
- de pointerbenchmark de afgesproken nauwkeurigheid en false-positive-doelen haalt;
- geen beelden, face crops of identificatietemplates worden opgeslagen;
- setup, privacy, permissies, beperkingen en herkalibratie zijn gedocumenteerd.

Pure gaze-to-screen is **geen blocker** voor versie 1. Die functie wordt alleen productierijp genoemd als Fase 5 zijn eigen validatiegates haalt.

## 15. Concrete eerstvolgende sprint

Aanbevolen volgorde voor de eerstvolgende implementatiesprint:

1. diagnostiek voor head pose, blink, wink en brow toevoegen;
2. fliprichting en landmarks/matrix op live data valideren;
3. kalibratieprofiel en quality gate bouwen;
4. head-only cursor achter `ENABLED = False` implementeren;
5. macOS Accessibility vooraf controleren;
6. state-machine en noodstop testen zonder klik;
7. wink en brow als log-events A/B-testen;
8. één primaire schakelaar activeren en click-on-release toevoegen;
9. replaytests en 10-minuten false-activation-test draaien;
10. pas daarna drag, scroll en eye-assisted control toevoegen.

Ruwe tijdsinschatting voor één ervaren ontwikkelaar, exclusief gebruikerstestwerving:

| Onderdeel | Indicatie |
|---|---:|
| spike en diagnostiek | 2–3 dagen |
| head pointer + macOS-backend | 2–4 dagen |
| kalibratie + drie schakelaars | 4–6 dagen |
| tests, fail-safes en documentatie | 3–5 dagen |
| eye-assisted experiment | 3–5 dagen |
| pure gaze-calibratieprototype | 5–10 dagen |
| Windows-backend en platformtests | 3–6 dagen |

Dit zijn planningsschattingen, geen onderzoeksresultaten; TouchDesigner-integratie en beschikbaarheid van testgebruikers zijn de grootste onzekerheden.

## 16. Bronnen en onderzoeksverantwoording

Belangrijkste geraadpleegde bronnen:

- [Google AI Edge — Face landmark detection guide for Web](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker/web_js), bijgewerkt 17 augustus 2026.
- [Google MediaPipe — Model Card Blendshape V2](https://storage.googleapis.com/mediapipe-assets/Model%20Card%20Blendshape%20V2.pdf), modeldatum 11 november 2022.
- [Google MediaPipe — Iris](https://github.com/google/mediapipe/blob/master/docs/solutions/iris.md), officiële legacydocumentatie met de gaze-beperking.
- [Papoutsaki et al. — WebGazer: Scalable Webcam Eye Tracking Using User Interactions](https://cs.brown.edu/people/apapouts/papers/ijcai2016webgazer.pdf), IJCAI 2016.
- [Brown HCI — WebGazer repository](https://github.com/brownhci/WebGazer), licentie- en maintenancestatus geraadpleegd 3 september 2026.
- [Betke, Gips & Fleming — The Camera Mouse](https://pubmed.ncbi.nlm.nih.gov/12173734/), IEEE Transactions on Neural Systems and Rehabilitation Engineering, 2002.
- [Istance et al. — Snap Clutch](https://doi.org/10.1145/1344471.1344523), ETRA 2008.
- [Casiez, Roussel & Vogel — 1€ Filter](https://gery.casiez.net/publications/CHI2012-casiez.pdf), CHI 2012.
- [W3C — Web Content Accessibility Guidelines 2.2](https://www.w3.org/TR/WCAG22/), Recommendation van 5 oktober 2023.
- [Apple — CGEvent](https://developer.apple.com/documentation/coregraphics/cgevent) en [AXIsProcessTrustedWithOptions](https://developer.apple.com/documentation/applicationservices/1459186-axisprocesstrustedwithoptions), actuele platformdocumentatie.
- [Microsoft — SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput), actuele platformdocumentatie.
- [EU — Verordening 2016/679, artikel 4](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=celex%3A32016R0679), primaire wetstekst.
- [MacKenzie — Towards a standard for pointing device evaluation](https://doi.org/10.1016/j.ijhcs.2004.09.001), International Journal of Human-Computer Studies, 2004.

Onderzocht zijn de benodigde MediaPipe-uitgangen en beperkingen, gaze-kalibratie, head pointing, selectie/Midas touch, filtering, toegankelijkheid, macOS/Windows-eventinjectie, privacy en de daadwerkelijke ZaaMotion-architectuur. Verder zoeken levert nu waarschijnlijk minder waarde op dan meten met het huidige model, de huidige camera en echte gebruikers. De voornaamste resterende vragen — persoonlijke scheidbaarheid van wink/wenkbrauw, gaze-drift, latency en vermoeidheid — kunnen alleen door de spike en gebruikerstest betrouwbaar worden beantwoord.
