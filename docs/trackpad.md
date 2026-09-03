# Trackpadbesturing met MediaPipe en TouchDesigner

Status: onderzoeks- en implementatieplan  
Datum: 2 september 2026  
Doelplatformen: eerst macOS, daarna Windows

## 1. Samenvatting en hoofdkeuze

Dit project kan een bruikbare **trackpad-achtige handbesturing** leveren, maar een webcam met MediaPipe is technisch geen echte trackpad. Een fysieke trackpad meet stabiele contacten op een oppervlak, terwijl MediaPipe uit camerabeelden een geschat handskelet levert. Daardoor ontbreken echte aanraking, druk, haptiek en door het besturingssysteem beheerde contact-ID's.

De aanbevolen oplossing bestaat daarom uit:

1. een **tabletop-modus** als standaard: de onderarm en hand rusten op of vlak boven een tafel;
2. een optionele **air-modus** voor presentaties en installaties;
3. relatieve cursorbesturing met clutching, zoals op een echte trackpad;
4. een eigen state-machine voor klikken, slepen en scrollen;
5. native muis-, scroll- en toetsenbordevents per besturingssysteem;
6. eerst een kleine betrouwbare gebarenset, daarna experimentele multi-fingergebaren;
7. een afzonderlijke OS-backend achter één platformonafhankelijke interface.

Een echte virtuele HID-trackpad wordt niet aanbevolen voor de eerste productversie. Die route vereist op Windows een geïnstalleerde en ondertekende driver en op macOS een aparte ondertekende applicatie plus door Apple beheerde entitlements.

## 2. Productdoelen

De eerste versie moet betrouwbaar ondersteunen:

- relatieve cursorbeweging;
- linkerklik;
- knop ingedrukt houden en slepen;
- rechterklik;
- horizontaal en verticaal scrollen;
- pauzeren en hervatten;
- veilige annulering bij trackingverlies;
- instelbare gevoeligheid, filtering en natuurlijke scrollrichting;
- werking buiten het TouchDesigner-venster;
- macOS, gevolgd door Windows.

Later en alleen na praktijktests:

- zoom;
- rotatie;
- systeemgebaren voor vensters, apps en desktops;
- scrollmomentum;
- bediening met twee handen;
- optionele toegankelijkheidsprofielen.

Niet beloofd voor de standaardversie:

- Force Touch of betrouwbare drukmeting;
- fysieke of haptische klikfeedback;
- perfecte palm rejection zoals een hardwaretrackpad;
- volledig identieke gebaren in iedere applicatie;
- registratie als echte Apple Magic Trackpad of Windows Precision Touchpad.

## 3. Hoe een echte trackpad werkt

Een moderne trackpad bevat een capacitieve sensor die meerdere contactpunten tegelijk scant. De driver rapporteert die contacten aan het besturingssysteem. Een Windows Precision Touchpad rapporteert onder andere:

- een persistent contact-ID voor de levensduur van ieder contact;
- X- en Y-coördinaten;
- tip/contact aan of uit;
- een confidence-vlag voor bedoeld of onbedoeld contact;
- optioneel breedte, hoogte, druk en azimuth;
- scantijd en totaal aantal contacten;
- eventueel een mechanische of haptische knopstatus.

Windows verwacht voor een Precision Touchpad minimaal drie en maximaal vijf gelijktijdig rapporteerbare contacten. Het besturingssysteem gebruikt de contactstroom vervolgens voor cursorbeweging, palm rejection, scrollen en systeemgebaren.

Bron: [Windows Precision Touchpad Collection](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/touchpad-windows-precision-touchpad-collection).

Trackpadgebaren zijn geen losse poses, maar reeksen met een levenscyclus:

```text
contact begint
    -> kandidaatgebaar
    -> herkenner kiest één gebaar
    -> update-events
    -> einde of annulering
```

Een gekozen gebaar hoort niet ieder frame opnieuw te worden geclassificeerd. Wanneer het aantal vingers of de betekenis verandert, wordt het bestaande gebaar beëindigd of geannuleerd voordat een nieuw gebaar begint. Dit model wordt ook gebruikt door libinput.

