#!/usr/bin/env python3
"""
Script per estrarre titoli dai PDF di Edizioni ETS
Itera dal numero 5325 al 5600
Versione minimale senza dipendenze problematiche
"""

import requests
import io
import time
import csv
import re
from concurrent.futures import ThreadPoolExecutor, as_completed


def extract_title_from_pdf_bytes(pdf_bytes):
    """
    Estrae il titolo dai metadati PDF o dal contenuto grezzo.
    Approccio senza librerie esterne complesse.
    """
    content = pdf_bytes

    # Cerca il titolo nei metadati PDF
    # Pattern per /Title
    title_patterns = [
        rb'/Title\s*\(([^)]+)\)',  # /Title (Titolo)
        rb'/Title\s*<([^>]+)>',    # /Title <hex>
        rb'dc:title[^>]*>([^<]+)<', # XMP metadata
    ]

    for pattern in title_patterns:
        match = re.search(pattern, content)
        if match:
            title = match.group(1)
            # Decodifica se possibile
            try:
                if b'\\' in title:
                    # Escape sequences
                    title = title.decode('unicode_escape', errors='ignore')
                else:
                    title = title.decode('utf-8', errors='ignore')
                if len(title) > 5:  # Titolo valido
                    return title.strip()
            except:
                try:
                    title = title.decode('latin-1', errors='ignore')
                    if len(title) > 5:
                        return title.strip()
                except:
                    pass

    # Se non trova metadati, cerca testo nella prima parte del PDF
    # I PDF contengono stream di testo
    text_matches = re.findall(rb'\(([^\)]{10,100})\)', content[:50000])
    for match in text_matches:
        try:
            text = match.decode('utf-8', errors='ignore').strip()
            # Filtra caratteri strani
            if text and len(text) > 5 and text[0].isalpha():
                # Evita stringhe tecniche
                if not any(x in text.lower() for x in ['adobe', 'pdf', 'created', 'producer', 'font', 'type']):
                    return text
        except:
            pass

    return None


def get_pdf_title(number):
    """
    Scarica un PDF e ne estrae il titolo.
    Restituisce (numero, titolo, status).
    """
    url = f"https://www.edizioniets.com/priv_file_libro/{number}.pdf"

    try:
        response = requests.get(url, timeout=30, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

        if response.status_code == 404:
            return (number, None, "Non trovato")
        if response.status_code != 200:
            return (number, None, f"HTTP {response.status_code}")

        # Verifica che sia un PDF
        if not response.content.startswith(b'%PDF'):
            return (number, None, "Non è un PDF")

        title = extract_title_from_pdf_bytes(response.content)

        return (number, title, "OK" if title else "Nessun titolo")

    except requests.exceptions.Timeout:
        return (number, None, "Timeout")
    except requests.exceptions.RequestException as e:
        return (number, None, "Errore rete")
    except Exception as e:
        return (number, None, f"Errore: {str(e)[:30]}")


def main():
    START = 5325
    END = 5600

    print(f"PDF Scraper Edizioni ETS")
    print(f"Scansione da {START} a {END}")
    print("-" * 60)

    results = []
    found_count = 0
    total = END - START + 1

    # Usa ThreadPoolExecutor (max 3 connessioni parallele)
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(get_pdf_title, num): num for num in range(START, END + 1)}

        processed = 0
        for future in as_completed(futures):
            number, title, status = future.result()
            processed += 1

            if title:
                found_count += 1
                results.append((number, title))
                display_title = title[:65] + "..." if len(title) > 65 else title
                print(f"[{processed}/{total}] {number}: {display_title}")
            else:
                print(f"[{processed}/{total}] {number}: ({status})")

            time.sleep(0.15)

    # Ordina i risultati per numero
    results.sort(key=lambda x: x[0])

    # Salva i risultati in un file CSV
    output_file = "ets_pdf_titles.csv"
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['Numero', 'Titolo', 'URL'])
        for number, title in results:
            url = f"https://www.edizioniets.com/priv_file_libro/{number}.pdf"
            writer.writerow([number, title, url])

    # Stampa riepilogo
    print("\n" + "=" * 60)
    print(f"RIEPILOGO - PDF con titolo trovati: {found_count} su {total}")
    print(f"Risultati salvati in: {output_file}")
    print("=" * 60)

    print("\nLISTA COMPLETA DEI TITOLI TROVATI:")
    print("-" * 60)
    for number, title in results:
        print(f"{number}: {title}")


if __name__ == "__main__":
    main()
