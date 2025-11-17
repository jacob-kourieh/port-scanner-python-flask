#!/usr/bin/env python3
"""
Network Scanner Project
En enkel nätverksskanner som kan skanna portar på en dator eller flera datorer.
"""
import socket  # För att prata med andra datorer över nätet
import sys  # För att hantera programmet
import time  # För att mäta tid
import threading  # För att göra flera saker samtidigt
import argparse  # För att läsa kommandon
from datetime import datetime  # För datum och tid
from colorama import init, Fore, Style  # För färgad text

class NetworkScanner:  # Vår huvudklass för skannern
    def __init__(self, timeout=1.0):  # Startar när vi skapar en ny skanner
        init()  # Initialisera colorama
        self.version, self.results, self.scan_start_time = "1.0", [], None  # Sparar version, resultat och starttid
        self.timeout = timeout
        
    def print_header(self):  # Visar programmets titel
        print(f"Nätverksskanner v{self.version}\n" + "=" * 20)  # Skriver ut titel med streck
    
    def scan_single_port(self, host, port, timeout=1.0):  # Testar en port
        """Steg 1: Kollar om en port är öppen"""
        try:  # Försök göra detta
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # Skapa kontakt
            s.settimeout(timeout)  # Sätt tidsgräns
            result = s.connect_ex((host, port))  # Försök ansluta
            s.close()  # Stäng kontakten
            
            if result == 0:  # Om det gick bra
                service = self.identify_service(host, port, timeout)  # Kolla vad som körs
                return "ÖPPEN", service  # Säg att den är öppen
            else:  # Om det inte gick
                return "STÄNGD", f"Connection refused (kod {result})"  # Säg att den är stängd
        except socket.timeout: return "TIMEOUT", "Värd svarar inte"  # Om det tog för lång tid
        except socket.gaierror: return "DNS_ERROR", "Ogiltigt värdnamn/IP-adress"  # Om adressen är fel
        except Exception as e: return "ERROR", f"Nätverket är onåbart: {str(e)[:30]}"  # Om något annat gick fel
    
    def identify_service(self, host, port, timeout=2.0):  # Kollar vad som körs på porten
        """Steg 3: Tar reda på vilken tjänst som körs"""
        services = {21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",  # Lista över kända tjänster
                   80: "HTTP", 110: "POP3", 143: "IMAP", 443: "HTTPS", 993: "IMAPS", 995: "POP3S", 8080: "HTTP-Alt"}
        base_service = services.get(port, "Unknown")  # Kolla vilken tjänst det borde vara
        
        try:  # Försök hämta mer info
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # Skapa ny kontakt
            s.settimeout(timeout); s.connect((host, port))  # Anslut med tidsgräns
            
            # Skicka olika meddelanden beroende på tjänst
            if port == 80: s.send(b"GET / HTTP/1.1\r\nHost: " + host.encode() + b"\r\n\r\n")  # Fråga webbserver
            elif port == 22: s.send(b"\r\n")  # SSH svarar automatiskt
            elif port == 25: s.send(b"EHLO scanner\r\n")  # Säg hej till mailserver
            
            data = s.recv(512); s.close()  # Ta emot svar och stäng
            
            if data:  # Om vi fick svar
                banner = data.decode('utf-8', errors='ignore').strip()[:50]  # Gör om till text
                banner = banner.replace('\r', ' ').replace('\n', ' ')  # Ta bort radbrytningar
                
                if 'SSH' in banner: return f"SSH ({banner[:30]})"  # SSH hittad
                elif 'HTTP' in banner or 'Server:' in banner: return f"HTTP ({banner[:30]})"  # HTTP hittad
                elif 'FTP' in banner: return f"FTP ({banner[:30]})"  # FTP hittad
                elif banner: return f"{base_service} ({banner[:30]})"  # Annan tjänst med info
            return base_service  # Bara grundnamnet
        except: return base_service  # Om något gick fel
    
    def create_progress_bar(self, current, total, bar_length=10):  # Gör en progress-stapel
        """Steg 4: Visar hur långt vi kommit [████████░░] 80%"""
        if total == 0: return "[" + "░" * bar_length + "] 0%"  # Om inga portar
        progress = current / total  # Räkna ut procent
        filled_length = int(bar_length * progress)  # Hur många fyllda rutor
        bar = "█" * filled_length + "░" * (bar_length - filled_length)  # Gör stapeln
        percentage = int(progress * 100)  # Gör om till procent
        return f"[{bar}] {percentage}%"  # Returnera färdig stapel
    
    def scan_port_range(self, host, start_port, end_port, timeout=1.0, show_progress=True):  # Skannar många portar
        """Steg 2: Skannar flera portar efter varandra"""
        print(f"Mål: {host}\nPortintervall: {start_port}-{end_port}")  # Visa vad vi ska scanna
        print(f"Timeout: {timeout} sekund{'er' if timeout != 1 else ''}\n")  # Visa tidsgräns
        
        try: socket.gethostbyname(host)  # Kolla att adressen finns
        except socket.gaierror: print(f"Fel: Kan inte hitta värd {host}"); return []  # Om adressen inte finns
        
        self.results, ports = [], list(range(start_port, end_port + 1))  # Skapa lista med alla portar
        total_ports = len(ports)  # Räkna totalt antal portar
        self.scan_start_time = time.time()  # Spara när vi startade
        print("Startar skanning...\n")  # Säg att vi börjar
        
        for i, port in enumerate(ports, 1):  # Gå igenom alla portar
            if show_progress:  # Om vi ska visa progress
                progress_bar = self.create_progress_bar(i-1, total_ports)  # Gör progress-stapel
                print(f"\rSkannar... {progress_bar}", end='', flush=True)  # Visa progress
            
            status, info = self.scan_single_port(host, port, timeout)  # Testa porten
            
            if status == "ÖPPEN":  # Om porten är öppen
                self.results.append((port, info))  # Spara resultatet
                if show_progress:  # Om progress visas
                    print(f"\r{Fore.GREEN}Port {port}: {status} - {info}{Style.RESET_ALL}")  # Skriv resultatet i grönt
                    progress_bar = self.create_progress_bar(i, total_ports)  # Uppdatera progress
                    print(f"Skannar... {progress_bar}", end='', flush=True)  # Visa ny progress
                else: print(f"{Fore.GREEN}Port {port}: {status} - {info}{Style.RESET_ALL}")  # Skriv utan progress i grönt
        
        if show_progress:  # När vi är klara
            final_progress = self.create_progress_bar(total_ports, total_ports)  # 100% progress
            print(f"\rSkannar... {final_progress}\n")  # Visa slutlig progress
        return self.results  # Returnera alla öppna portar
    
    def scan_multiple_hosts(self, hosts, port_range, timeout=1.0):  # Skannar flera datorer
        """Steg 4: Skannar flera datorer"""
        all_results = {}  # Plats för alla resultat
        for host in hosts:  # För varje dator
            print(f"\n{'='*50}\nSkannar värd: {host}\n{'='*50}")  # Visa vilken dator
            start_port, end_port = port_range  # Dela upp portarna
            results = self.scan_port_range(host, start_port, end_port, timeout)  # Skanna denna dator
            all_results[host] = results  # Spara resultatet
            self.show_results(host)  # Visa resultatet
        return all_results  # Returnera allt
    
    def threaded_scan(self, host, ports, timeout=1.0):  # Snabb skanning med trådar
        """Steg 4: Snabb skanning som gör flera saker samtidigt"""
        print(f"Mål: {host}\nPortar: {len(ports)} portar\nTimeout: {timeout} sekund")  # Visa info
        print("Läge: Snabb (threading)\n")  # Säg att vi kör snabbt
        
        self.results, threads, max_threads = [], [], 50  # Förbered listor och gräns
        self.scan_start_time = time.time()  # Spara starttid
        
        def worker(port):  # Funktion som körs för varje port
            status, info = self.scan_single_port(host, port, timeout)  # Testa porten
            if status == "ÖPPEN":  # Om öppen
                self.results.append((port, info))  # Lägg till resultat
                print(f"{Fore.GREEN}Port {port}: ÖPPEN - {info}{Style.RESET_ALL}")  # Skriv resultat i grönt
        
        print("Startar snabb skanning...")  # Säg att vi börjar
        
        for port in ports:  # För varje port
            if len(threads) >= max_threads:  # Om för många trådar
                for t in threads: t.join()  # Vänta på att de blir klara
                threads = []  # Rensa listan
            
            thread = threading.Thread(target=worker, args=(port,))  # Skapa ny tråd
            thread.daemon = True; thread.start(); threads.append(thread)  # Starta och lägg till
        
        for t in threads: t.join()  # Vänta på alla trådar
        return self.results  # Returnera resultaten
    
    def show_results(self, host):  # Visar slutresultaten
        """Visar resultaten snyggt"""
        scan_duration = time.time() - self.scan_start_time if self.scan_start_time else 0  # Räkna tiden
        
        print("\nResultat:\n" + "-" * 9)  # Rubrik för resultat
        
        if self.results:  # Om vi hittade något
            for port, service in sorted(self.results):  # Gå igenom alla resultat
                print(f"{Fore.GREEN}Port {port} [ÖPPEN] - {service}{Style.RESET_ALL}")  # Skriv varje öppen port i grönt
        else: print("Inga öppna portar hittades")  # Om inget hittades
        
        print(f"\nSkanning slutförd på {scan_duration:.0f} sekunder")  # Visa total tid
        print(f"{len(self.results)} öppna portar hittades")  # Visa antal portar
    
    def save_results(self, host, filename=None):  # Sparar resultaten till fil
        """Steg 4: Sparar resultaten i en textfil"""
        if filename is None:  # Om inget filnamn
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")  # Skapa tidsstämpel
            filename = f"scan_results_{timestamp}.txt"  # Generera filnamn
        
        try:  # Försök spara
            with open(filename, 'w', encoding='utf-8') as f:  # Öppna fil
                f.write(f"Nätverksskanner v{self.version} - Resultat\n{'='*40}\n")  # Skriv rubrik
                f.write(f"Mål: {host}\nDatum: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")  # Skriv info
                f.write(f"Antal öppna portar: {len(self.results)}\n\n")  # Skriv antal
                
                if self.results:  # Om resultat finns
                    f.write("Öppna portar:\n" + "-" * 20 + "\n")  # Rubrik för portar
                    for port, service in sorted(self.results):  # För varje port
                        f.write(f"Port {port:5d} - {service}\n")  # Skriv porten
                else: f.write("Inga öppna portar hittades\n")  # Om inga resultat
            
            print(f"Resultat sparade i {filename}")  # Bekräfta sparande
            return True  # Allt gick bra
        except Exception as e: print(f"Fel vid sparande: {e}"); return False  # Om fel uppstod
    
    def run_tests(self):  # Kör tester
        """Steg 5: Testar att allt fungerar"""
        print("Kör testning...\n" + "=" * 20)  # Rubrik för tester
        
        tests = [  # Lista med tester
            ("Test på scanme.nmap.org:80", "scanme.nmap.org", 80),  # Test öppen port
            ("Test på scanme.nmap.org:22", "scanme.nmap.org", 22),  # Test SSH port
            ("Test ogiltigt värdnamn", "ogiltigt.värdnamn.xyz", 80),  # Test felaktig adress
            ("Test stängd port", "scanme.nmap.org", 999),  # Test stängd port
        ]
        
        passed, total = 0, len(tests)  # Räknare för tester
        
        for test_name, host, port in tests:  # För varje test
            try:  # Försök köra test
                print(f"Kör: {test_name}... ", end='')  # Skriv testnamn
                status, info = self.scan_single_port(host, port, 2.0)  # Kör testet
                
                if test_name.startswith("Test på scanme") and status == "ÖPPEN":  # Förvänta öppen
                    print("PASS"); passed += 1  # Test OK
                elif test_name.startswith("Test ogiltigt") and status == "DNS_ERROR":  # Förvänta DNS-fel
                    print("PASS"); passed += 1  # Test OK
                elif test_name.startswith("Test stängd") and status in ["STÄNGD", "TIMEOUT"]:  # Förvänta stängd
                    print("PASS"); passed += 1  # Test OK
                else: print(f"FAIL ({status})")  # Test misslyckades
            except Exception as e: print(f"ERROR: {e}")  # Om test kraschade
        
        print(f"\nTestresultat: {passed}/{total} tester godkända")  # Visa resultat
        return passed == total  # Returnera om alla lyckades
    
    def interactive_mode(self):  # Menyläge
        """Steg 4: Meny för användaren"""
        while True:  # Kör tills användaren avslutar
            self.print_header()  # Visa titel
            print("Välj skanningstyp:\n1. Enskild port\n2. Portintervall (standard)")  # Visa meny
            print("3. Portintervall (snabb)\n4. Flera värdar\n5. Kör tester\n6. Avsluta\n")  # Visa resten av menyn
            
            choice = input("Välj alternativ (1-6): ").strip()  # Läs användarens val
            
            if choice == "6": print("Tack för att du använde Nätverksskanner!"); break  # Avsluta
            elif choice == "5": self.run_tests(); input("\nTryck Enter för att fortsätta..."); continue  # Kör tester
            
            # Få datoradress från användaren
            if choice in ["1", "2", "3"]:  # För en dator
                host = input("Ange målvärd [scanme.nmap.org]: ").strip()  # Läs adress
                if not host: host = "scanme.nmap.org"  # Använd standard
            elif choice == "4":  # För flera datorer
                hosts_input = input("Ange värdar (komma-separerade) [scanme.nmap.org]: ").strip()  # Läs lista
                hosts = [h.strip() for h in hosts_input.split(",")] if hosts_input else ["scanme.nmap.org"]  # Dela upp lista
            
            # Tidsgräns
            timeout_input = input("Timeout i sekunder [1.0]: ").strip()  # Läs tidsgräns
            try: timeout = float(timeout_input) if timeout_input else 1.0  # Konvertera till nummer
            except ValueError: timeout = 1.0  # Använd standard om fel
            
            # Ska vi spara?
            save_results = input("Spara resultat? (j/N): ").lower().startswith('j')  # Fråga om sparande
            print()  # Tom rad
            
            try:  # Försök köra valt alternativ
                if choice == "1":  # En port
                    port_input = input("Ange port [80]: ").strip()  # Läs port
                    port = int(port_input) if port_input else 80  # Konvertera till nummer
                    
                    self.print_header()  # Visa titel
                    print(f"Mål: {host}\nPort: {port}\nTimeout: {timeout} sekund\n")  # Visa info
                    
                    status, info = self.scan_single_port(host, port, timeout)  # Skanna porten
                    print(f"Port {port}: {status} - {info}")  # Visa resultat
                    
                    self.results = [(port, info)] if status == "ÖPPEN" else []  # Spara resultat
                
                elif choice == "2":  # Flera portar normalt
                    start = int(input("Startport [20]: ") or "20")  # Läs startport
                    end = int(input("Slutport [100]: ") or "100")  # Läs slutport
                    
                    self.print_header()  # Visa titel
                    self.scan_port_range(host, start, end, timeout)  # Skanna portarna
                    self.show_results(host)  # Visa resultat
                
                elif choice == "3":  # Flera portar snabbt
                    start = int(input("Startport [20]: ") or "20")  # Läs startport
                    end = int(input("Slutport [1000]: ") or "1000")  # Läs slutport
                    
                    self.print_header()  # Visa titel
                    ports = list(range(start, end + 1))  # Skapa portlista
                    self.threaded_scan(host, ports, timeout)  # Skanna snabbt
                    self.show_results(host)  # Visa resultat
                
                elif choice == "4":  # Flera datorer
                    start = int(input("Startport [20]: ") or "20")  # Läs startport
                    end = int(input("Slutport [100]: ") or "100")  # Läs slutport
                    
                    self.print_header()  # Visa titel
                    self.scan_multiple_hosts(hosts, (start, end), timeout)  # Skanna alla datorer
                
                # Spara om användaren vill
                if save_results and choice in ["1", "2", "3", "4"]:  # Om sparande begärt
                    target_name = host if choice != "4" else "multiple_hosts"  # Välj filnamn
                    self.save_results(target_name)  # Spara filen
                
            except ValueError: print("Ogiltigt portnummer!")  # Om fel portnummer
            except KeyboardInterrupt: print("\nSkanning avbruten!")  # Om användaren trycker Ctrl+C
            except Exception as e: print(f"Fel: {e}")  # Om annat fel
            
            if choice != "5": input("\nTryck Enter för att fortsätta...")  # Vänta på användaren

