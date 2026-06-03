import json
import time
import os
from datetime import datetime

from google_play_scraper import search, app, reviews, Sort
from google_play_scraper.exceptions import NotFoundError

SEARCH_QUERIES = [
    "mental health AI",
    "mental wellness AI",
    "anxiety therapy AI",
    "depression support AI",
    "mindfulness AI",
]

COUNTRY = "us"
LANGUAGE = "en"
NB_RESULTS = 30
NB_REVIEWS = 100
DELAY = 1.5

OUTPUT_APPS = "playstore_apps.json"
OUTPUT_REVIEWS = "playstore_reviews.json"


def search_apps(query, n_results=NB_RESULTS):

    print(f"\nRecherche : {query}")

    try:
        results = search(
            query,
            n_hits=n_results,
            country=COUNTRY,
            lang=LANGUAGE
        )

        return [r["appId"] for r in results]

    except Exception as e:
        print("Erreur :", e)
        return []


def get_app_details(app_id):

    try:
        data = app(
            app_id,
            country=COUNTRY,
            lang=LANGUAGE
        )

        return {
            "app_id": data.get("appId"),
            "name": data.get("title"),
            "developer": data.get("developer"),
            "category": data.get("genre"),
            "description": data.get("description"),
            "rating": data.get("score"),
            "rating_count": data.get("ratings"),
            "review_count": data.get("reviews"),
            "installs": data.get("installs"),
            "price": data.get("price"),
            "free": data.get("free"),
            "contains_ads": data.get("containsAds"),
            "version": data.get("version"),
            "last_updated": data.get("updated"),
            "url": data.get("url"),
            "scraped_at": datetime.utcnow().isoformat()
        }

    except NotFoundError:
        return None

    except Exception as e:
        print("Erreur :", e)
        return None


def get_app_reviews(app_id, app_name, count=NB_REVIEWS):

    all_reviews = []

    for sort_order in [Sort.NEWEST, Sort.MOST_RELEVANT]:

        try:

            result, _ = reviews(
                app_id,
                lang=LANGUAGE,
                country=COUNTRY,
                sort=sort_order,
                count=count // 2
            )

            for r in result:

                all_reviews.append({
                    "app_id": app_id,
                    "app_name": app_name,
                    "username": r.get("userName"),
                    "rating": r.get("score"),
                    "content": r.get("content"),
                    "date": str(r.get("at"))
                })

            time.sleep(DELAY)

        except Exception as e:
            print("Erreur :", e)

    return all_reviews


def save_json(data, filepath):

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def load_json(filepath):

    if not os.path.exists(filepath):
        return []

    with open(filepath, "r", encoding="utf-8") as f:

        try:
            return json.load(f)

        except json.JSONDecodeError:
            return []


def main():

    all_app_ids = set()

    for query in SEARCH_QUERIES:

        ids = search_apps(query)
        all_app_ids.update(ids)

        time.sleep(DELAY)

    all_apps = []

    for app_id in all_app_ids:

        details = get_app_details(app_id)

        if details:
            all_apps.append(details)

    save_json(all_apps, OUTPUT_APPS)

    all_reviews = []

    for app_data in all_apps:

        reviews_data = get_app_reviews(
            app_data["app_id"],
            app_data["name"]
        )

        all_reviews.extend(reviews_data)

    save_json(all_reviews, OUTPUT_REVIEWS)

    print("Applications :", len(all_apps))
    print("Avis :", len(all_reviews))


if __name__ == "__main__":
    main()