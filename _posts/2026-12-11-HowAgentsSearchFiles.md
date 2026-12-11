---
layout: single
author: Huijo
date: 2026-12-11
tags:
  - Agents
  - Engineering
classes: wide
title: "How agents search files: grep first, index last"
excerpt: "Six questions about agent file search: local grep loops, Drive and OneDrive search APIs, md vs docx vs xlsx vs pdf, typos, long contracts, and when RAG is needed."
ai_researched: true
ai_research_note: "The six questions are mine. AI did the research and wrote the explanations. Several sources could only be read through search summaries; the last section says which."
---

I had six questions about how agents find files. How do they search locally? What changes on Google Drive and OneDrive? Do file formats matter? What happens when I mistype a keyword? How should long contracts and regulations be stored? And when is RAG necessary?

An agent searches much like an engineer at a terminal. It narrows by file name, greps for content, reads a small window, and tries again. There is no index unless someone built one.

## 1. Local files

Claude Code keeps no index. It searches file names, greps content, reads the few files that look relevant, and refines the pattern. Each step is capped (at most 100 files per name search, 25,000 tokens per read), so the model narrows the pattern instead of reading everything. Boris Cherny, who leads Claude Code, has said early versions used RAG with a local vector database, and the team dropped it because agentic search worked better and avoided stale indexes and privacy issues. The cost is speed: exploring at runtime is slower than looking something up.

Cursor went the other way. It keeps an embedding index of the code and reports that adding semantic search on top of grep raised answer accuracy by 12.5% on its own benchmark.

Grep works well when the query shares words with the files: identifiers, error strings, config keys, article numbers. An index helps when the question is conceptual or the tree is too large to scan quickly.

## 2. Google Drive and OneDrive

On a cloud drive the agent can't grep. It sends a query to the vendor's index, gets back a list of files, and needs a second call to read each one. Both APIs are keyword search.

**Google Drive** (`files.list` with `q`):

- `name contains 'Hello'` matches by prefix, so it finds "HelloWorld", but `'World'` does not.
- `fullText contains` matches whole tokens only. A phrase needs inner double quotes.
- `fullText` can't be combined with `orderBy`, and exporting a Sheet to CSV gives only the first sheet.

**Microsoft Graph** `POST /search/query` takes KQL across everything the user can read and returns a snippet per hit, which helps the agent decide what to open.

KQL fails quietly. Terms without an operator are joined by AND, so a full sentence returns almost nothing. Operators must be uppercase. A space after `author:` turns the filter into a search for the word "author". The `*` wildcard only works at the end of a term.

