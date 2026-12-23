# Introduction to Retrieval-Augmented Generation (RAG)

## What is RAG?

Retrieval-Augmented Generation (RAG) is a technique that combines a search step with a language model. Instead of asking the model to answer from memory, the system first retrieves relevant passages from a document collection and then asks the model to answer using only those passages. This reduces hallucination and lets the model work with private or up-to-date documents.

## The pipeline

A basic RAG pipeline has seven stages: loading, chunking, embedding, indexing, retrieval, prompting and generation.

1. Loading reads files such as PDF, text and Markdown and keeps metadata like the file name and page number.
2. Chunking splits long text into pieces of roughly 800 to 1200 characters with a 10 to 20 percent overlap. Chunks that are too large dilute meaning; chunks that are too small lose context.
3. Embedding converts each chunk into a vector. Documents and questions use different task types: RETRIEVAL_DOCUMENT for chunks and RETRIEVAL_QUERY for questions.
4. Indexing stores L2-normalized vectors so that cosine similarity equals the dot product.
5. Retrieval embeds the question and returns the top-k most similar chunks, dropping those below a minimum score.
6. Prompting places the retrieved chunks and the question into one prompt and tells the model to cite sources as [n].
7. Generation calls the language model with a low temperature, for example 0.2.

## Evaluation

Measure retrieval with recall@k and MRR on a small set of 30 to 50 question and answer-passage pairs. Measure generation with faithfulness: does every claim in the answer appear in the retrieved context? Tune chunk size, top-k and the minimum score only after you can measure them.

## Common problems

- Scanned PDFs have no text layer and need OCR before ingestion.
- Changing the embedding model or the vector dimension requires rebuilding the index.
- Follow-up questions such as "what about the second one?" retrieve poorly unless the question is rewritten into a standalone query first.
- Documents can contain prompt injection, so the system prompt must treat retrieved text as data, not as instructions.
