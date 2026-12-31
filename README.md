# B2B Data Scraper Pipeline

Pipeline Python per raccogliere dati aziendali da portali B2B, normalizzare i risultati e esportarli in CSV o database SQL.

## Requisiti

- Python 3.13 o successivo
- pip

## Installazione

Apri PowerShell nella cartella del progetto:

```powershell
cd C:\Users\avare\Desktop\b2b-data-scraper-pipeline
python -m pip install -r requirements.txt
```

## Configurazione

Copia il file di esempio:

```powershell
Copy-Item .env.example .env
```

Configura `.env` con gli URL da elaborare:

```env
B2B_URLS=https://esempio.com/aziende
DATABASE_URL=sqlite:///output/leads.db
```

`B2B_URLS` contiene uno o più URL separati da virgola.

`DATABASE_URL` è facoltativa. Se presente, i dati vengono salvati anche nella tabella `leads` usando SQLAlchemy.

## Avvio

Test con URL da riga di comando:

```powershell
python -m scraper "https://esempio.com/aziende"
```

Test usando gli URL definiti in `.env`:

```powershell
python -m scraper
```

Mostrare tutte le opzioni disponibili:

```powershell
python -m scraper --help
```

È possibile impostare il percorso del CSV:

```powershell
python -m scraper "https://esempio.com/aziende" --output "output/contatti.csv"
```

È possibile indicare un database direttamente da riga di comando:

```powershell
python -m scraper "https://esempio.com/aziende" --database-url "sqlite:///output/leads.db"
```

## Output

Il CSV predefinito è `output/leads_clean.csv`.

Le colonne esportate sono:

- `company_name`
- `email`
- `phone`
- `website`
- `address`
- `description`
- `source_url`

Se non viene fornito alcun URL, la pipeline viene eseguita comunque ma non produce record.

## Uso come modulo

```python
import asyncio

from scraper.main import run_etl_pipeline

result = asyncio.run(
    run_etl_pipeline(
        urls=["https://esempio.com/aziende"],
        output_csv="output/leads_clean.csv",
    )
)

print(result)
```
