// Variabler som sparar info om skanningen
let totalPorts = 0;  // Totalt antal portar att scanna
let currentPollInterval = null;  // Timer för att kolla skanningsstatus

// När sidan laddats klart
document.addEventListener('DOMContentLoaded', function () {
    // Hämta alla knappar och formulär
    const scanForm = document.getElementById('scanForm');
    const backButton = document.getElementById('backButton');
    const errorButton = document.getElementById('errorButton');

    // När formuläret skickas, kör handleScan
    scanForm.addEventListener('submit', handleScan);

    // När tillbaka-knapparna klickas, gå tillbaka
    backButton.addEventListener('click', goBack);
    errorButton.addEventListener('click', goBack);

    // Hantera Enter-tangenten i input-fält
    document.querySelectorAll('.input').forEach(input => {
        input.addEventListener('keypress', function (e) {
            if (e.key === 'Enter' && this.tagName === 'INPUT' && this.type !== 'number') {
                scanForm.dispatchEvent(new Event('submit'));  // Skicka formuläret
            }
        });
    });
});

/**
 * Startar en skanning när användaren klickar på Scanna
 */
async function handleScan(e) {
    e.preventDefault();  // Stoppa formuläret från att ladda om sidan

    // Hämta användarens inmatning
    const host = document.getElementById('hostInput').value.trim();  // Målvärd
    const startPort = parseInt(document.getElementById('startPort').value);  // Första porten
    const endPort = parseInt(document.getElementById('endPort').value);  // Sista porten
    const timeout = parseFloat(document.getElementById('timeoutInput').value);  // Timeout

    // Räkna ut hur många portar som ska scannas
    totalPorts = endPort - startPort + 1;

    // Kontrollera att värdena är OK
    if (!host) {
        showError('Vänligen ange en målvärd');
        return;
    }

    if (startPort > endPort) {
        showError('Startporten kan inte vara större än slutporten');
        return;
    }

    // Stäng av knappen så man inte kan klicka igen
    const scanButton = document.getElementById('scanButton');
    scanButton.disabled = true;

    try {
        // Skicka förfrågan till servern för att starta skanningen
        const response = await fetch('/scan', {
            method: 'POST',  // POST-metod
            headers: {
                'Content-Type': 'application/json',  // Vi skickar JSON
            },
            body: JSON.stringify({  // Konvertera data till JSON
                host: host,
                start_port: startPort,
                end_port: endPort,
                timeout: timeout
            })
        });

        const data = await response.json();  // Läs svaret från servern

        // Om det blev fel
        if (!data.success) {
            showError(data.error || 'Ett fel uppstod vid skanning');
            scanButton.disabled = false;
            return;
        }

        // Visa resultat-sektionen
        showResults();

        // Börja kolla status på skanningen
        pollStatus(data.session_id);

    } catch (error) {
        // Om något gick fel med förfrågan
        showError(`Fel: ${error.message}`);
        scanButton.disabled = false;
    }
}

/**
 * Kollar status på skanningen varje sekund
 */
async function pollStatus(sessionId) {
    const maxAttempts = 300;  // Max 5 minuter
    let attempts = 0;  // Räknare för försök
    let lastResultCount = 0;  // Senaste antalet öppna portar

    // Kör en timer som kollar varje sekund
    currentPollInterval = setInterval(async () => {
        attempts++;  // Räkna upp försök

        // Om det tagit för lång tid, avbryt
        if (attempts > maxAttempts) {
            clearInterval(currentPollInterval);
            currentPollInterval = null;
            showError('Skanning tok för lång tid');
            return;
        }

        try {
            // Fråga servern hur långt skanningen kommit
            const response = await fetch(`/status/${sessionId}`);
            const data = await response.json();

            // Om skanningen är klar
            if (data.status === 'completed') {
                clearInterval(currentPollInterval);  // Stoppa timern
                currentPollInterval = null;
                // Uppdatera slutresultatet
                const finalCount = data.results ? data.results.length : 0;
                document.getElementById('counterValue').textContent = finalCount;
                updateProgressBar(data.total_ports || totalPorts);
                displayResults(data);  // Visa alla resultat
            }
            // Om det blev fel
            else if (data.status === 'error') {
                clearInterval(currentPollInterval);
                currentPollInterval = null;
                showError(data.error || 'Ett fel uppstod vid skanning');
            }
            // Om skanningen fortfarande pågår
            else if (data.status === 'running') {
                const currentCount = data.results ? data.results.length : 0;  // Antal öppna portar
                const scannedPorts = data.scanned_ports || 0;  // Antal skannade portar

                // Uppdatera räknaren om nya portar hittats
                if (currentCount !== lastResultCount) {
                    document.getElementById('counterValue').textContent = currentCount;
                    lastResultCount = currentCount;
                }

                // Uppdatera progress-baren
                updateProgressBar(scannedPorts);

                // Uppdatera texten
                updateLoadingText(`Skannar: ${data.host}... (Port ${scannedPorts}/${data.total_ports || totalPorts})`);
            }
            // Om skanningen inte hittades
            else if (data.status === 'not_found') {
                clearInterval(currentPollInterval);
                currentPollInterval = null;
                showError('Skanningen hittades inte');
            }

        } catch (error) {
            console.log('Polling error:', error);
        }
    }, 1000);  // Kör varje sekund
}

