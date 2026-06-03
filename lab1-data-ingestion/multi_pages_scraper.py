import requests
import pandas as pd
import time
from bs4 import BeautifulSoup

# URL de base avec pagination
BASE_URL = "https://api.github.com/search/repositories"

headers = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "Mozilla/5.0"
}

all_repos = []

# Extraire 5 pages (10 repos par page = 50 repos au total)
for page in range(1, 6):
    print(f"Extraction page {page}...")

    params = {
        "q": "mental health ai",
        "per_page": 10,
        "page": page
    }

    response = requests.get(BASE_URL, headers=headers, params=params)
    print(f"Statut page {page} : {response.status_code}")

    if response.status_code == 200:
        data = response.json()

        for item in data["items"]:
            all_repos.append({
                "title": item["full_name"],
                "url": item["html_url"],
                "description": item["description"],
                "stars": item["stargazers_count"],
                "last_updated": item["updated_at"]
            })
    else:
        print(f"Erreur page {page} : {response.status_code}")
        break

    # Pause entre chaque requête pour éviter d'être bloqué
    time.sleep(2)

# Sauvegarder en CSV
df = pd.DataFrame(all_repos)
print(df)
df.to_csv("github_repos_all_pages.csv", index=False)
print(f"\nTotal : {len(all_repos)} repos sauvegardés !")