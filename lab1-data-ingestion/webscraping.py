import requests
url = "https://github.com/search?q=mental+health+ai&type=repositories"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.8",
}
response = requests.get(url, headers=headers)
print(f"Statut de la réponse : {response.status_code}")
if response.status_code == 200:
    with open("result.html", "w", encoding="utf-8") as f:
        f.write(response.text)
    print("Fichier result.html sauvegardé avec succès !")
else:
    print(f"Erreur : impossible de récupérer la page ({response.status_code})")