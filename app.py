#!/usr/bin/env python3
"""
Port Scanner Web App
Webbapp för att scanna portar via en modern webbsida
"""
# Importera nödvändiga bibliotek
from flask import Flask, render_template, request, jsonify  # Flask för webbserver
import threading  # För att köra skanningar i bakgrunden
import json  # För att hantera JSON-data
from datetime import datetime  # För tidsstämplar
import sys  # För att hantera programmet
import os  # För filsökvägar

# Lägg till aktuell mapp i path för att importera client
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Försök importera vår scanner-klass
try:
    from client import NetworkScanner  # Hämta NetworkScanner från client.py
except ImportError as e:
    print(f"FEL vid import av client: {e}")
    NetworkScanner = None

# Skapa Flask-appen
app = Flask(__name__, template_folder='templates', static_folder='static')

# Spara alla aktiva skanningar här
scan_sessions = {}

def perform_scan(session_id, host, start_port, end_port, timeout):
    """Kör skanningen i en separat tråd"""
    try:
        # Kolla att NetworkScanner finns
        if NetworkScanner is None:
            raise RuntimeError("NetworkScanner kunde inte importeras")
        
        # Räkna totalt antal portar att skanna
        total_ports = end_port - start_port + 1
        
        # Spara info om skanningen
        scan_sessions[session_id] = {
            'status': 'running',  # Skanningen pågår
            'results': [],  # Lista för öppna portar
            'host': host,  # Vilken adress vi scannar
            'start_port': start_port,  # Första porten
            'end_port': end_port,  # Sista porten
            'total_ports': total_ports,  # Totalt antal portar
            'scanned_ports': 0  # Antal skannade portar
        }
        
        # Lista för att spara resultat
        formatted_results = []
        scanner = NetworkScanner(timeout=timeout)  # Skapa en scanner
        
        # Gå igenom varje port
        for port in range(start_port, end_port + 1):
            status, info = scanner.scan_single_port(host, port, timeout)  # Scanna porten
            
            # Uppdatera hur många portar vi scannat
            scan_sessions[session_id]['scanned_ports'] = port - start_port + 1
            
            # Om porten är öppen, spara resultatet
            if status == "ÖPPEN":
                result = {
                    'port': port,  # Portnummer
                    'service': info,  # Vilken tjänst
                    'status': 'ÖPPEN'  # Status
                }
                formatted_results.append(result)  # Lägg till i listan
                # Uppdatera session med nya resultat
                scan_sessions[session_id]['results'] = formatted_results
        
        # När vi är klara, markera som färdig
        scan_sessions[session_id] = {
            'status': 'completed',  # Skanningen är klar
            'results': formatted_results,  # Alla öppna portar
            'host': host,  # Målvärd
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')  # När vi blev klara
        }
    except Exception as e:
        # Om något gick fel, spara felmeddelandet
        scan_sessions[session_id] = {
            'status': 'error',  # Det blev fel
            'error': str(e)  # Felmeddelandet
        }

@app.route('/')
def index():
    """Startsida - visar webbsidan"""
    print("✅ Index route called!")
    return render_template('index.html')  # Visa index.html från templates-mappen

@app.route('/scan', methods=['POST'])
def scan():
    """API endpoint - startar en ny port-skanning"""
    try:
        # Hämta data från användarens förfrågan
        data = request.json
        host = data.get('host', '').strip()  # Målvärd (t.ex. scanme.nmap.org)
        start_port = int(data.get('start_port', 20))  # Första porten att scanna
        end_port = int(data.get('end_port', 100))  # Sista porten att scanna
        timeout = float(data.get('timeout', 1.0))  # Hur länge vi väntar per port
        
        # Kontrollera att värdena är OK
        if not host:
            return jsonify({'success': False, 'error': 'Målvärd kan inte vara tom'}), 400
        
        if start_port < 1 or end_port > 65535 or start_port > end_port:
            return jsonify({'success': False, 'error': 'Ogiltiga portnummer (1-65535)'}), 400
        
        if timeout < 0.1 or timeout > 10:
            return jsonify({'success': False, 'error': 'Timeout måste vara mellan 0.1 och 10 sekunder'}), 400
        
        # Skapa ett unikt ID för denna skanning
        import uuid
        session_id = str(uuid.uuid4())
        
        # Markera skanningen som igång
        scan_sessions[session_id] = {
            'status': 'running',  # Pågår
            'host': host,  # Vilken adress
            'progress': 0  # 0% klar
        }
        
        # Starta skanningen i bakgrunden (så webbsidan inte fryser)
        thread = threading.Thread(
            target=perform_scan,  # Funktionen som kör skanningen
            args=(session_id, host, start_port, end_port, timeout),  # Parametrar
            daemon=True  # Tråden stängs när programmet avslutas
        )
        thread.start()  # Starta tråden
        
        # Svara till användaren
        return jsonify({
            'success': True,  # Det gick bra
            'session_id': session_id,  # ID för att följa skanningen
            'message': f'Skanning av {host} startad...'  # Meddelande
        })
    
    except ValueError as e:
        # Om portnummer eller timeout är felaktiga
        return jsonify({'success': False, 'error': f'Ogiltiga värden: {str(e)}'}), 400
    except Exception as e:
        # Om något annat gick fel
        return jsonify({'success': False, 'error': f'Fel: {str(e)}'}), 500

@app.route('/status/<session_id>')
def get_status(session_id):
    """Kollar hur långt en skanning har kommit"""
    # Om skanningen inte finns
    if session_id not in scan_sessions:
        return jsonify({'status': 'not_found', 'results': []}), 200
    
    # Returnera skanningens status
    session = scan_sessions[session_id]
    return jsonify(session), 200

@app.route('/health')
def health():
    """Kollar att servern fungerar"""
    return jsonify({'status': 'OK', 'message': 'Port Scanner Web App är igång'})

@app.errorhandler(404)
def not_found(error):
    """Hanterar 404-fel (sidan finns inte)"""
    return jsonify({'error': 'Sidan hittades inte'}), 404

@app.errorhandler(500)
def server_error(error):
    """Hanterar 500-fel (serverfel)"""
    return jsonify({'error': 'Serverfel'}), 500

if __name__ == '__main__':
    # Visa välkomstmeddelande
    print("\n" + "="*50)
    print("PORT SCANNER WEBBAPP - FLASK")
    print("="*50)
    print("\n🌐 Öppna webbläsaren på: http://0.0.0.0:5000\n")
    print("Tryck Ctrl+C för att avsluta.\n")
    
    # Starta Flask-servern
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)
