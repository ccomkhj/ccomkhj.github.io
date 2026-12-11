---
layout: single
author: Huijo
date: 2026-12-11
tags:
  - Agents
  - Engineering
classes: wide
title: "How agents search files: grep first, index last"
excerpt: "Six questions about agent file search, answered: local grep loops, Drive and OneDrive search APIs, md vs docx vs xlsx vs pdf, typos, long contracts, and when RAG is really needed."
ai_researched: true
ai_research_note: "The six questions are mine. AI did the research and wrote the explanations. Several sources could only be read through search summaries; the last section says which."
---

I had six questions about how agents find files. How do they search locally? What changes on Google Drive and OneDrive? Do file formats matter? What happens when I mistype a keyword? How should long contracts and regulations be stored? And when is RAG really necessary?

The short answer: an agent searches like an engineer at a terminal. It narrows by file name, greps for content, reads a small window, and tries again. An index exists only if somebody built one. That loop is strong on local text and gets weaker with every step away from it.

## 1. Local files: find, grep, read, repeat

Claude Code keeps no index. The loop is:

1. Search file names to narrow the area.
2. Grep the content, asking for file paths only.
3. Read a bounded window of the few files worth opening.
4. Refine the pattern and repeat.

Every step is capped on purpose. In the current Claude Code docs, a file-name search returns at most 100 files, content search returns paths without line content by default, and one read returns at most 25,000 tokens and refuses a whole file over 256 KB. A truncated result tells the model to narrow the pattern. Forty file names cost a few hundred tokens, so the model spends real tokens only on the files that matter.

Why no index? Boris Cherny, who leads Claude Code, has said that early versions used RAG with a local vector database, and the team dropped it because agentic search worked better and was simpler, with no stale index and fewer privacy concerns. Anthropic also names the price: exploring at runtime is slower than retrieving something pre-computed.

Cursor takes the other side. It embeds code chunks and keeps the index in sync with a Merkle tree. Cursor reports that adding semantic search on top of grep raised answer accuracy by 12.5% on its own benchmark, and its agent still uses grep heavily.

So grep wins when the query shares words with the files: identifiers, error strings, config keys, article numbers. An index helps when the question is conceptual or the tree is too big to scan quickly.

## 2. Google Drive and OneDrive: someone else's keyword index

On a cloud drive the agent can't grep. It sends a query to the vendor's index, gets a list of files, and needs a second call to read any of them. Both vendors' APIs are keyword search, and stricter than I expected.

**Google Drive** (`files.list` with the `q` parameter):

- `name contains 'Hello'` matches by prefix. It finds "HelloWorld"; `'World'` does not.
- `fullText contains` matches whole tokens only. A phrase needs inner double quotes.
- A `fullText` query cannot be combined with `orderBy`. Results always come back by relevance, so "the newest files mentioning X" takes a date filter or client-side sorting.
- Reading goes through `files.export`, capped at 10 MB. Exporting a Sheet to CSV gives the first sheet only.

**Microsoft Graph** has two surfaces:

- `GET /drives/{id}/root/search(q='...')`: plain text, one drive, no snippets.
- `POST /search/query`: KQL across everything the user can read, with a highlighted summary per hit. This is the better one for agents, because the snippet lets the model triage before opening files.

KQL has traps that return results without an error. Terms with no operator are an implicit AND, so a full sentence finds almost nothing. Operators must be uppercase. A space after `author:` turns the filter into a search for the word "author". The `*` wildcard only works at the end of a term.

Three more things matter:

- **Long files are only partly indexed.** Google's connector docs describe 1 MB of extracted text per file, and SharePoint stops parsing at 2 million characters. A phrase beyond the cutoff can't be found, even though the file can be read. So "no results" from a drive is weak evidence.
- **Semantic search is a separate product.** Microsoft's Copilot Retrieval API takes a natural-language question and returns text extracts, but it needs a Copilot license or pay-as-you-go at USD 0.10 per call, with at most 25 results and 200 requests per user per hour. Plain `files.list` has no semantic mode.
- **Permissions come for free.** Connectors call these APIs live with the user's own token, so the user sees only what they could open anyway. A self-built index has to copy the access rules and keep them current.

In practice, an agent on a drive connector should send two or three distinctive keywords and never a sentence, generate spelling variants itself, use typed filters for author, type, and date, and open the top candidates to confirm.

## 3. md, docx, xlsx, pdf: are the bytes the content?

| | Markdown | DOCX | XLSX | PDF |
|---|---|---|---|---|
| What the file is | The text itself | Zip of XML | Zip of XML | Glyphs placed on pages |
| Plain grep | Works | Sees binary | Sees binary | Sees binary |
| How an agent reads it | Directly, by line | Convert to Markdown | Run code (pandas, openpyxl) | Text layer, page images, or a layout parser |
| What gets lost | Nothing | Tracked changes, comments, automatic clause numbers | Formulas, hidden sheets, dates | Reading order, tables, everything in a scan |

