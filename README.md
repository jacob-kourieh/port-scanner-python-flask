# 🔍 Port Scanner Web App

En modern och användarvänlig webbapplikation för att scanna öppna portar på målservrar. Byggd med Flask och JavaScript för en smidig och responsiv användarupplevelse.

![Demo](assets/images/demo.gif)

## 📋 Beskrivning

Port Scanner Web App är ett kraftfullt verktyg för nätverksadministratörer och säkerhetsanalytiker som vill undersöka vilka portar som är öppna på en server. Applikationen erbjuder realtidsuppdateringar under skanningen och presenterar resultaten i en tydlig och överskådlig tabell.

### ✨ Funktioner

- 🌐 **Webbaserat gränssnitt** - Ingen installation krävs, kör direkt i webbläsaren
- ⚡ **Realtidsuppdateringar** - Se resultaten direkt när öppna portar hittas
- 📊 **Progress-tracking** - Visuell progress-bar och räknare
- 🔍 **Tjänsteidentifiering** - Identifierar automatiskt tjänster som körs på öppna portar
- ⏱️ **Konfigurerbar timeout** - Anpassa skanningshastighet efter behov
- 📱 **Responsiv design** - Fungerar på desktop, tablet och mobil
- 🎨 **Modern UI** - Ren och professionell design med glassmorphism-effekter

## 🛠️ Teknologier

### Backend

- **Python 3** - Programmeringsspråk
- **Flask** - Webbramverk för API och routing
- **Socket** - För port-skanning och nätverkskommunikation
- **Threading** - För bakgrundsskanningar utan att blockera webbservern

### Frontend

- **HTML5** - Struktur
- **CSS3** - Styling med moderna effekter (glassmorphism, gradients)
- **JavaScript (ES6+)** - Dynamisk funktionalitet och AJAX-kommunikation

## 📦 Installation

### Förutsättningar

- Python 3.11 eller senare
- pip (Python package manager)

### Steg 1: Klona projektet

```bash
git clone https://github.com/jacob-kourieh/port-scanner-python-flask.git
cd port-scanner-python-flask
```

### Steg 2: Installera dependencies

```bash
py -m pip install -r requirements.txt
```

### Steg 3: Starta applikationen

```bash
py app.py
```

Applikationen startar nu på `http://localhost:5000`

## 🚀 Användning

1. **Öppna webbläsaren** och navigera till `http://localhost:5000`

2. **Fyll i formuläret:**

   - **Målvärd:** Ange IP-adress eller domännamn (t.ex. `scanme.nmap.org`)
   - **Startport:** Första porten att scanna (standard: 20)
   - **Slutport:** Sista porten att scanna (standard: 100)
   - **Timeout:** Hur länge varje port ska väntas på i sekunder (standard: 1.0)

3. **Klicka på "Scanna"** för att starta skanningen

4. **Följ progress** i realtid:

   - Progress-baren visar hur många portar som scannats
   - Räknaren visar antalet öppna portar som hittats
   - Statustext visar aktuell port som scannas

5. **Se resultaten** i tabellen:
   - Port-nummer
   - Status (ÖPPEN)
   - Tjänst (identifierad service)

## 📁 Projektstruktur

```
port-scanner-python-flask/
├── app.py                 # Flask-applikation och API endpoints
├── client.py              # NetworkScanner-klass för port-skanning
├── requirements.txt       # Python dependencies
├── templates/
│   └── index.html        # HTML-struktur för webbsidan
├── static/
│   ├── style.css         # CSS styling och animationer
│   └── script.js         # JavaScript för frontend-logik
└── assets/
    └── images/
        └── demo.gif      # Demo-animation
```

## 🔧 Hur det fungerar

### Backend (Flask)

1. **`/scan` endpoint** tar emot skanningsförfrågan från användaren
2. Skapar ett unikt **session-ID** för varje skanning
3. Startar skanningen i en **bakgrundstråd** för att inte blockera servern
4. **NetworkScanner** från `client.py` utför själva port-skanningen
5. Resultaten sparas i `scan_sessions` dictionary

### Frontend (JavaScript)

1. Användaren fyller i formuläret och klickar "Scanna"
2. **AJAX POST-request** skickas till `/scan` endpoint
3. **Polling** startar - kollar `/status/<session_id>` varje sekund
4. **Progress-bar** och **räknare** uppdateras i realtid
5. När skanningen är klar visas alla resultat i en tabell

### Port-skanning (client.py)

1. Använder Python's `socket` bibliotek
2. Försöker ansluta till varje port med `connect_ex()`
3. Om anslutning lyckas (kod 0) är porten öppen
4. Identifierar tjänster genom att läsa **banners** och känna igen vanliga portar

## ⚙️ Konfiguration

### Ändra standard-inställningar

I `templates/index.html` kan du ändra standardvärden:

```html
<input type="text" value="scanme.nmap.org" />
<!-- Standard målvärd -->
<input type="number" value="20" />
<!-- Standard startport -->
<input type="number" value="100" />
<!-- Standard slutport -->
<input type="number" value="1.0" step="0.1" />
<!-- Standard timeout -->
```

### Ändra serverport

I `app.py`, sista raden:

```python
app.run(debug=False, host='0.0.0.0', port=5000)  # Ändra port här
```

## 🎨 Anpassning

### Färger och design

Redigera `static/style.css` för att ändra:

- Färgschema (se CSS-variabler i `:root`)
- Gradient-färger
- Animationer
- Typografi

### Funktionalitet

- **`app.py`** - Backend logik och API
- **`script.js`** - Frontend funktionalitet
- **`client.py`** - Skanningslogik

## 📝 Exempelanvändning

### Scanna vanliga portar

```
Målvärd: scanme.nmap.org
Startport: 1
Slutport: 1000
Timeout: 1.0
```

### Snabb skanning av webbportar

```
Målvärd: example.com
Startport: 80
Slutport: 443
Timeout: 0.5
```

### Omfattande skanning

```
Målvärd: 192.168.1.1
Startport: 1
Slutport: 65535
Timeout: 0.3
```

## ⚠️ Viktigt att veta

- **Skanna endast servrar du har tillåtelse att scanna**
- Omfattande skanningar kan ta lång tid (t.ex. alla 65535 portar)
- Vissa brandväggar kan blockera eller sakta ner skanningar
- Använd kortare timeout för snabbare skanningar (men kan missa portar)
- Detta är en utvecklingsserver - använd inte i produktion utan WSGI-server

## 🐛 Felsökning

### Flask startar inte

- Kontrollera att alla dependencies är installerade: `py -m pip install -r requirements.txt`
- Kontrollera att port 5000 inte används av annat program

### Skanningen hittar inga portar

- Kontrollera att målvärden är korrekt och nåbar
- Testa med `scanme.nmap.org` som är gjord för testning
- Öka timeout-värdet om nätverket är långsamt

### Skanningen tar för lång tid

- Minska port-intervallet
- Minska timeout-värdet (men kan missa portar)
- Vissa värdar kan ha långsam responstid

## 📚 Lärdomar från projektet

Detta projekt demonstrerar:

- **Full-stack utveckling** med Python backend och JavaScript frontend
- **Asynkron programmering** med threading och AJAX polling
- **REST API design** med Flask
- **Nätverksprogrammering** med socket-biblioteket
- **Modern webbutveckling** med responsiv design
- **Realtidsuppdateringar** utan websockets

---

## 👤 Författare

**Jacob Kourieh**  
Nätverkstekniker - Jensen YH  
November 2025

---

_Skapad som skolprojekt på Jensen Yrkeshögskola_