Long files are only partly indexed (Google's connector docs mention 1 MB of text per file; SharePoint stops at 2 million characters), so zero results doesn't prove the text isn't there. Semantic search, such as Microsoft's Copilot Retrieval API, is a separate paid product. On the plus side, connectors call these APIs with the user's own token, so the vendor enforces permissions. A self-built index would have to copy those rules.

So on a drive, the agent should send two or three distinctive keywords, try spelling variants itself, use filters, and open the top hits to confirm.

## 3. md, docx, xlsx, pdf

| | Markdown | DOCX | XLSX | PDF |
|---|---|---|---|---|
| What the file is | The text itself | Zip of XML | Zip of XML | Glyphs placed on pages |
| Plain grep | Works | Sees binary | Sees binary | Sees binary |
| How an agent reads it | Directly, by line | Convert to Markdown | Run code (pandas, openpyxl) | Text layer, page images, or a layout parser |
| What gets lost | Nothing | Tracked changes, comments, automatic clause numbers | Formulas, hidden sheets, dates | Reading order, tables, all text in a scan |

DOCX converts easily, but the defaults drop what a contract reviewer cares about. pandoc accepts all tracked changes and ignores comments unless you pass `--track-changes=all`. Automatic clause numbers are computed by Word at layout time, so extracted text can lose "12.3" while the body still says "see Clause 12.3".

For XLSX, the answer is usually a calculation, so the agent should load the file in code. Flattening it to a table drops formulas and can show hidden sheets as normal content.

A simple PDF works with a text extractor, columns and tables need a layout-aware parser, and a scan needs OCR. Sending a PDF directly to Claude skips parsing, but a 100-page report costs roughly 300K to 460K tokens.

What I'd do: convert each document to Markdown once at ingest, keep the original as the source of truth, and write page and section anchors into the converted text so a match can be traced back to the original.

## 4. Typos

- The model writes the query itself, so a common word like "recieve" usually goes out as "receive".
- Rare names and IDs are harder. The model doesn't know how a surname or product code is spelled and may "fix" a correct one. Search the literal string first and treat a corrected spelling as a second attempt.
- grep matches exactly what you type. Fuzzy pickers like fzf forgive skipped characters, not wrong ones: `confg` finds `config.yaml`, `cnofig` doesn't. With grep, the model has to build tolerance into the pattern, e.g. case-insensitive search or `M[uü]e?ller`.
- The Drive API documents no spelling correction. Microsoft Graph has an opt-in speller that only changes the query when it returns zero results.
- Search engines allow one or two edits depending on word length (one typo from 3 characters in Elasticsearch, 5 in Meilisearch), and can turn this off for numbers, which matters for IDs.
- Embeddings are a poor fit for exact strings like error codes. They also never return zero results, so the agent gets plausible wrong chunks and no reason to retry.

If the misspelling is in the document, like an OCR error, rewriting the query won't help. The index needs normalization (so Müller and Mueller match) and "did you mean" suggestions from the corpus's own words. It also helps to describe the matching rules in the tool description, since the agent plans its queries from that text.

## 5. Long contracts and regulations

A single document usually fits in context now. A commercial contract is around 10,000 words, and the EU AI Act is roughly 50,000 to 90,000. Current Claude models have a 1M-token window at a flat price. With prompt caching, a question against a cached 100K-token document costs about USD 0.01 to 0.02 in input, compared with USD 0.20 to 0.40 uncached.

Accuracy is the harder part. Recall drops as context grows, and contracts have many near-identical clauses. So I'd focus on how the documents are stored:

1. Keep the original file unchanged, addressed by hash.
2. Derive structured text with one node per legal unit (Article, Paragraph, Clause), each with a stable ID, heading path, and page span.
3. Attach metadata: parties, governing law, version, access rules, and the dates each version is valid.
4. Build any index from those layers, so it can be thrown away and rebuilt.

Fixed-size chunks do poorly here because shared boilerplate points the retriever to the wrong document; Anthropic's Contextual Retrieval, which adds document context to each chunk, cut retrieval failures from 5.7% to 1.9%. Validity dates matter too: in a 2026 tax-law study, retrieval conditioned on the query date found the applicable version 83 to 87% of the time, versus 0% for a current-version-only index. And every chunk or embedding is another copy of regulated data, with the same retention and deletion duties.

"Find every contract with a change-of-control clause" is a different kind of question. Top-k retrieval returns the most similar passages, not all matching ones. It's better to read each contract once at ingest, extract the fields into a table with clause references, and query it with SQL.

## 6. When RAG is needed

The "RAG is dead" debate was mostly about the 2023 setup: fixed chunks, one vector search, top-k pasted into the prompt. Retrieval is still used, but as one of the tools an agent calls.

| Scenario | Default | RAG needed? |
|---|---|---|
| Local repo or folder of text files | Find, grep, read | No |
| One contract or act, under about 200K tokens | Load whole, cache, cite | No |
| A few hundred well-named text files | Agent with list, grep, read | Optional |
| Google Drive or SharePoint | Vendor search with keywords and filters, then open | The vendor's index does this |
| Thousands of documents, or paraphrased or multilingual questions | Hybrid index (BM25, dense, rerank) as an agent tool | Yes |
| Sub-second answers or high query volume | Single-shot retrieval | Yes |
| Scanned PDFs and other non-greppable sources | Ingestion pipeline first | Yes |
| Regulations with amendments | Versioned store, retrieval by date | Yes |
| "Find all X", counts, comparisons | Extract to a table, query with SQL | Neither |

In one 2026 benchmark, a filesystem agent matched BM25 on small corpora but used 39 times more tokens, and BM25 pulled ahead past about 10 million corpus tokens. With paraphrased queries, a grep-only agent scored 29.7% against 87.1% with vector search (Oracle). And an index is no guarantee: a Stanford study found RAG-based legal research tools hallucinated on more than 17% of queries.

For the retrieval pipeline itself, see [my earlier post on RAG retrieval design]({% post_url 2026-07-19-DesigningRAGRetrievalSystems %}).

## Takeaways

- Parsing, structure, stable IDs, validity dates, and citation anchors are needed whether you load whole documents, grep, or index. Once they exist, adding or removing an embedding index is a small change.
- A grep miss over converted text is good evidence the text isn't there. Zero hits from Drive or SharePoint is weak evidence. A dense retriever never returns zero.
- Search tools should describe how they match and suggest nearby terms on a miss, so the agent can try again.

## About the sources

The Anthropic, Microsoft, and search-engine docs were read at the source. The Google Drive details, Cursor numbers, SharePoint limit, Cherny's statement, and paper results were only seen through search summaries, so check them before quoting. Costs are my arithmetic from Anthropic's price table, as of December 2026. I found no controlled comparison of long context, RAG, and agentic search on contracts with current models, so the table's thresholds are rough.

## References

- [Claude Code tools reference](https://code.claude.com/docs/en/tools-reference)
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic
- [Boris Cherny on dropping RAG in Claude Code](https://x.com/bcherny/status/2017824286489383315)
- [Improving agent with semantic search](https://cursor.com/blog/semsearch), Cursor
- [Drive API search query terms](https://developers.google.com/workspace/drive/api/guides/ref-search-terms)
- [Microsoft Search API overview](https://learn.microsoft.com/en-us/graph/api/resources/search-api-overview) and [KQL syntax reference](https://learn.microsoft.com/en-us/sharepoint/dev/general-development/keyword-query-language-kql-syntax-reference)
- [Copilot Retrieval API overview](https://learn.microsoft.com/en-us/microsoft-365-copilot/extensibility/api/ai-services/retrieval/overview)
- [Claude PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support), [citations](https://platform.claude.com/docs/en/build-with-claude/citations), and [pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [Introducing Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval), Anthropic
- [Date-conditioned retrieval on versioned tax law](https://proceedings.mlr.press/v356/cymbler26a.html), PMLR v356
- [Filesystem agent vs BM25 at scale](https://arxiv.org/abs/2607.26497), arXiv 2607.26497
- [Comparing file systems and databases for agent memory](https://blogs.oracle.com/developers/comparing-file-systems-and-databases-for-effective-ai-agent-memory-management), Oracle
- [Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools](https://arxiv.org/abs/2405.20362), Stanford