**Markdown** is the native format because search and reading work on the raw file.

**DOCX** converts easily, but the defaults drop what a contract reviewer needs. pandoc accepts all tracked changes and ignores comments unless I pass `--track-changes=all`. Automatic clause numbers are computed by Word at layout time, so the extracted text can lose "12.3" while the body still says "see Clause 12.3".

**XLSX** should be queried, not read. The answer to a spreadsheet question is usually a computation, so the agent should load the file in code. Flattening to a table drops formulas and can expose hidden sheets as normal content.

**PDF** comes in three kinds. Born-digital with one column: a text extractor is enough. Columns, tables, and running headers: a layout-aware parser is needed. Scanned: there is no text at all until OCR. Sending a PDF natively to Claude avoids parsing, but each page costs about 1,500 to 3,000 text tokens plus up to 1,568 image tokens, so a 100-page report is roughly 300K to 460K tokens.

The pattern I'd follow: convert each document to Markdown once at ingest, keep the original as the source of truth, and write page and section anchors into the converted text so a grep hit maps back to a place a human can open.

## 4. Typos: only some layers forgive them

- **The model fixes common words for free.** It writes the query itself, so "recieve" usually leaves as "receive".
- **Rare names and IDs are the danger.** The model can't know the right spelling of a surname or a product code, and it may "correct" a valid one. Search the literal string first, treat a correction as a second attempt, and say when one was applied.
- **grep matches exactly what was typed.** Fuzzy file pickers such as fzf forgive skipped characters, not wrong ones: `confg` finds `config.yaml`, `cnofig` finds nothing. Tolerance has to come from the pattern the model writes: case-insensitive search, a regex such as `M[uü]e?ller`, or a distinctive stem.
- **The Drive API documents no spelling correction.** Microsoft Graph has an opt-in speller that changes the query only when the original returns zero results, and reports what it changed. I think that is the right contract for an agent.
- **Search engines allow at most two edits, scaled by word length.** One typo is allowed from 3 characters in Elasticsearch (`fuzziness: AUTO`), 4 in Typesense, and 5 in Meilisearch. Typesense and Meilisearch can switch it off for numbers, which IDs need.
- **Embeddings are not a typo fix.** They are the wrong tool for an error code, where exact match matters. A dense retriever also never returns zero results, so the agent gets plausible wrong chunks and no signal to retry.

When the misspelling is inside the document (an OCR error, a name typed wrong in a contract), rewriting the query can't help. Only the index side can: normalization, so that Müller and Mueller reduce to the same token, and "did you mean" suggestions built from the corpus's own vocabulary.

One cheap fix: describe the matching rules in the tool description. Agents plan their queries from that text.

## 5. Long contracts and regulations: store first, index later

Size is no longer the problem for one document. A typical commercial contract is around 10,000 words, and the EU AI Act is somewhere between 50,000 and 90,000. Current Claude models have a 1M-token window at a flat price. With prompt caching, one question against a cached 100K-token document costs about USD 0.01 to 0.02 in input, against USD 0.20 to 0.40 uncached.

Reliability is the limit. Anthropic's own docs say accuracy and recall degrade as the context grows. Legal text makes it worse: questions are paraphrases, and contracts are full of near-duplicate clauses.

So the answer is mostly a storage design:

1. **Keep the original immutable**, addressed by hash.
2. **Derive structured text**: one node per legal unit (Article, Paragraph, Clause), each with a stable ID, heading path, and page span.
3. **Attach metadata**: parties, governing law, version, access rules, and validity dates.
4. **Treat every index as disposable**, rebuildable from the first two layers.

Each element answers a known failure:

- **Structure.** Generic fixed-size chunking does badly on contracts, because shared boilerplate sends a retriever to the wrong document. Anthropic's Contextual Retrieval prepends a short document-specific context to each chunk and, combined with BM25 and reranking, cut retrieval failures from 5.7% to 1.9%.
- **Validity dates.** One 2026 study on versioned tax law reports that a current-version-only RAG never retrieved the version that applied on the query date, against 83 to 87% when retrieval was conditioned on the date. Regulations need every version stored, and every query needs an "as of" date.
- **Citations from a mechanism, not a prompt.** Claude's Citations feature guarantees valid pointers into the provided documents. If each clause is one block, citations are clause-level.
- **Copies are liabilities.** Every chunk, embedding, and cache is another copy of regulated data, with the same access, retention, and deletion duties.

One class of question needs a different store. "Find every contract with a change-of-control clause" is an aggregation, and top-k retrieval returns the most similar passages, not all of them. The better way is to read every contract once at ingest, extract the fields into a table with clause citations, and query it with SQL.

## 6. When is RAG really necessary?

"RAG is dead" was mostly about the 2023 recipe: fixed chunks, one vector search, top-k pasted into the prompt. Retrieval didn't die. It became one tool the agent calls.

