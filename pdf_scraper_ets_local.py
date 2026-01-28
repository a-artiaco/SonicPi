#!/usr/bin/env python3
"""
PDF Scraper per Edizioni ETS - Versione Locale
Da eseguire sulla tua macchina locale

INSTALLAZIONE:
pip install requests pypdf

USO:
python pdf_scraper_ets_local.py
"""

import requests
import io
import time
import csv
import sys

try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        print("Errore: installa pypdf con: pip install pypdf")
        sys.exit(1)


def get_pdf_title(session, number):
    """Scarica un PDF e ne estrae il titolo."""
    url = f"https://www.edizioniets.com/priv_file_libro/{number}.pdf"

    try:
        response = session.get(url, timeout=30)

        if response.status_code == 404:
            return (number, None, "Non trovato")
        if response.status_code == 403:
            return (number, None, "Accesso negato")
        if response.status_code != 200:
            return (number, None, f"HTTP {response.status_code}")

        # Verifica che sia un PDF
        if not response.content.startswith(b'%PDF'):
            return (number, None, "Non è un PDF")

        # Leggi il PDF
        pdf_file = io.BytesIO(response.content)
        reader = PdfReader(pdf_file)

        title = None

        # Prova dai metadati
        if reader.metadata:
            title = reader.metadata.get('/Title') or reader.metadata.get('title')
            if title:
                title = str(title).strip()

        # Prova dalla prima pagina
        if not title and len(reader.pages) > 0:
            text = reader.pages[0].extract_text()
            if text:
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                if lines:
                    title = lines[0][:200]

        return (number, title, "OK" if title else "Nessun titolo")

    except requests.exceptions.Timeout:
        return (number, None, "Timeout")
    except requests.exceptions.RequestException as e:
        return (number, None, f"Errore rete: {str(e)[:30]}")
    except Exception as e:
        return (number, None, f"Errore: {str(e)[:30]}")


def main():
    START = 5325
    END = 5600

    print("=" * 60)
    print("PDF Scraper Edizioni ETS")
    print(f"Scansione da {START} a {END}")
    print("=" * 60)

    # Crea sessione con headers realistici
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    })

    # Prima visita la homepage per ottenere eventuali cookie
    print("\nConnessione al sito...")
    try:
        home_response = session.get("https://www.edizioniets.com", timeout=10)
        print(f"Homepage: {home_response.status_code}")
    except Exception as e:
        print(f"Attenzione: impossibile raggiungere homepage: {e}")

    results = []
    found_count = 0
    total = END - START + 1

    print("\nInizio scansione...\n")

    for i, number in enumerate(range(START, END + 1), 1):
        num, title, status = get_pdf_title(session, number)

        if title and status == "OK":
            found_count += 1
            results.append((number, title))
            display = title[:55] + "..." if len(title) > 55 else title
            print(f"[{i:3}/{total}] {number}: {display}")
        else:
            print(f"[{i:3}/{total}] {number}: ({status})")

        # Pausa tra le richieste per non sovraccaricare il server
        time.sleep(0.5)

    # Ordina per numero
    results.sort(key=lambda x: x[0])

    # Salva CSV
    output_file = "ets_pdf_titles.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Numero', 'Titolo', 'URL'])
        for num, title in results:
            url = f"https://www.edizioniets.com/priv_file_libro/{num}.pdf"
            writer.writerow([num, title, url])

    # Riepilogo
    print("\n" + "=" * 60)
    print(f"COMPLETATO!")
    print(f"PDF con titolo trovati: {found_count} su {total}")
    print(f"Risultati salvati in: {output_file}")
    print("=" * 60)

    print("\n" + "=" * 60)
    print("LISTA COMPLETA DEI TITOLI TROVATI:")
    print("=" * 60)
    for num, title in results:
        print(f"{num}: {title}")
        print(f"    URL: https://www.edizioniets.com/priv_file_libro/{num}.pdf")


if __name__ == "__main__":
    main()
