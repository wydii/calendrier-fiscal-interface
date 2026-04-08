# Calendrier fiscal (interface d’extraction)

Outils pour **extraire et structurer** les données du [calendrier fiscal professionnel](https://www.impots.gouv.fr/professionnel/calendrier-fiscal) publié sur impots.gouv.fr : modèles **Pydantic v2**, scraping HTML et **export CSV** via une ligne de commande.

Les données affichées sur le site restent la **référence officielle** ; cet outil ne fait qu’en faciliter la réutilisation (tableur, scripts, bases de données).

## Prérequis

- Python **3.10** ou plus récent
- Accès réseau vers `https://www.impots.gouv.fr`

## Installation

Depuis la racine du dépôt :

```bash
python -m venv .venv
source .venv/bin/activate          # Windows : .venv\Scripts\activate
pip install -e .
```

La commande `calendrier-fiscal` est alors disponible dans l’environnement virtuel.

## Utilisation en ligne de commande

### Exporter une année complète vers un fichier CSV

```bash
calendrier-fiscal --year 2026 -o evenements_2026.csv
```

Le fichier est en **UTF-8 avec BOM** (ouverture confortable dans Excel sous Windows).

### Afficher le CSV sur la sortie standard

```bash
calendrier-fiscal --year 2026 -o -
```

### Espacer les requêtes HTTP (recommandé en automatisation)

Chaque année déclenche **12 requêtes** (une par mois). Pour insérer une pause entre deux mois :

```bash
calendrier-fiscal --year 2026 --delay 0.25 -o evenements_2026.csv
```

### Autre origine du site (tests ou miroir)

```bash
calendrier-fiscal --year 2026 --base-url https://www.impots.gouv.fr -o out.csv
```

### Sans la colonne `source_url`

Pour un export sans l’URL des pages mensuelles (par exemple pour diffusion ou anonymisation de la provenance technique) :

```bash
calendrier-fiscal --year 2026 --no-source-url -o calendrier-fiscal-2026.csv
```

Le dépôt peut contenir un instantané **`calendrier-fiscal-2026.csv`** généré ainsi (à régénérer après mise à jour du site).

## Colonnes du CSV

| Colonne       | Description |
|---------------|-------------|
| `year`        | Année civile demandée |
| `month`       | Mois de la page (1–12) |
| `start_day`   | Jour « à partir du » indiqué sur le calendrier |
| `title`       | Titre de l’échéance |
| `description` | Détail (peut contenir des retours à la ligne) |
| `segment`     | Badge affiché (ex. `professionnel`) |
| `source_url`  | *(optionnel)* URL de la page mensuelle ; absent si `--no-source-url` |

**Astuce :** si une description contient des sauts de ligne, le fichier CSV reste valide (champs entre guillemets), mais le nombre de **lignes physiques** du fichier peut être supérieur au nombre d’**événements**. Pour compter les enregistrements, utilisez un lecteur CSV ou un script Python plutôt que `wc -l` seul.

## Utilisation en Python

```python
import httpx
from calendrier_fiscal.scrape import fetch_year

with httpx.Client(headers={"User-Agent": "mon-app/1.0"}, timeout=30.0) as client:
    fy = fetch_year(client, 2026, delay_s=0.2)

for ev in fy.all_events():
    print(ev.start_day, ev.title)
```

Les types `FiscalEvent`, `FiscalMonth` et `FiscalYear` sont définis dans `calendrier_fiscal.models`.

## Licence et responsabilité

Le **code** de ce dépôt est sous licence **MIT** (voir le fichier [`LICENSE`](LICENSE)).

Les **données** issues du site impots.gouv.fr restent soumises aux conditions d’usage de ce site ; évitez les rafales de requêtes inutiles. Ce projet n’est pas affilié à la DGFiP.
