# Taste (Continuously Learned by [CommandCode][cmd])

[cmd]: https://commandcode.ai/

# communication
- Respond in Indonesian/Bahasa Indonesia. Confidence: 0.85
- User provides detailed technical specifications with exact requirements and edge cases; read carefully and implement precisely as specified. Confidence: 0.80

# code-style
- Mock/fallback data must be structurally complete with valid nested objects (paperId, citations, references) and realistic content so all downstream features work end-to-end without real API. Confidence: 0.65
- Mock paper titles and IDs must use clean, bracket-free naming (e.g., Mock_Seed_1) — avoid [brackets] that break Obsidian Wiki-link parsing. Confidence: 0.70

# obsidian
- Wrap all cross-reference links (citations, references) in double-bracket Wiki-link format [[Exact_Title]] so Obsidian Graph View connects nodes automatically. Confidence: 0.70