def main():  # Huvudfunktion
    """Steg 4: Hanterar kommandon"""
    parser = argparse.ArgumentParser(description="Nätverksskanner v1.0")  # Skapa kommandoläsare
    parser.add_argument("host", nargs='?', help="Målvärd att skanna")  # Datoradress
    parser.add_argument("-s", "--start", type=int, default=20, help="Startport")  # Startport
    parser.add_argument("-e", "--end", type=int, default=100, help="Slutport")  # Slutport
    parser.add_argument("-t", "--timeout", type=float, default=1.0, help="Timeout")  # Tidsgräns
    parser.add_argument("-f", "--fast", action='store_true', help="Snabb skanning")  # Snabb skanning
    parser.add_argument("--save", help="Spara till fil")  # Spara fil
    parser.add_argument("--test", action='store_true', help="Kör tester")  # Kör tester
    parser.add_argument("--hosts", help="Flera värdar (komma-separerade)")  # Flera datorer
    
    args = parser.parse_args()  # Läs kommandona
    scanner = NetworkScanner(timeout=args.timeout)  # Skapa en skanner
    
    try:  # Försök köra programmet
        if args.test: scanner.run_tests()  # Kör tester om begärt
        elif args.host or args.hosts:  # Om datorer angavs
            scanner.print_header()  # Visa titel
            
            if args.hosts:  # Om flera datorer
                hosts = [h.strip() for h in args.hosts.split(",")]  # Dela upp listan
                scanner.scan_multiple_hosts(hosts, (args.start, args.end), args.timeout)  # Skanna alla
            else:  # Om en dator
                if args.fast:  # Om snabb skanning
                    ports = list(range(args.start, args.end + 1))  # Skapa portlista
                    scanner.threaded_scan(args.host, ports, args.timeout)  # Skanna snabbt
                else: scanner.scan_port_range(args.host, args.start, args.end, args.timeout)  # Skanna normalt
                scanner.show_results(args.host)  # Visa resultat
            
            if args.save:  # Om sparande begärt
                target = args.host if args.host else "multiple_hosts"  # Välj målnamn
                scanner.save_results(target, args.save)  # Spara filen
        else: scanner.interactive_mode()  # Starta menyläge
            
    except KeyboardInterrupt: print("\nProgrammet avbrutet!")  # Om användaren trycker Ctrl+C
    except Exception as e: print(f"Fel: {e}")  # Om annat fel

if __name__ == "__main__":  # Om programmet körs direkt
    main()  # Kör huvudfunktionen