/**
 * Visar alla resultat i en tabell
 */
function displayResults(data) {
    // Hämta alla element
    const resultsBody = document.getElementById('resultsBody');
    const resultsTable = document.getElementById('resultsTable');
    const noResults = document.getElementById('noResults');
    const resultsSummary = document.getElementById('resultsSummary');
    const loadingState = document.getElementById('loadingState');

    // Dölj laddningsrutan
    loadingState.style.display = 'none';

    // Töm gamla resultat
    resultsBody.innerHTML = '';

    // Om inga öppna portar hittades
    if (!data.results || data.results.length === 0) {
        noResults.style.display = 'block';  // Visa "Inga öppna portar"
        resultsTable.style.display = 'none';  // Dölj tabellen
    } else {
        // Om vi hittade öppna portar
        noResults.style.display = 'none';
        resultsTable.style.display = 'table';  // Visa tabellen

        // Lägg till varje resultat i tabellen
        data.results.forEach(result => {
            const row = document.createElement('tr');  // Skapa en ny rad
            row.innerHTML = `
                <td><span class="port-number">${result.port}</span></td>
                <td><span class="status-open">✓ ${result.status}</span></td>
                <td><span class="service-name">${result.service}</span></td>
            `;
            resultsBody.appendChild(row);  // Lägg till raden i tabellen
        });
    }

    // Visa sammanfattningen
    if (resultsSummary) {
        resultsSummary.style.display = 'grid';
        document.getElementById('summaryHost').textContent = data.host;  // Målvärd
        document.getElementById('summaryCount').textContent = data.results ? data.results.length : 0;  // Antal portar
        document.getElementById('summaryTime').textContent = data.timestamp;  // Tidsstämpel
    }

    // Aktivera Scanna-knappen igen
    document.getElementById('scanButton').disabled = false;
}

/**
 * Uppdaterar progress-baren när fler portar scannas
 */
function updateProgressBar(scannedPorts) {
    const progressFill = document.getElementById('progressFill');

    if (progressFill && totalPorts > 0) {
        // Räkna ut procent (börjar på 10%, går till 100%)
        const percentage = Math.min(10 + (scannedPorts / totalPorts) * 90, 100);
        progressFill.style.width = percentage + '%';  // Uppdatera bredden
    }
}

/**
 * Uppdaterar texten under laddningsrutan
 */
function updateLoadingText(text) {
    const statusText = document.getElementById('statusText');
    if (statusText) {
        statusText.textContent = text;  // Byt text
    }
}

/**
 * Visar resultat-sektionen och döljer formuläret
 */
function showResults() {
    const scanSection = document.getElementById('scanSection');
    const resultsSection = document.getElementById('resultsSection');
    const errorSection = document.getElementById('errorSection');
    const loadingState = document.getElementById('loadingState');

    // Dölj formuläret, visa resultat
    scanSection.style.display = 'none';
    resultsSection.style.display = 'block';
    errorSection.style.display = 'none';

    // Visa laddningsrutan
    loadingState.style.display = 'flex';

    // Återställ räknaren och progress-baren
    document.getElementById('counterValue').textContent = '0';
    document.getElementById('progressFill').style.width = '0%';

    // Scrolla ner till resultat-sektionen
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Visar felmeddelande
 */
function showError(message) {
    const scanSection = document.getElementById('scanSection');
    const resultsSection = document.getElementById('resultsSection');
    const errorSection = document.getElementById('errorSection');
    const errorMessage = document.getElementById('errorMessage');

    // Dölj allt annat, visa fel-sektionen
    scanSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'block';
    errorMessage.textContent = message;  // Visa felmeddelandet

    // Scrolla till fel-sektionen
    errorSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Går tillbaka till startsidan och återställer allt
 */
function goBack() {
    // Stoppa status-kontrollen
    if (currentPollInterval !== null) {
        clearInterval(currentPollInterval);  // Stäng av timern
        currentPollInterval = null;
        console.log('✅ Polling stoppat');
    }

    // Hämta alla sektioner
    const scanSection = document.getElementById('scanSection');
    const resultsSection = document.getElementById('resultsSection');
    const errorSection = document.getElementById('errorSection');
    const loadingState = document.getElementById('loadingState');

    // Visa formuläret, dölj allt annat
    scanSection.style.display = 'block';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';

    // Rensa formuläret
    const scanForm = document.getElementById('scanForm');
    scanForm.reset();

    // Nollställ alla variabler
    totalPorts = 0;

    // Töm resultat-tabellen
    document.getElementById('resultsBody').innerHTML = '';
    document.getElementById('resultsTable').style.display = 'none';
    document.getElementById('noResults').style.display = 'none';
    document.getElementById('resultsSummary').style.display = 'none';

    // Återställ laddningsrutan
    loadingState.style.display = 'none';
    document.getElementById('progressFill').style.width = '0%';
    document.getElementById('counterValue').textContent = '0';
    document.getElementById('statusText').textContent = 'Skannar portar...';

    // Aktivera Scanna-knappen igen
    document.getElementById('scanButton').disabled = false;

    // Scrolla till toppen
    scanSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

}