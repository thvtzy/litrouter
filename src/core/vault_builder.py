import os
import re
import yaml


class VaultBuilder:
    OUTPUT_DIR = "Output_Vault"

    def __init__(self):
        os.makedirs(self.OUTPUT_DIR, exist_ok=True)

    def build(self, papers: list[dict]):
        paper_index = {p.get("title", "").strip(): p for p in papers if p.get("title")}

        for paper in papers:
            title = (paper.get("title") or "").strip()
            if not title:
                continue

            year = paper.get("year") or "unknown"
            year_dir = os.path.join(self.OUTPUT_DIR, str(year))
            os.makedirs(year_dir, exist_ok=True)

            filename = self._sanitize_filename(title)
            frontmatter = self._build_frontmatter(paper)
            body = self._build_body(paper, paper_index)
            content = f"---\n{yaml.dump(frontmatter, allow_unicode=True, sort_keys=False)}---\n\n{body}"

            filepath = os.path.join(year_dir, f"{filename}.md")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

    def _sanitize_filename(self, title: str) -> str:
        sanitized = re.sub(r'[\\/*?:"<>|]', "", title)
        sanitized = re.sub(r"\s+", "_", sanitized)
        return sanitized[:200]

    def _extract_dynamic_tags(self, text: str | None) -> list[str]:
        if not text:
            return []

        text_lower = text.lower()
        tags = set()

        if "antimicrobial" in text_lower:
            tags.add("aktivitas-antimikroba")
        if "antioxidant" in text_lower:
            tags.add("aktivitas-antioksidan")
        if "phytochemical" in text_lower or "flavonoid" in text_lower:
            tags.add("fitokimia")
        if "extract" in text_lower or "methanol" in text_lower or "ethanol" in text_lower:
            tags.add("ekstraksi-laboratorium")

        return sorted(tags)

    def _build_frontmatter(self, paper: dict) -> dict:
        authors = paper.get("authors") or []
        author_names = [a.get("name", "") for a in authors]

        abstract = paper.get("abstract", "")
        dynamic_tags = self._extract_dynamic_tags(abstract)

        fm = {}
        fm["title"] = paper.get("title", "")
        fm["authors"] = author_names
        fm["year"] = paper.get("year")
        fm["doi"] = paper.get("doi")
        fm["tags"] = ["literatur-riset", "litrouter"] + dynamic_tags
        return fm

    def _build_body(self, paper: dict, paper_index: dict) -> str:
        lines = []

        abstract = paper.get("abstract")
        if abstract:
            lines.append("## Abstrak\n")
            lines.append(f"{abstract}\n")

        lines.append("# Jaringan Tautan\n")

        citations = paper.get("citations") or []
        if citations:
            lines.append("## Disitasi oleh\n")
            for c in citations:
                c_title = (c.get("title") or "").strip()
                if c_title:
                    lines.append(f"- [[{c_title}]]")
            lines.append("")

        references = paper.get("references") or []
        if references:
            lines.append("## Referensi\n")
            for r in references:
                r_title = (r.get("title") or "").strip()
                if r_title:
                    lines.append(f"- [[{r_title}]]")
            lines.append("")

        return "\n".join(lines)
