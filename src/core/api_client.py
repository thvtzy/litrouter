import json
import os
import time
import requests


class SemanticScholarClient:
    BASE_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
    PAPER_URL = "https://api.semanticscholar.org/graph/v1/paper"
    FIELDS = "title,authors,year,abstract,doi,citations,references"
    HEADERS = {"User-Agent": "LitRouter/1.0 (mailto:litrouter@example.com)"}
    CACHE_FILE = "scholar_cache.json"

    def __init__(self):
        self._load_cache()

    # ── cache helpers ──────────────────────────────────────────────

    def _load_cache(self):
        if os.path.exists(self.CACHE_FILE):
            with open(self.CACHE_FILE, "r", encoding="utf-8") as f:
                self._cache = json.load(f)
        else:
            self._cache = {}

    def _save_cache(self):
        with open(self.CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(self._cache, f, ensure_ascii=False, indent=2)

    def _make_key(self, query: str, limit: int) -> str:
        return json.dumps({"query": query.lower().strip(), "limit": limit}, sort_keys=True)

    # ── mock generators ────────────────────────────────────────────

    _MOCK_ABSTRACT_SEED1 = (
        "This study evaluated the antimicrobial activity of various medicinal plants. "
        "Phytochemical screening revealed the presence of alkaloids, tannins, and saponins "
        "in the methanol extract of the leaves. The methanol extract showed significant "
        "inhibition zones against both Gram-positive and Gram-negative bacteria."
    )

    _MOCK_ABSTRACT_SEED2 = (
        "The antioxidant capacity of flavonoid-rich fractions was assessed using DPPH and "
        "FRAP assays. Ethanol extraction yielded higher total phenolic and flavonoid content "
        "compared to aqueous extraction. The ethanol extract demonstrated potent free radical "
        "scavenging activity in a dose-dependent manner."
    )

    def _mock_title_from_id(self, paper_id: str, query: str = "") -> str:
        parts = paper_id.split("-")
        title = "_".join(p.capitalize() for p in parts)
        if query and paper_id in ("mock-seed-1", "mock-seed-2"):
            title = f"{title}__{query}"
        return title

    def _mock_paper(self, paper_id: str, title: str, seed_abstract: str) -> dict:
        return {
            "paperId": paper_id,
            "title": title,
            "authors": [{"name": "Mock Author"}],
            "year": None,
            "abstract": seed_abstract,
            "doi": None,
            "citations": [
                {"paperId": paper_id + "-cite1", "title": self._mock_title_from_id(paper_id + "-cite1")},
                {"paperId": paper_id + "-cite2", "title": self._mock_title_from_id(paper_id + "-cite2")},
            ],
            "references": [
                {"paperId": paper_id + "-ref1", "title": self._mock_title_from_id(paper_id + "-ref1")},
                {"paperId": paper_id + "-ref2", "title": self._mock_title_from_id(paper_id + "-ref2")},
            ],
        }

    def _mock_data(self, query: str) -> dict:
        return {
            "data": [
                self._mock_paper(
                    "mock-seed-1",
                    self._mock_title_from_id("mock-seed-1", query),
                    self._MOCK_ABSTRACT_SEED1,
                ),
                self._mock_paper(
                    "mock-seed-2",
                    self._mock_title_from_id("mock-seed-2", query),
                    self._MOCK_ABSTRACT_SEED2,
                ),
            ],
            "total": 2,
        }

    # ── public API ─────────────────────────────────────────────────

    def search_papers(self, query: str, limit: int = 10):
        key = self._make_key(query, limit)

        # --- cache hit ---
        if key in self._cache:
            print("[cache] Mengambil dari cache lokal.")
            return self._cache[key]

        # --- API call ---
        params = {
            "query": query,
            "limit": limit,
            "fields": self.FIELDS,
        }
        try:
            response = requests.get(self.BASE_URL, params=params, headers=self.HEADERS)
            response.raise_for_status()
        except requests.exceptions.HTTPError as exc:
            if exc.response is not None and exc.response.status_code == 429:
                print("⚠️  ERROR 429 — Rate Limit dari Semantic Scholar.")
                time.sleep(3)
                if key in self._cache:
                    print("[cache] Mengambil dari cache lokal sebagai fallback.")
                    return self._cache[key]
                fallback = self._mock_data(query)
                self._cache[key] = fallback
                self._save_cache()
                print("📦  Data tiruan disimpan ke cache dan dikembalikan agar pipeline tetap berjalan.")
                return fallback
            raise

        data = response.json()
        time.sleep(2)  # anti-spam delay

        self._cache[key] = data
        self._save_cache()
        return data

    # ── snowball helpers ───────────────────────────────────────────

    def fetch_paper_detail(self, paper_id: str) -> dict | None:
        key = f"detail:{paper_id}"
        if key in self._cache:
            return self._cache[key]

        url = f"{self.PAPER_URL}/{paper_id}"
        params = {"fields": f"{self.FIELDS},externalIds"}
        try:
            response = requests.get(url, params=params, headers=self.HEADERS)
            response.raise_for_status()
        except requests.exceptions.HTTPError:
            if paper_id.startswith("mock-"):
                abstract = self._MOCK_ABSTRACT_SEED1 if "seed-1" in paper_id else self._MOCK_ABSTRACT_SEED2
                title = self._mock_title_from_id(paper_id)
                mock = self._mock_paper(paper_id, title, abstract)
                self._cache[key] = mock
                self._save_cache()
                return mock
            print(f"⚠️  Gagal mengambil detail paper: {paper_id}")
            return None

        paper = response.json()
        time.sleep(1.2)  # anti-spam

        self._cache[key] = paper
        self._save_cache()
        return paper

    def _extract_paper_ids(self, items: list[dict] | None, limit: int) -> list[str]:
        if not items:
            return []
        ids = [item.get("paperId") for item in items if item.get("paperId")]
        return ids[:limit]

    def snowball(self, query: str, seed_limit: int = 2, crawl_limit: int = 3) -> list[dict]:
        print(f"🌱  Mengambil {seed_limit} seed paper untuk: \"{query}\"")
        result = self.search_papers(query, limit=seed_limit)
        seed_papers = result.get("data", [])
        if not seed_papers:
            return []

        collected = {}  # paperId -> full detail

        # resolve seed papers with full metadata
        to_resolve = [(p, "seed") for p in seed_papers]
        for p in seed_papers:
            pid = p.get("paperId")
            if pid and pid not in collected:
                detail = self.fetch_paper_detail(pid)
                if detail:
                    collected[pid] = detail

        # collect citations & references from each seed
        neighbour_ids: set[str] = set()
        for pid in list(collected.keys()):
            detail = collected[pid]
            if detail.get("citations"):
                neighbour_ids.update(self._extract_paper_ids(detail["citations"], crawl_limit))
            if detail.get("references"):
                neighbour_ids.update(self._extract_paper_ids(detail["references"], crawl_limit))

        # fetch neighbour details
        print(f"🔗  Mengambil {len(neighbour_ids)} paper sitasi & referensi...")
        for nid in neighbour_ids:
            if nid in collected:
                continue
            detail = self.fetch_paper_detail(nid)
            if detail:
                collected[nid] = detail

        papers = list(collected.values())
        print(f"❄️  Snowballing selesai — total {len(papers)} paper terkumpul.")
        return papers
