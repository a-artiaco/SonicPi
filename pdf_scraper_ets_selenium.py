#!/usr/bin/env python3
"""
PDF Scraper per Edizioni ETS usando Selenium
Da eseguire sulla tua macchina locale

INSTALLAZIONE:
1. pip install selenium webdriver-manager pypdf
2. Avere Chrome installato

USO:
python pdf_scraper_ets_selenium.py
"""

import os
import time
import csv
import tempfile
from pathlib import Path

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from webdriver_manager.chrome import ChromeDriverManager
except ImportError:
    print("Installa le dipendenze: pip install selenium webdriver-manager")
    exit(1)

try:
    from pypdf import PdfReader
except ImportError:
    try:
        from PyPDF2 import PdfReader
    except ImportError:
        print("Installa pypdf: pip install pypdf")
        exit(1)


def setup_driver(download_dir):
    """Configura il browser Chrome per il download automatico dei PDF."""
    chrome_options = Options()

    # Configurazione per scaricare PDF invece di visualizzarli
    prefs = {
        "download.default_directory": download_dir,
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "plugins.always_open_pdf_externally": True,
        "safebrowsing.enabled": True
    }
    chrome_options.add_experimental_option("prefs", prefs)

    # Opzionale: esegui in background (scommenta per headless)
    # chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    return driver


def wait_for_download(download_dir, timeout=30):
    """Aspetta che il download sia completo."""
    end_time = time.time() + timeout
    while time.time() < end_time:
        files = list(Path(download_dir).glob("*.pdf"))
        if files:
            # Aspetta che il file sia completo (non più .crdownload)
            crdownload = list(Path(download_dir).glob("*.crdownload"))
            if not crdownload:
                return files[0]
        time.sleep(0.5)
    return None


def extract_title_from_pdf(pdf_path):
    """Estrae il titolo dal PDF."""
    try:
        reader = PdfReader(str(pdf_path))

        # Prova dai metadati
        if reader.metadata:
            title = reader.metadata.get('/Title') or reader.metadata.get('title')
            if title and len(str(title)) > 3:
                return str(title).strip()

        # Prova dalla prima pagina
        if len(reader.pages) > 0:
            text = reader.pages[0].extract_text()
            if text:
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                if lines:
                    return lines[0][:200]

        return None
    except Exception as e:
        return f"Errore lettura: {str(e)[:50]}"


def get_pdf_title(driver, number, download_dir):
    """Scarica un PDF e ne estrae il titolo."""
    url = f"https://www.edizioniets.com/priv_file_libro/{number}.pdf"

    # Pulisci la cartella download
    for f in Path(download_dir).glob("*.pdf"):
        f.unlink()

    try:
        driver.get(url)
        time.sleep(2)  # Attendi caricamento

        # Aspetta il download
        pdf_file = wait_for_download(download_dir, timeout=20)

        if pdf_file:
            title = extract_title_from_pdf(pdf_file)
            # Pulisci
            pdf_file.unlink()
            return (number, title, "OK")
        else:
            # Controlla se c'è errore 404 nella pagina
            if "404" in driver.page_source or "not found" in driver.page_source.lower():
                return (number, None, "Non trovato")
            return (number, None, "Download fallito")

    except Exception as e:
        return (number, None, f"Errore: {str(e)[:30]}")


def main():
    START = 5325
    END = 5600

    print("=" * 60)
    print("PDF Scraper Edizioni ETS (Selenium)")
    print(f"Scansione da {START} a {END}")
    print("=" * 60)

    # Crea cartella temporanea per i download
    download_dir = tempfile.mkdtemp()
    print(f"Cartella download temporanea: {download_dir}")

    results = []
    found_count = 0
    total = END - START + 1

    # Inizializza il browser
    print("\nAvvio Chrome...")
    driver = setup_driver(download_dir)

    try:
        # Prima visita la homepage per stabilire una sessione
        print("Accesso al sito...")
        driver.get("https://www.edizioniets.com")
        time.sleep(3)

        for i, number in enumerate(range(START, END + 1), 1):
            num, title, status = get_pdf_title(driver, number, download_dir)

            if title and status == "OK":
                found_count += 1
                results.append((number, title))
                display = title[:60] + "..." if len(title) > 60 else title
                print(f"[{i}/{total}] {number}: {display}")
            else:
                print(f"[{i}/{total}] {number}: ({status})")

            # Piccola pausa tra le richieste
            time.sleep(1)

    finally:
        driver.quit()
        # Pulisci cartella temporanea
        import shutil
        shutil.rmtree(download_dir, ignore_errors=True)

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
    print(f"PDF trovati: {found_count} su {total}")
    print(f"Risultati in: {output_file}")
    print("=" * 60)

    print("\nLISTA TITOLI:")
    print("-" * 60)
    for num, title in results:
        print(f"{num}: {title}")


if __name__ == "__main__":
    main()