| Scenario | Default | RAG needed? |
|---|---|---|
| Local repo or folder of text files | Find, grep, read | No |
| One contract or act, under about 200K tokens | Load whole, cache, cite | No |
| A few hundred well-named text files | Agent with list, grep, read | Optional |
| Google Drive or SharePoint | Vendor search with keywords and filters, then open | The vendor's index is the retrieval layer |
| Thousands of documents, or paraphrased or multilingual questions | Hybrid index (BM25, dense, rerank) as a tool for the agent | Yes |
| Sub-second answers or high query volume | Single-shot retrieval | Yes |
| Scanned PDFs and other non-greppable sources | Ingestion pipeline first | Yes |
| Regulations with amendments | Versioned store, date-conditioned retrieval | Yes |
| "Find all X", counts, comparisons | Extract to a table, query with SQL | Neither |

Two reported results explain most of the table. In one 2026 benchmark, a filesystem agent matched BM25 on small corpora but used 39 times more tokens per answer, and BM25 pulled ahead at around 10 million corpus tokens. In an Oracle test with paraphrased queries, a grep-only agent scored 29.7% against 87.1% for an agent with vector search. Grep wins on freshness, exact terms, and small corpora. It loses on paraphrase and at scale.

An index is also no guarantee. A Stanford study found that commercial legal research tools built on RAG still hallucinated on more than 17% of queries.

If I do need retrieval, [my earlier post on RAG retrieval design]({% post_url 2026-07-19-DesigningRAGRetrievalSystems %}) covers the pipeline itself.

## What I take away

- **The retrieval choice is late and reversible. The document engineering is early and hard to undo.** Parsing, structure, stable IDs, validity dates, and citation anchors are needed whether I load whole documents, grep, or index. With those in place, adding or removing an embedding index is a small change.
- **An empty result means different things.** A grep miss over converted text is strong evidence of absence. Zero hits from Drive or SharePoint is weak evidence. A dense retriever never returns zero at all.
- **A search tool should say how it matches**, and return the nearest corpus terms on a miss, so "not found" becomes the agent's next query and not its final answer.

## How much to trust the numbers

The research ran in a sandbox that could not open every source. These were read at the source: the Claude Code and Claude API docs, Anthropic's engineering posts, the Microsoft Graph, KQL, and Copilot Retrieval API docs, and the ripgrep, fzf, pandoc, Elasticsearch, Typesense, and Meilisearch docs.

These were seen only through search summaries, so check them before quoting an exact figure: every Google Drive detail, the Cursor numbers, the SharePoint indexing limit, Cherny's statement, and all paper results (the 10M-token crossover, 29.7% vs 87.1%, the date-conditioned retrieval result, the Stanford hallucination rate). The cost figures are my arithmetic from Anthropic's price table. Limits and prices are as of December 2026 and change often.

I also found no controlled comparison of long context, single-shot RAG, and agentic search on contracts or regulation with current models. The thresholds in the table are rules of thumb.

## References

- [Claude Code tools reference](https://code.claude.com/docs/en/tools-reference)
- [Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), Anthropic
- [Boris Cherny on dropping RAG in Claude Code](https://x.com/bcherny/status/2017824286489383315)
- [Improving agent with semantic search](https://cursor.com/blog/semsearch), Cursor
- [Drive API search query terms and operators](https://developers.google.com/workspace/drive/api/guides/ref-search-terms)
- [Drive API files.export](https://developers.google.com/workspace/drive/api/reference/rest/v3/files/export)
- [Microsoft Search API overview](https://learn.microsoft.com/en-us/graph/api/resources/search-api-overview)
- [KQL syntax reference](https://learn.microsoft.com/en-us/sharepoint/dev/general-development/keyword-query-language-kql-syntax-reference)
- [Microsoft Graph search speller](https://learn.microsoft.com/en-us/graph/search-concept-speller)
- [Copilot Retrieval API overview](https://learn.microsoft.com/en-us/microsoft-365-copilot/extensibility/api/ai-services/retrieval/overview)
- [pandoc manual](https://pandoc.org/MANUAL.html) (`--track-changes`)
- [Claude PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support), [citations](https://platform.claude.com/docs/en/build-with-claude/citations), and [pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [Typesense search parameters](https://typesense.org/docs/latest/api/search.html) and [Meilisearch typo tolerance](https://www.meilisearch.com/docs/capabilities/full_text_search/relevancy/typo_tolerance_settings)
- [Introducing Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval), Anthropic
- [Writing effective tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents), Anthropic
- [Date-conditioned retrieval on versioned tax law](https://proceedings.mlr.press/v356/cymbler26a.html), PMLR v356
- [Filesystem agent vs BM25 at scale](https://arxiv.org/abs/2607.26497), arXiv 2607.26497
- [Comparing file systems and databases for agent memory](https://blogs.oracle.com/developers/comparing-file-systems-and-databases-for-effective-ai-agent-memory-management), Oracle
- [Hallucination-Free? Assessing the Reliability of Leading AI Legal Research Tools](https://arxiv.org/abs/2405.20362), Stanford
