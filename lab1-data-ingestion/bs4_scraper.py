import csv
from bs4 import BeautifulSoup
import requests
import pandas as pd
import time

# URL de recherche GitHub
url = "https://github.com/search?q=mental+health+ai&type=repositories&p=1"

# Headers pour simuler un vrai navigateur
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.8",
}

# Pause pour éviter d'être bloqué
time.sleep(2)

# Envoi de la requête HTTP
page = requests.get(url, headers=headers)
print(f"Statut : {page.status_code}")

# Parser le HTML avec BeautifulSoup
source = page.content
soup = BeautifulSoup(source, "html.parser")

# Note : GitHub est une page dynamique qui charge les résultats via JavaScript
# BeautifulSoup ne peut parser que le contenu HTML statique
# C'est pourquoi on obtient peu de résultats (seulement le contenu pré-rendu)
all_repos = soup.find_all("div", {"data-testid": "results-list"})
print(f"Nombre de résultats trouvés : {len(all_repos)}")

repos = []
for repo in all_repos:
    # Titre et URL
    title_tag = repo.find("a")
    title = title_tag.text.strip() if title_tag else "N/A"
    repo_url = "https://github.com" + title_tag["href"] if title_tag else "N/A"

    # Description
    desc_tag = repo.find("p")
    description = desc_tag.text.strip() if desc_tag else "N/A"

    repos.append({
        "title": title,
        "url": repo_url,
        "description": description,
    })

# Sauvegarder en CSV avec pandas
df = pd.DataFrame(repos)
print(df)
df.to_csv("github_repos.csv", index=False)
print("Fichier github_repos.csv sauvegardé !")