Bron: [libinput gesture lifecycle](https://wayland.freedesktop.org/libinput/doc/1.30.1/gestures.html).

### 3.1 Eén vinger

Eén contact beweegt de cursor relatief. Het besturingssysteem past doorgaans een snelheidscurve toe: langzame bewegingen blijven precies en snelle bewegingen leggen meer schermafstand af. Het doel van versnelling is vooral om minder fysieke ruimte en minder clutching nodig te hebben.

### 3.2 Twee vingers

Twee contacten kunnen verschillende signalen opleveren:

- gezamenlijke translatie van het middenpunt: scroll;
- verandering van onderlinge afstand: zoom;
- verandering van onderlinge hoek: rotatie;
- korte gezamenlijke aanraking: secundaire klik.

De herkenner moet eerst bepalen welke component dominant is en het gebaar daarna vergrendelen.

### 3.3 Drie en vier vingers

Deze gebaren worden doorgaans pas herkend nadat het contactaantal stabiel is. macOS en Windows koppelen swipes onder meer aan Mission Control, taakweergave, het bureaublad, applicaties en virtuele desktops.

Bronnen:

- [Apple Multi-Touch gestures](https://support.apple.com/en-ie/102482)
- [Windows touchpad gestures](https://support.microsoft.com/en-US/Windows/Hardware/Input-Devices/touch-gestures-for-windows)

## 4. Wat MediaPipe werkelijk levert

MediaPipe Hand Landmarker levert per gedetecteerde hand:

- handedness: links of rechts;
- 21 landmarks met genormaliseerde beeldcoördinaten `x`, `y` en relatieve diepte `z`;
- 21 world landmarks in geschatte meters rond het geometrische handcentrum.

Bron: [MediaPipe Hand Landmarker voor Web](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker/web_js).

MediaPipe levert niet:

- echt oppervlakcontact;
- druk of Force Touch;
- contactbreedte van de vingertop op een vlak;
- haptische terugkoppeling;
- stabiele contact-ID's zoals een trackpaddriver;
- de trackpadgebaren die macOS of Windows zelf al heeft herkend.

De ingebouwde Gesture Recognizer kent slechts een beperkte set poses:

```text
None
Closed_Fist
Open_Palm
Pointing_Up
Thumb_Down
Thumb_Up
Victory
ILoveYou
```

Pinch, scroll, zoom, rotatie en drie- of viervingerswipes zitten daar niet bij. Die moeten dus uit landmarkgeometrie en beweging door de tijd worden afgeleid.

Bron: [MediaPipe Gesture Recognizer voor Web](https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer/web_js).

## 5. Ergonomie: tabletop tegenover air

### 5.1 Tabletop-modus — aanbevolen

De gebruiker laat onderarm en hand rusten op of vlak boven een tafel. De camera kijkt schuin of van boven naar de hand. De tafel hoeft geen aanraking te detecteren; hij dient als fysieke ondersteuning.

Voordelen:

- minder vermoeidheid;
- minder beweging van schouder en elleboog;
- stabielere handpositie;
- kleinere en beter controleerbare bewegingen;
- conceptueel dichter bij een trackpad.

Nadelen:

- vingers kunnen elkaar vanuit de camera overlappen;
- een lage camerahoek geeft occlusie;
- echte tafelcontactdetectie blijft met één RGB-camera onzeker.

### 5.2 Air-modus — optioneel

De gebruiker beweegt de hand vrij in de lucht. Dit is bruikbaar voor installaties, presentaties en korte interacties, maar niet ideaal voor langdurig desktopwerk.

Onderzoek noemt vermoeidheid, ongemak, jitter en lagere precisie als terugkerende problemen bij mid-air handinteractie. Oppervlakondersteuning verbetert doorgaans comfort, snelheid en precisie.

Bronnen:

- [SurfaceXR, Google Research/IEEE VR 2026](https://research.google/pubs/surfacexr-fusing-smartwatch-imus-and-ego-centric-hand-pose-for-seamless-surface-interactions/)
- [Apple HIG: Gestures](https://developer.apple.com/design/human-interface-guidelines/gestures/)

### 5.3 Productbeslissing

De gebruikersinterface krijgt een parameter `Control Mode` met:

- `Tabletop` als standaard;
- `Air` als alternatief;
- later eventueel `Absolute Installation` voor kunstinstallaties waarbij absolute mapping juist gewenst is.

## 6. Onderzoek naar selectie: tap, pinch en dwell

Een vergelijkend Fitts-law-onderzoek naar push, tap, dwell en pinch vond dat een indexvinger-tap snel en nauwkeurig kon zijn, pinch relatief snel maar foutgevoeliger en fysiek/cognitief zwaarder was, en dwell nauwkeurig maar bewust traag was. Bij tap bleek de verandering van de vingergewrichtshoek betrouwbaarder dan alleen de verticale vingersnelheid.

Bron: [Push, Tap, Dwell, and Pinch](https://www.yorku.ca/mack/iss2022.html).

Dit onderzoek gebruikte een Leap Motion-dieptesensor en is dus geen direct bewijs voor een monoculaire webcam. Daarom moet dit project tap en pinch beide implementeren en met dezelfde testtaak vergelijken.

Aanbevolen standaardkandidaten:

- `Index Tap`: wijsvinger kort buigen en weer strekken;
- `Pinch Click`: duim en wijsvinger kort samenbrengen;
- `Dwell`: alleen als optionele toegankelijkheidsmodus.

Pinch blijft logisch voor slepen omdat het een duidelijke vasthoudtoestand heeft:

```text
pinch begint -> mouse down
pinch blijft -> drag updates
pinch eindigt -> mouse up
```

## 7. Gebarenmatrix

| Functie | Voorgesteld gebaar | Prioriteit | Verwachte status |
|---|---|---:|---|
| Cursor | Wijsvinger actief, relatieve hand/palmbeweging | P0 | Kernfunctie |
| Clutch | Wijsvingerpose loslaten | P0 | Kernfunctie |
| Linkerklik A | Korte buiging wijsvinger | P0 | A/B-test |
| Linkerklik B | Korte duim-wijsvinger-pinch | P0 | A/B-test |
| Slepen | Pinch vasthouden en bewegen | P0 | Kernfunctie |
| Scroll verticaal | Twee vingers gestrekt, gezamenlijke Y-beweging | P0 | Kernfunctie |
| Scroll horizontaal | Twee vingers gestrekt, gezamenlijke X-beweging | P1 | Na verticale scroll |
| Rechterklik | Duim-middelvinger-pinch | P1 | Experimenteel |
| Zoom | Verandering afstand tussen twee virtuele contacten | P2 | Experimenteel |
| Rotatie | Verandering onderlinge hoek | P2 | Experimenteel |
| Mission Control/taakweergave | Geactiveerde palm-swipe omhoog | P2 | OS-sneltoets |
| Bureaublad | Geactiveerde palm-swipe omlaag | P2 | OS-sneltoets |
| Apps wisselen | Geactiveerde swipe links/rechts | P2 | OS-sneltoets |
| Desktops wisselen | Apart geactiveerde swipe links/rechts | P2 | OS-sneltoets |
| Pauze/hervat | Vuist 0,6-0,8 seconde | P0 | Veiligheid |
| Noodstop | Fysieke toets plus zichtbaar schermgebied | P0 | Veiligheid |

### 7.1 Waarom open palm niet als directe toggle

Open-palm-detectie kan onbedoeld activeren wanneer iemand alleen de hand in beeld brengt of verplaatst. Dit is een vorm van het Midas-touch-probleem. Onderzoek naar mid-air translation rapporteert daarnaast meer problemen met pinch bij handrotatie en langdurig gebruik.

Bron: [Midair Gestural Techniques for Translation Tasks](https://onlinelibrary.wiley.com/doi/10.1155/2022/9362916).

Een vuist die bewust enige tijd moet worden vastgehouden is minder gemakkelijk per ongeluk te activeren. De pauzestatus moet altijd zichtbaar zijn.

## 8. Bewegingsmodel

### 8.1 Geen absolute mapping als standaard

Absolute mapping gebruikt:

```text
camera_x -> screen_x
camera_y -> screen_y
```

Dat veroorzaakt sprongen bij trackingherstel, vereist een grote werkruimte en voelt meer als aanwijzen dan als een trackpad.

Relatieve mapping gebruikt:

```text
delta_hand = hand_now - hand_previous
delta_cursor = transfer_function(delta_hand, snelheid, gevoeligheid)
cursor_now = cursor_previous + delta_cursor
```

Wanneer de actieve pose verdwijnt, wordt de koppeling losgelaten. Bij opnieuw activeren wordt de huidige handpositie het nieuwe nulpunt zonder cursorsprong.

### 8.2 Bewegingsreferentie

Voor de eerste test worden twee bronnen A/B-vergeleken:

1. indexvingertip;
2. stabiel palmcentrum uit landmarks `0`, `5`, `9`, `13` en `17`.

Het palmcentrum is waarschijnlijk stabieler en verschuift minder wanneer duim en wijsvinger pinchen. De vingertip kan intuïtiever zijn voor fijne correcties. Een mogelijke latere hybride is:

```text
cursor_delta = palm_translation + fine_gain * local_index_motion
```

Deze hybride wordt pas toegevoegd als de eenvoudige varianten zijn gemeten.

### 8.3 Schaalnormalisatie

Afstanden mogen niet rechtstreeks in genormaliseerde beeldpixels worden beoordeeld. De hand wordt groter wanneer hij dichter bij de camera komt.

Een bruikbare schaal is bijvoorbeeld:

```text
palm_scale = distance(index_mcp[5], pinky_mcp[17])
normalized_pinch = distance(thumb_tip[4], index_tip[8]) / palm_scale
```

Alternatieven zoals pols tot middelvinger-MCP worden tijdens kalibratie vergeleken. World landmarks kunnen aanvullende relatieve 3D-informatie geven, maar hun diepte uit één RGB-camera mag niet als echte metrische druksensor worden behandeld.

### 8.4 Handlokale coördinaten

Vingerstrekking moet uit gewrichtshoeken worden bepaald, niet alleen uit regels als `tip.y < pip.y`. Een Y-regel faalt zodra de hand draait.

De state-machine gebruikt daarom:

- buighoeken rond MCP, PIP en DIP;
- palmvlak en palmas;
- projectie van beweging op een handlokaal of gekalibreerd vlak;
- handedness voor consistente links/rechtsinterpretatie.

### 8.5 Deadzone en versnelling

De cursorpipeline wordt:

```text
ruwe landmarks
    -> schaalnormalisatie
    -> trackingvalidatie
    -> adaptief filter
    -> deadzone
    -> snelheidscurve
    -> subpixelaccumulator
    -> OS-event
```

Langzame beweging krijgt lage gain voor precisie. Snelle beweging krijgt hogere gain om het scherm zonder grote armbeweging te doorkruisen. De exacte curve wordt niet vooraf als universeel getal vastgelegd; die wordt met gelogde trajecten en Fitts-tests getuned.

## 9. Filtering en timestamps

### 9.1 1-eurofilter

Een vaste exponentiële smoothingfactor is frame-rateafhankelijk en dwingt een vaste keuze tussen jitter en vertraging af. Het 1-eurofilter gebruikt bij lage snelheid een lage cutoff tegen jitter en verhoogt de cutoff bij snelle beweging om lag te beperken.

Bron en referentie-implementaties: [1€ Filter](https://gery.casiez.net/1euro/).

De parameters worden per signaaltype ingesteld:

- cursorpositie;
- pinchafstand;
- vingerbuighoek;
- scrollvector;
- eventueel rotatiehoek.

Dezelfde parameters hoeven niet voor alle signalen optimaal te zijn.

### 9.2 Vereiste timestamps

Ieder nieuw camerapakket moet minimaal bevatten:

```json
{
  "sequence": 1234,
  "captureTimeMs": 1788345600123,
  "videoTime": 42.366,
  "gestureResults": {},
  "resolution": {"width": 1280, "height": 720}
}
```

De ontvanger verwerkt iedere `sequence` exact eenmaal. Zonder sequence verwerkt een Execute DAT op 60 fps hetzelfde cameraresultaat mogelijk twee keer wanneer de camera 30 fps levert.

### 9.3 Trackingverlies

Wanneer geen nieuw geldig pakket binnen een configureerbare timeout aankomt:

1. alle ingedrukte muisknoppen loslaten;
2. scroll- of gestureinde sturen waar ondersteund;
3. state-machine naar `LOST` of `DISARMED` zetten;
4. pas na een stabiele nieuwe pose opnieuw koppelen;
5. nooit de cursor naar de nieuwe handpositie laten springen.

## 10. State-machine

Voorgestelde hoofdtoestanden:

```text
DISABLED
  -> SEARCHING
  -> ARMING
  -> POINTER
       -> TAP_CANDIDATE -> CLICK -> POINTER
       -> PRESSING -> DRAGGING -> POINTER
       -> MULTI_CANDIDATE
            -> SCROLL_LOCKED
            -> ZOOM_LOCKED
            -> ROTATE_LOCKED
       -> SWIPE_CANDIDATE -> SYSTEM_ACTION -> COOLDOWN
  -> LOST
  -> DISABLED
```

Regels:

- `ARMING` vereist een korte stabiele bedoelde pose;
- een hand die al pincht wanneer hij in beeld komt mag niet direct klikken;
- `mouseDown` wordt alleen op een toestandsovergang verstuurd;
- `mouseUp` wordt altijd verstuurd bij pinch-release, trackingverlies, pauze, projectstop en exception;
- scroll, zoom en rotatie blijven na selectie vergrendeld;
- verandering van vingerconfiguratie annuleert eerst het huidige gebaar;
- na een systeemactie geldt een cooldown;
- state-transities worden gelogd voor reproduceerbare debugging.

## 11. Tweevingerclassificatie

Voor twee virtuele contactpunten `p1` en `p2`:

```text
centroid = (p1 + p2) / 2
distance = length(p2 - p1)
angle = atan2(p2.y - p1.y, p2.x - p1.x)
```

Per nieuw sample worden berekend:

```text
translation = delta(centroid)
scale_change = delta(log(distance))
rotation_change = wrapped_delta(angle)
```

De kandidaatfase verzamelt kort bewijs. Daarna:

- dominante translatie -> `SCROLL_LOCKED`;
- dominante schaalverandering -> `ZOOM_LOCKED`;
- dominante hoekverandering -> `ROTATE_LOCKED`;
- onvoldoende bewijs -> kandidaat blijft actief of wordt geannuleerd.

Apple waarschuwt dat vergelijkbare pinch- en rotatiegebaren gemakkelijk kunnen conflicteren en expliciet getest moeten worden.

Bron: [Apple HIG voor augmented reality](https://developer.apple.com/design/human-interface-guidelines/augmented-reality).

## 12. macOS-backend

### 12.1 Praktische standaardroute

Core Graphics kan systeemwijde muisevents maken voor:

- cursorbeweging;
- linker- en rechterknop down/up;
- dragging;
- verticale en horizontale scroll.

Pixelgebaseerde scroll-events worden door de meeste applicaties als vloeiende scroll geïnterpreteerd.

Bronnen:

- [Apple CGEvent](https://developer.apple.com/documentation/coregraphics/cgevent)
- [Apple CGScrollEventUnit](https://developer.apple.com/documentation/coregraphics/cgscrolleventunit)
- [Apple CGEventField](https://developer.apple.com/documentation/coregraphics/cgeventfield)

Voor scrollen moeten waar mogelijk begin-, update-, eind- en eventueel momentumfasen worden gebruikt. Native AppKit-gebaren hebben een expliciete faselevenscyclus.

Bron: [NSEvent phase](https://developer.apple.com/documentation/appkit/nsevent/phase-swift.property).

### 12.2 Toestemming

TouchDesigner moet bij **Systeeminstellingen -> Privacy en beveiliging -> Toegankelijkheid** worden toegestaan om de Mac te besturen.

Bron: [Apple: Allow accessibility apps to access your Mac](https://support.apple.com/guide/mac-help/allow-accessibility-apps-to-access-your-mac-mh43185/26/mac/26).

### 12.3 Zoom, rotatie en systeemgebaren

AppKit documenteert hoe applicaties echte trackpadgebaren ontvangen via `magnifyWithEvent`, `rotateWithEvent` en `swipeWithEvent`. De publieke Core Graphics-route biedt wel muis-, toetsenbord- en scrollconstructie, maar geen even eenvoudige, universeel gedocumenteerde globale constructie voor alle AppKit-gebaren.

Bron: [Apple Cocoa Event Handling Guide: Handling Trackpad Events](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/EventOverview/HandlingTouchEvents/HandlingTouchEvents.html).

Daarom gebruikt de praktische backend:

- native pixel-scroll voor scroll;
- toetsencombinaties voor Mission Control, App Exposé, bureaublad en Spaces;
- `Command` plus scroll of applicatiespecifieke mapping voor zoom;
- applicatiespecifieke mapping voor rotatie.

Deze acties bootsen het resultaat na, niet noodzakelijk het originele hardwaregebaar.

### 12.4 Echte virtuele HID op macOS

Een echte virtuele HID-device-route bestaat via CoreHID/HIDDriverKit, maar vereist een aparte app of system extension, codesigning, installatie en geschikte entitlements. Apple documenteert een entitlement voor het maken en beheren van virtuele HID-apparaten.

Bronnen:

- [Apple virtual HID entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.hid.virtual.device)
- [Apple HIDDriverKit](https://developer.apple.com/documentation/hiddriverkit)
- [Apple: Installing System Extensions and Drivers](https://developer.apple.com/documentation/systemextensions/installing-system-extensions-and-drivers/)

Dit wordt niet onderdeel van fase 1.

## 13. Windows-backend

### 13.1 Praktische standaardroute

Windows `SendInput` kan synthetiseren:

- relatieve of absolute muisbeweging;
- linker-, rechter- en middelknop;
- horizontaal en verticaal wiel;
- toetsencombinaties voor systeemacties.

`SendInput` is onderworpen aan UIPI en kan alleen input injecteren in processen met een gelijk of lager integrity level.

Bron: [Microsoft SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput).

Windows ondersteunt wielwaarden kleiner dan `WHEEL_DELTA = 120` voor hogere resolutie. Sommige applicaties verwerken gedeeltelijke delta's direct; andere accumuleren ze.

Bron: [Microsoft WM_MOUSEWHEEL](https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-mousewheel).

Daarom houdt onze backend zelf een subdelta-accumulator bij en wordt compatibiliteit getest in browsers, Finder/Explorer, creatieve applicaties en TouchDesigner.

### 13.2 Touch injection is geen trackpad

`InjectTouchInput` simuleert touchscreencontacten op het bureaublad. Dat is directe touchinput en geen indirecte Precision Touchpad-input. Applicaties kunnen daardoor anders reageren en systeemtrackpadinstellingen zijn niet automatisch van toepassing.

Bron: [Microsoft InjectTouchInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-injecttouchinput).

### 13.3 Echte virtuele Precision Touchpad

Een echte Windows-route vereist een HID source driver via het Virtual HID Framework. Dit betekent onder andere KMDF/WDM-code, een HID report descriptor, driverinstallatie en signing.

Bron: [Microsoft Virtual HID Framework](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/virtual-hid-framework--vhf-).

Dit wordt alleen overwogen als later blijkt dat native systeemgebaren een harde producteis zijn en gewone eventinjectie onvoldoende is.

## 14. Analyse van de huidige repository

### 14.1 Huidige datapipeline

```text
webcam
  -> embedded Chromium
  -> MediaPipe-model
  -> volledig JSON-resultaat via WebSocket
  -> TouchDesigner hand_results DAT
  -> Execute DAT per TD-frame
  -> Core Graphics
  -> macOS-cursor
```

### 14.2 Bestaand macOS-experiment

Het niet door Git gevolgde bestand `td_scripts/hand_tracking/macos_gesture_control.py` bevat al:

- Core Graphics via `ctypes`;
- absolute cursorpositionering;
- vaste exponentiële smoothing;
- pinch-click;
- open-palm-pauze;
- een veiligheidsgebied.

Het bestand moet als bestaand gebruikerswerk behouden blijven totdat bewust wordt besloten het te vervangen of migreren.

Tekortkomingen voor trackpadgebruik:

- absolute in plaats van relatieve mapping;
- vaste smoothing zonder sampletimestamp;
- pinchdrempels in beeldcoördinaten zonder handschaling;
- `mouseDown` en `mouseUp` direct achter elkaar, waardoor drag ontbreekt;
- alleen de primaire monitor;
- geen frame-sequence;
- geen gegarandeerde button-release bij handverlies, pauze, projectstop of exception;
- `ENABLED = True` als standaard;
- open palm kan onbedoeld toggelen;
- veiligheidsgebied en spiegeling zijn conceptueel niet eenduidig.

### 14.3 Modelinitialisatie

In `src/main.js` worden momenteel alle vision-modellen bij setup geladen, ook als detectie niet actief is. Dat kost opstarttijd en GPU/geheugenresources. Voor trackpadmodus moet alleen het benodigde handmodel worden geladen of in elk geval als eerste beschikbaar zijn.

### 14.4 Main-thread inference

De actieve modellen worden in één lus achter elkaar uitgevoerd. Google documenteert dat `detectForVideo()` voor Web synchroon draait en de UI-thread blokkeert; een Web Worker is de aanbevolen manier om dit van de hoofdthread te halen.

Eerst moet echter worden gemeten of één Hand Landmarker al binnen het latencybudget blijft. Een worker voegt architectuurcomplexiteit en eventueel kopieerkosten toe en wordt dus op meetresultaat ingevoerd.

### 14.5 Gesture Recognizer is niet de beste kern

`src/handGestures.js` staat standaard aan en vraagt twee handen. Voor de eerste trackpadversie is één Hand Landmarker waarschijnlijk voldoende en goedkoper, omdat alle benodigde trackpadgebaren toch zelf uit landmarks moeten worden afgeleid.

Aanbevolen:

- Hand Landmarker als enige actieve vision task;
- `numHands = 1` voor de kernversie;
- eigen pose- en bewegingsfeatures;
- Gesture Recognizer alleen optioneel voor een vuist/open-palm fallback of demonstraties.

### 14.6 Huidige timing is geen end-to-endmeting

De huidige frontend meet detectie- en tekentijd, maar stuurt geen frame-ID of oorspronkelijke capturetimestamp mee. De berekening `totalInToOutDelay = -3 - ...` in `realtimeCalculator_callback.py` is een geschatte Cache TOP-frameoffset, geen gemeten camera-tot-cursorlatency.

Voor trackpadontwikkeling zijn afzonderlijk nodig:

- capturetijd;
- inference start/einde;
- WebSocket send/receive;
- gesture-state verwerkt;
- OS-event geïnjecteerd;
- eventueel high-speed-cameraresultaat voor echte motion-to-photonmeting.

## 15. Voorgestelde softwarearchitectuur

### 15.1 Onderdelen

```text
Hand Landmarker
    -> compact sample packet
    -> sample validator
    -> hand feature extractor
    -> adaptive filters
    -> gesture state machine
    -> pointer/gesture intents
    -> platform backend
         -> macOS Core Graphics
         -> Windows SendInput
```

### 15.2 Voorgestelde bestanden

De exacte TouchDesigner-componentstructuur wordt tijdens implementatie gecontroleerd, maar de logica hoort ongeveer zo te worden opgesplitst:

```text
td_scripts/hand_tracking/trackpad/
    config.py
    geometry.py
    one_euro_filter.py
    features.py
    state_machine.py
    controller.py
    diagnostics.py
    backends/
        base.py
        macos.py
        windows.py
    tests/
        fixtures/
        test_geometry.py
        test_state_machine.py
        test_safety.py
```

Mogelijke frontendaanpassingen:

```text
src/handDetection.js
src/main.js
src/modelParams.js
```

### 15.3 Platforminterface

De gesturelogica mag geen platformcode bevatten. Een backendinterface bevat conceptueel:

```python
move_relative(dx, dy)
move_absolute(x, y)
button_down(button)
button_up(button)
scroll(dx, dy, phase)
key_chord(keys)
release_all()
screen_layout()
permission_status()
```

### 15.4 Intentlaag

De state-machine produceert semantische intents:

```text
POINTER_DELTA
PRIMARY_DOWN
PRIMARY_UP
SECONDARY_CLICK
SCROLL_BEGIN
SCROLL_UPDATE
SCROLL_END
ZOOM_UPDATE
ROTATE_UPDATE
SYSTEM_ACTION
CANCEL_ALL
```

Daardoor kunnen gestureherkenning en OS-injectie los van elkaar worden getest.

## 16. Veiligheidseisen

Deze eisen gelden vanaf de eerste uitvoerbare versie:

1. Besturing staat standaard uit.
2. Inschakelen vereist een bewuste UI-actie of sneltoets.
3. Er is een vaste fysieke noodstoptoets die niet van handtracking afhankelijk is.
4. `release_all()` draait bij:
   - trackingtimeout;
   - pauze;
   - projectstop;
   - script-exception;
   - backendfout;
   - uitschakelen;
   - apparaat- of displaywijziging.
5. Een hand die pinchtend in beeld komt genereert geen mouse-down.
6. Na trackingherstel is opnieuw arming nodig.
7. Systeemgebaren hebben een cooldown.
8. De huidige toestand is zichtbaar: `OFF`, `ARMING`, `MOVE`, `DRAG`, `SCROLL`, `LOST`.
9. OS-events worden alleen op nieuwe samples of state-transities verstuurd.
10. Alle knoptransities worden gelogd met sequence en timestamp.

## 17. Parameters in TouchDesigner

Voorgestelde parameterpagina `Trackpad`:

### General

- Enable
- Control Mode: Tabletop / Air / Absolute Installation
- Dominant Hand: Auto / Left / Right
- Camera Mirrored
- Show Diagnostics
- Emergency Hotkey

### Pointer

- Motion Source: Palm / Index / Hybrid
- Sensitivity
- Precision Gain
- Fast Gain
- Acceleration
- Deadzone
- Natural Direction X/Y
- Monitor Mode: Active / Primary / All

### Filtering

- Filter Enabled
- Minimum Cutoff
- Beta
- Derivative Cutoff
- Tracking Timeout

### Click

- Primary Method: Index Tap / Pinch / Dwell
- Pinch Calibration
- Pinch Hysteresis
- Tap Bend Threshold
- Tap Maximum Duration
- Drag Enabled
- Secondary Method

### Scroll

- Scroll Enabled
- Natural Scrolling
- Horizontal Scroll
- Scroll Sensitivity
- Scroll Deadzone
- Momentum

### Advanced Gestures

- Zoom Enabled
- Rotate Enabled
- System Swipes Enabled
- Gesture Lock Threshold
- Gesture Cooldown

Alle ruwe algoritmeparameters krijgen veilige defaults, maar gebruikers zien bij voorkeur begrijpelijke presets `Stable`, `Balanced` en `Responsive`.

## 18. Kalibratie

Een korte wizard verzamelt per gebruiker:

1. rustpose;
2. actieve wijsvingerpose;
3. open pinch;
4. gesloten pinch;
5. korte index-taps;
6. langzame beweging;
7. snelle beweging;
8. tweevingerscroll.

Uit deze data worden verdelingen berekend in plaats van één willekeurige universele drempel te gebruiken.

Voor pinch:

```text
enter_threshold < release_threshold
```

De ruimte ertussen is hysterese. Drempels worden gekozen tussen de gemeten open- en gesloten-clusters. De precieze percentages worden pas na echte opnames vastgelegd.

Kalibratie moet kunnen worden opgeslagen per:

- gebruiker;
- camera;
- tabletop/air-modus;
- links/rechtshandigheid;
- resolutie en spiegelinstelling.

## 19. Diagnostiek en logging

Voor iedere sample moeten optioneel worden gelogd:

- sequence;
- capture- en verwerkingstijden;
- handedness en trackingstatus;
- palm scale;
- palmcentrum en indexpositie;
- genormaliseerde pinchafstand;
- vingerbuighoeken;
- ruwe en gefilterde deltas;
- kandidaat- en vergrendelde gesture-state;
- verstuurde OS-intents;
- reden van annulering;
- packet age bij injectie.

De diagnostische overlay toont:

```text
TRACKPAD: ARMED
MODE: TABLETOP
STATE: SCROLL
SAMPLE AGE: 54 ms
HAND: RIGHT / VALID
PINCH: 0.31
FILTERED DX/DY: 2.4 / -0.8
```

Opgenomen JSON-sequenties moeten offline opnieuw afgespeeld kunnen worden. Dit maakt state-machinebugs reproduceerbaar zonder webcam.

## 20. Teststrategie

### 20.1 Unit tests

- landmarkafstand en schaalnormalisatie;
- gewrichtshoeken;
- hoek-wrapping rond `-pi/pi`;
- 1-eurofilter met onregelmatige timestamps;
- deadzone en subpixelaccumulatie;
- alle geldige state-transities;
- hysterese;
- timeout en cancel;
- gegarandeerde release van alle buttons;
- platformeventstructuren zonder echte injectie.

### 20.2 Replay-tests

Fixtures voor:

- stationaire hand;
- normale cursorbeweging;
- korte tap;
- korte pinch;
- drag;
- trackingverlies tijdens drag;
- scroll;
- scroll dat bijna op zoom lijkt;
- veranderend aantal vingers;
- hand komt pinchtend in beeld;
- linker- en rechterhand;
- gespiegeld en niet-gespiegeld beeld.

### 20.3 Integratietests

macOS:

- Finder;
- Safari/Chrome;
- tekstselectie;
- sliders en kleine TouchDesigner-parameters;
- slepen tussen vensters;
- horizontaal en verticaal scrollen;
- meerdere monitoren;
- Accessibility-toestemming geweigerd en verleend.

Windows:

- Explorer;
- Edge/Chrome;
- standaard Windows-instellingen;
- verhoogd versus normaal proces;
- meerdere monitoren en negatieve virtuele coördinaten;
- applicaties die kleine wieldelta's direct of pas na accumulatie verwerken.

### 20.4 Gebruikerstest

Gebruik een ISO 9241-411/Fitts-achtige 2D-doeltest om varianten eerlijk te vergelijken:

- index-tap tegenover pinch;
- palm tegenover index als bewegingsbron;
- tabletop tegenover air;
- verschillende filtering- en gainprofielen.

Meet:

- movement time;
- effectieve targetbreedte;
- throughput in bits per seconde;
- foutpercentage;
- target re-entry;
- foutieve klikken buiten taken;
- fysieke belasting en voorkeur;
- drag-dropfouten;
- scrollovershoot.

### 20.5 Voorlopige engineeringdoelen

Dit zijn startcriteria voor ontwikkeling, geen reeds bewezen prestaties:

- nooit een achtergebleven ingedrukte muisknop;
- release binnen 150 ms na trackingverlies;
- minder dan één foutieve primaire actie per tien minuten rustgebruik;
- stationaire cursorjitter rond maximaal 3 px op 1080p bij normale afstand;
- mediane capture-tot-injectie packet age onder 80 ms;
- 95e percentiel packet age onder 120 ms;
- geen scroll/zoom/rotate-wisseling binnen één vergrendeld gebaar;
- volledige schermoversteek zonder meer dan één clutch bij standaardgevoeligheid;
- meetbare verbetering ten opzichte van de huidige absolute implementatie.

Deze doelen worden aangepast nadat de eerste gelogde baseline beschikbaar is.

## 21. Latencyplan

De huidige `detectTime` is niet genoeg. De latency wordt opgedeeld in:

```text
camera exposure/buffering
    + capture naar browser
    + inference
    + serialisatie
    + WebSocket/DAT-overdracht
    + TD-framewachttijd
    + gestureverwerking
    + OS-injectie
    + displayrefresh
```

Softwaremeting geeft packet age en deelmetingen. Voor werkelijke motion-to-photonlatency is uiteindelijk een high-speed-cameraopname nodig waarin handbeweging en cursorreactie tegelijk zichtbaar zijn.

Optimalisatievolgorde:

1. slechts één handmodel actief;
2. `numHands = 1`;
3. overlays en andere modellen uitschakelen tijdens trackpadgebruik;
4. compacte packets plus sequence/timestamp;
5. ieder sample exact eenmaal verwerken;
6. profielmeting;
7. pas daarna Web Worker of verdere pipelinewijziging.

Ook verschillende input- en displayfrequenties kunnen zichtbare jitter veroorzaken. Dit moet bij 30-fps camera en 60/120-Hz scherm expliciet worden getest.

Bron: [Google Research: Modeling and Reducing Spatial Jitter](https://research.google/pubs/modeling-and-reducing-spatial-jitter-caused-by-asynchronous-input-and-output-rates/).

## 22. Gefaseerd implementatieplan

### Fase 0 — Baseline en bescherming van bestaand werk

Taken:

- huidige Git-status en bestaande wijzigingen vastleggen;
- `macos_gesture_control.py` als gebruikerswerk behouden;
- huidige pointerbeweging, jitter, clickfouten en packet age opnemen;
- minimale replayfixture van actuele `hand_results` vastleggen;
- exacte TouchDesigner-operatorpaden inventariseren.

Klaar wanneer:

- de huidige werking reproduceerbaar is;
- er minstens één opgenomen landmarksessie is;
- bestaande bestanden niet onbedoeld zijn overschreven.

### Fase 1 — Testbare kern zonder OS-besturing

Taken:

- `geometry`, filters, features en state-machine als losse Pythonmodules maken;
- sequence/timestamp aan frontendpackets toevoegen;
- nieuwe samples precies eenmaal verwerken;
- palm scale, vingerhoeken en pinchratio berekenen;
- toestanden en semantische intents loggen;
- unit- en replay-tests toevoegen;
- mock-backend gebruiken, dus nog geen echte cursor bewegen.

Klaar wanneer:

- alle state-transities deterministisch uit replaydata volgen;
- trackingverlies altijd `CANCEL_ALL` oplevert;
- bestaande pinch/open-palm-sequenties geen onverwachte clicks geven.

### Fase 2 — Veilige macOS-pointer

Taken:

- Core Graphics-backend abstraheren;
- relatieve beweging en clutching implementeren;
- deadzone, subpixelaccumulator en snelheidscurve toevoegen;
- meerdere monitoren ondersteunen;
- Accessibility-status detecteren en uitleg tonen;
- fysieke noodstop en standaard `Enable = Off` toevoegen;
- `release_all()` op iedere exit- en foutweg aansluiten.

Klaar wanneer:

- cursor zonder absolute sprongen beweegt;
- noodstop altijd werkt;
- geen knop kan blijven hangen;
- primaire en virtuele-desktopmonitorcoördinaten correct zijn.

### Fase 3 — Klikmethoden en drag

Taken:

- index-tap op basis van gewrichtshoek implementeren;
- genormaliseerde pinch met hysterese implementeren;
- klikmethode als parameter aanbieden;
- pinch-down/drag/pinch-up correct modelleren;
- cursorverschuiving op pinchbegin voorkomen;
- hand komt pinchtend in beeld als negatieve test toevoegen;
- korte A/B-Fitts-test uitvoeren.

Klaar wanneer:

- tap en pinch objectief vergeleken zijn;
- drag tekst en bestanden betrouwbaar kan verplaatsen;
- trackingverlies tijdens drag onmiddellijk en veilig loslaat.

### Fase 4 — Scroll

Taken:

- tweevingeractivatie en stabiele finger-count evidence toevoegen;
- verticale en horizontale translatie herkennen;
- macOS pixel-scroll met begin/update/einde implementeren;
- natural-scrollingparameter toevoegen;
- scrollcursor bevriezen of gecontroleerd ontkoppelen;
- momentum eerst uit, daarna optioneel en meetbaar toevoegen.

Klaar wanneer:

- lange pagina's langzaam en snel controleerbaar scrollen;
- scrollen geen cursorbeweging of clicks veroorzaakt;
- gestureinde ook bij trackingverlies correct wordt verstuurd.

### Fase 5 — Kalibratie en TouchDesigner-UX

Taken:

- Trackpad-parameterpagina bouwen;
- tabletop/air-presets maken;
- kalibratiewizard en opslag implementeren;
- statusoverlay en diagnostische CHOP/DAT-output toevoegen;
- veilige defaults vastleggen;
- gebruikersdocumentatie schrijven.

Klaar wanneer:

- een nieuwe gebruiker zonder codewijzigingen kan instellen;
- alle kritieke toestanden zichtbaar zijn;
- een foutmelding duidelijk maakt waarom OS-besturing niet werkt.

### Fase 6 — Windows-backend

Taken:

- `SendInput`-structuren en platformdetectie implementeren;
- beweging, buttons, verticale en horizontale wheel-events toevoegen;
- wieldelta-accumulatie testen;
- UIPI-beperking detecteerbaar/documenteerbaar maken;
- multi-monitorcoördinaten ondersteunen;
- dezelfde safety- en replaytests hergebruiken.

Klaar wanneer:

- dezelfde intents op macOS en Windows semantisch gelijk werken;
- normale desktopapps betrouwbaar bediend worden;
- falende injectie niet stil wordt genegeerd.

### Fase 7 — Geavanceerde gebaren

Taken:

- kandidaat- en locklogica voor zoom/rotate toevoegen;
- applicatiecompatibiliteit per OS documenteren;
- systeemacties via configureerbare sneltoetsen implementeren;
- drie- en viervingerherkenning alleen inschakelen na voldoende bewijs;
- conflictscenario's en cooldowns testen.

Klaar wanneer:

- scroll nooit halverwege zoom wordt en omgekeerd;
- ieder systeemgebaar maximaal één actie per uitvoering geeft;
- niet-ondersteunde applicaties veilig niets doen of een fallback gebruiken.

### Fase 8 — Optimalisatie en evaluatie

Taken:

- volledige latencyketen profileren;
- Hand Landmarker main-thread tegenover worker vergelijken;
- 30 tegenover 60 fps testen waar de camera dat ondersteunt;
- CPU/GPU-gebruik en frame drops meten;
- tabletop en air met meerdere gebruikers vergelijken;
- defaults op basis van meetdata aanpassen.

Klaar wanneer:

- engineeringdoelen gemeten zijn;
- resterende beperkingen expliciet zijn gedocumenteerd;
- de standaardmodus voor langdurig gebruik aantoonbaar de beste van de geteste opties is.

## 23. Beslismomenten

Na fase 3:

- wordt index-tap of pinch de standaardklik;
- wordt palm, index of hybrid de standaardbewegingsbron;
- worden tabletop en air afzonderlijk getuned.

Na fase 4:

- wordt momentum standaard aan of uit;
- wordt horizontaal scrollen standaard ingeschakeld;
- wordt rechterklik P1 of doorgeschoven.

Na fase 7:

- wordt bepaald welke geavanceerde gebaren productwaardig zijn;
- wordt beoordeeld of een virtuele HID-driver ooit gerechtvaardigd is.

Een HID-route is alleen gerechtvaardigd als:

1. gewone eventinjectie een bewezen harde eis niet kan vervullen;
2. driverinstallatie en signing acceptabel zijn;
3. macOS-entitlements beschikbaar zijn;
4. het voordeel groter is dan onderhouds- en beveiligingskosten.

## 24. Belangrijkste risico's en maatregelen

| Risico | Gevolg | Maatregel |
|---|---|---|
| Monoculaire dieptefout | Onstabiele pinch/zoom | 2D + palmschaal, kalibratie, geen drukclaim |
| Vingerocclusie | Trackingverlies tijdens pinch | palmanker, hysterese, timeout en cancel |
| Mid-air vermoeidheid | Kort bruikbaar | tabletop standaard, kleine bewegingen, clutch |
| Midas touch | Onbedoelde acties | arming, dwell voor toggles, cooldown |
| Vaste smoothing | Jitter of veel lag | timestamps en 1-eurofilter |
| Dubbele samples | Verkeerde snelheid/state | sequence exact eenmaal verwerken |
| Hand verdwijnt tijdens drag | Knop blijft hangen | centrale `release_all()` |
| Scroll/zoomconflict | Chaotische invoer | kandidaatfase en gesture lock |
| Verschillende apps | Inconsistent zoom/scroll | compatibiliteitstests en fallbacks |
| Meerdere monitoren | Verkeerde cursorpositie | volledige virtuele desktopgeometrie |
| Andere actieve modellen | Hogere latency | trackpadprestatieprofiel met één model |
| OS-permissies | Geen inputinjectie | preflightcheck en duidelijke UI |

## 25. Bronnenoverzicht

Platform en trackpadgedrag:

- [Apple Multi-Touch gestures](https://support.apple.com/en-ie/102482)
- [Apple Handling Trackpad Events](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/EventOverview/HandlingTouchEvents/HandlingTouchEvents.html)
- [Apple CGEvent](https://developer.apple.com/documentation/coregraphics/cgevent)
- [Apple CGScrollEventUnit](https://developer.apple.com/documentation/coregraphics/cgscrolleventunit)
- [Apple Accessibility permission](https://support.apple.com/guide/mac-help/allow-accessibility-apps-to-access-your-mac-mh43185/26/mac/26)
- [Apple virtual HID entitlement](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.hid.virtual.device)
- [Microsoft Windows touchpad gestures](https://support.microsoft.com/en-US/Windows/Hardware/Input-Devices/touch-gestures-for-windows)
- [Microsoft Precision Touchpad Collection](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/touchpad-windows-precision-touchpad-collection)
- [Microsoft SendInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput)
- [Microsoft InjectTouchInput](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-injecttouchinput)
- [Microsoft Virtual HID Framework](https://learn.microsoft.com/en-us/windows-hardware/drivers/hid/virtual-hid-framework--vhf-)
- [libinput touchpad gestures](https://wayland.freedesktop.org/libinput/doc/1.30.1/gestures.html)

MediaPipe en filtering:

- [MediaPipe Hand Landmarker voor Web](https://developers.google.com/edge/mediapipe/solutions/vision/hand_landmarker/web_js)
- [MediaPipe Gesture Recognizer voor Web](https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer/web_js)
- [MediaPipe Hands paper](https://arxiv.org/abs/2006.10214)
- [1€ Filter](https://gery.casiez.net/1euro/)
- [Modeling and Reducing Spatial Jitter](https://research.google/pubs/modeling-and-reducing-spatial-jitter-caused-by-asynchronous-input-and-output-rates/)

Interactieonderzoek:

- [SurfaceXR](https://research.google/pubs/surfacexr-fusing-smartwatch-imus-and-ego-centric-hand-pose-for-seamless-surface-interactions/)
- [Push, Tap, Dwell, and Pinch](https://www.yorku.ca/mack/iss2022.html)
- [Midair Gestural Techniques for Translation Tasks](https://onlinelibrary.wiley.com/doi/10.1155/2022/9362916)
- [Apple HIG: Gestures](https://developer.apple.com/design/human-interface-guidelines/gestures/)
- [Apple HIG: Augmented Reality](https://developer.apple.com/design/human-interface-guidelines/augmented-reality)

## 26. Eerstvolgende concrete stap

Begin met fase 0 en fase 1, zonder direct de systeemcursor opnieuw te besturen. Leg eerst echte landmarksequenties vast, voeg sequence/timestamps toe en bouw de state-machine met een mock-backend. Daarna kan de macOS-backend veilig worden aangesloten. Deze volgorde voorkomt dat foutieve herkenning tijdens ontwikkeling ongecontroleerde klikken of een vastgehouden muisknop veroorzaakt.
