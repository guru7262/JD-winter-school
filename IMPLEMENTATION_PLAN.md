# RAG-Powered Intelligent Information Retrieval & Knowledge Management System

## 1. Project Overview

**Project title:** RAG-Powered Intelligent Information Retrieval &
Knowledge Management System

**Description:**\
An AI-powered Windows desktop application that automatically indexes and
processes documents from a user-selected directory, creating a
searchable knowledge base for semantic search, contextual question
answering, summarization, and intelligent information retrieval with
source references.

The application will let a user select a folder containing documents and
ask questions about the information inside those documents. It will
retrieve relevant information from multiple files and use Gemini to
generate an answer grounded in the retrieved content.

### Example use case

A folder contains several student result PDFs, with marks for different
subjects.

The user asks:

> What is the total score of Student 1?

The application searches the relevant documents, retrieves the matching
student's marks, combines the information, and provides an answer with
references to the source files and PDF pages.

The first release will focus on a reliable, simple MVP. Advanced
capabilities will be added in later versions.

------------------------------------------------------------------------

## 2. Goals and MVP Scope

### Main goals

-   Build a modern Windows desktop application.
-   Let the user select one root folder.
-   Scan that folder and all its subfolders.
-   Extract text from supported document formats.
-   Create a local searchable index.
-   Support semantic and keyword-based retrieval.
-   Use Google Gemini to answer questions using retrieved document
    content.
-   Display source filenames and PDF page numbers.
-   Preserve conversation history locally.
-   Keep document contents and embeddings on the user's computer.

### MVP features

1.  Gemini API key setup and management.
2.  Select one root directory.
3.  Recursively scan subdirectories.
4.  Support PDF, TXT, DOCX, and Markdown files.
5.  Extract text and split it into chunks.
6.  Generate embeddings locally.
7.  Store embeddings in ChromaDB.
8.  Store document metadata and keyword-search data in SQLite.
9.  Perform hybrid semantic and keyword retrieval.
10. Generate document-grounded answers using Gemini.
11. Display basic source references.
12. Save and reopen conversations.
13. Manually rescan the selected directory.
14. Show a simple indexing/loading state and basic errors.

### Not included in the first release

-   OCR for scanned/image-based PDFs.
-   Continuous background folder monitoring.
-   Multiple independent root folders.
-   Cloud document storage or cloud synchronization.
-   User accounts or multi-user support.
-   Automatic API-key rotation.
-   Persistent AI memory across separate conversations.
-   Knowledge graphs and automatic insight generation.
-   Advanced analytics dashboards.
-   Complex document editing or annotation.
-   Advanced user-configurable retrieval and chunking controls.

------------------------------------------------------------------------

## 3. Technology Stack

  -----------------------------------------------------------------------
  Layer                   Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Desktop shell           Electron                Windows desktop
                                                  application

  Frontend                React + TypeScript      Application interface

  Styling                 Tailwind CSS            UI styling

  UI components           shadcn/ui               Reusable modern
                                                  components

  Backend                 Python + FastAPI        Local application API

  LLM                     Google Gemini API       Answer generation and
                                                  reasoning

  Embeddings              Sentence Transformers   Local text embeddings

  Initial embedding model `all-MiniLM-L6-v2`      Generate vector
                                                  representations locally

  Vector database         ChromaDB                Store and search
                                                  embeddings

  Application database    SQLite                  Settings, documents,
                                                  conversations, and
                                                  messages

  Keyword search          SQLite FTS5             Full-text keyword
                                                  retrieval

  Document parsing        Python                  Extract text and
                          document-processing     metadata
                          libraries               
  -----------------------------------------------------------------------

**Important implementation note:** Keep the Gemini model identifier in
one central configuration setting. Confirm a currently supported Gemini
Flash model when implementation begins rather than scattering a model
name throughout the code.

------------------------------------------------------------------------

## 4. High-Level Architecture

``` text
                   WINDOWS DESKTOP APPLICATION
┌─────────────────────────────────────────────────────────────┐
│                         Electron                            │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                React + TypeScript UI                   │  │
│  │                                                       │  │
│  │  Sidebar       Chat Interface       Settings          │  │
│  │  - Chats       - User questions     - API keys        │  │
│  │  - New chat    - AI answers         - Folder path     │  │
│  │                - Source references  - Index status    │  │
│  └──────────────────────────┬────────────────────────────┘  │
└─────────────────────────────┼───────────────────────────────┘
                              │ Local REST API
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Python FastAPI Backend                   │
│                                                             │
│  ┌──────────────────┐       ┌────────────────────────────┐  │
│  │ Folder Scanner   │──────▶│ Document Processing        │  │
│  │                  │       │ PDF / TXT / DOCX / MD      │  │
│  └──────────────────┘       └─────────────┬──────────────┘  │
│                                           ▼                 │
│                              ┌───────────────────────────┐  │
│                              │ Text Cleaning & Chunking  │  │
│                              └─────────────┬─────────────┘  │
│                                           ▼                 │
│                              ┌───────────────────────────┐  │
│                              │ Local Embedding Model     │  │
│                              └─────────────┬─────────────┘  │
│                                           ▼                 │
│  ┌──────────────────────┐     ┌──────────────────────────┐  │
│  │ SQLite + FTS5        │     │ ChromaDB                 │  │
│  │ Metadata and text    │     │ Vector embeddings        │  │
│  └──────────────────────┘     └──────────────────────────┘  │
│                                           │                 │
│ User question ──▶ Hybrid Retrieval ◀──────┘                 │
│                         │                                   │
│                         ▼                                   │
│                 Retrieved document chunks                   │
│                         │                                   │
│                         ▼                                   │
│                  Gemini API                                 │
│                         │                                   │
│                         ▼                                   │
│              Grounded answer + sources                      │
└─────────────────────────────────────────────────────────────┘
```

### Main architectural principle

The application runs locally on the user's computer. Electron displays
the interface, while the Python backend handles document processing,
retrieval, database operations, and communication with Gemini.

The frontend communicates with FastAPI through a local REST API. The
Gemini API is called by the backend, not directly by the React frontend.

------------------------------------------------------------------------

## 5. Core Application Modules

### 5.1 Desktop and frontend module

Responsibilities:

-   Display the main application window.
-   Provide a ChatGPT-like chat interface.
-   Display the conversation sidebar.
-   Allow creation and reopening of conversations.
-   Display answers and source references.
-   Provide folder selection and indexing status.
-   Provide settings for Gemini API keys.

**UI direction:**

-   Dark theme for V1.
-   Minimal, modern interface.
-   Sidebar for conversations.
-   Main panel for chat.
-   Simple settings screen.
-   Avoid a complex dashboard in the MVP.

### 5.2 Folder scanner

Responsibilities:

-   Accept one user-selected root folder.
-   Recursively scan its subdirectories.
-   Identify supported file extensions.
-   Ignore unsupported files.
-   Compare files against the existing index.
-   Detect new, modified, deleted, and unchanged files.

Supported extensions in V1:

-   `.pdf`
-   `.txt`
-   `.docx`
-   `.md`

### 5.3 Document extraction module

Extract text and relevant metadata from each supported file.

  Format     Information to extract
  ---------- ---------------------------------------------
  PDF        Text and page numbers
  TXT        Plain text
  DOCX       Paragraph text and basic document structure
  Markdown   Text and headings where available

V1 supports text-based PDFs only. Scanned PDFs will not be processed
using OCR in this release.

The original file path must be retained so that the application can
identify the source of retrieved information.

### 5.4 Text cleaning and chunking

After extraction:

1.  Remove unnecessary extraction artifacts where safe.
2.  Preserve meaningful paragraph boundaries.
3.  Split the document into paragraph-based chunks.
4.  Keep related sentences together.
5.  Split exceptionally large paragraphs into smaller pieces.
6.  Attach document metadata and page information to each chunk.

Avoid splitting text at arbitrary positions when a paragraph boundary is
available.

Each chunk should have a stable identifier and metadata such as:

-   Document ID
-   Chunk ID
-   Filename
-   Original file path
-   File type
-   PDF page number, when applicable
-   Chunk text
-   File hash or document version information

### 5.5 Embedding module

Use Sentence Transformers locally to generate embeddings.

Initial model:

`all-MiniLM-L6-v2`

Responsibilities:

-   Load the embedding model.
-   Convert each text chunk into a vector.
-   Generate query embeddings for semantic search.
-   Ensure document and query embeddings use the same model.

Embeddings are generated locally. Gemini is not used for embedding
generation in V1.

Keep the embedding model configuration centralized so it can be upgraded
later.

### 5.6 Storage module

Use two complementary storage systems.

**SQLite**

Store:

-   Application settings
-   Gemini API key records
-   Selected root directory
-   Document metadata
-   File hashes
-   Chunk text and metadata needed for keyword search
-   Conversation records
-   Message records
-   Indexing status and timestamps

Use SQLite FTS5 for full-text keyword search.

**ChromaDB**

Store:

-   Chunk IDs
-   Vector embeddings
-   Chunk text or retrievable document content
-   Relevant chunk metadata

Use stable document and chunk identifiers so records can be updated or
deleted reliably during rescans.

### 5.7 Hybrid retrieval module

Use both semantic and keyword search.

**Semantic search**

-   Convert the user's question into an embedding.
-   Search ChromaDB for semantically similar chunks.
-   Retrieve relevant chunks even when the question uses different
    wording from the source document.

**Keyword search**

-   Search SQLite FTS5 for matching words and phrases.
-   Help find exact names, roll numbers, IDs, dates, and other specific
    terms.

**Combining results**

-   Retrieve candidates from both search methods.
-   Merge duplicate chunk results.
-   Rank and select the most relevant chunks.
-   Preserve their document and page metadata.

Hybrid retrieval is important because exact identifiers and numbers may
not be found reliably through semantic similarity alone.

### 5.8 RAG and Gemini module

The backend sends Gemini:

-   The user's question.
-   Relevant conversation context.
-   Retrieved document chunks.
-   Source metadata.
-   Instructions to answer only from the supplied document context.

Gemini generates a response based on the retrieved content.

**Grounding rules:**

1.  Use only the supplied document context to answer factual questions
    about the indexed files.
2.  Do not invent missing information.
3.  If the retrieved context does not contain the answer, clearly say
    that the information could not be found.
4.  Include source references for factual claims where possible.
5.  Do not silently fill gaps using general knowledge.

For calculations involving values retrieved from documents, Gemini may
be asked to perform the calculation in V1. However, LLM-generated
arithmetic can be incorrect. A later version should add structured
extraction and Python-based calculation for stronger numerical
reliability.

### 5.9 Conversation module

Conversations are persistent in V1.

Responsibilities:

-   Create a new conversation.
-   Save user and assistant messages in SQLite.
-   Display previous conversations in the sidebar.
-   Reopen an existing conversation.
-   Keep each conversation's context separate.
-   Include relevant earlier messages when answering follow-up
    questions.
-   Store timestamps.

V1 conversation context is limited to the current conversation.
Persistent AI memory shared across separate conversations is deferred.

### 5.10 API key management

Use Google Gemini API keys from Google AI Studio.

V1 requirements:

-   Allow users to add multiple API keys.
-   Allow users to give each key a name.
-   Allow users to select the active key manually.
-   Allow users to remove saved keys.
-   Do not display the full saved key after it has been stored.
-   Use the selected key for Gemini requests.
-   Show a useful error when the selected key is invalid, expired, or
    quota-limited.

For V1, keys will be stored locally in SQLite as explicitly chosen for
the initial implementation. This is convenient but is not the strongest
security approach. A future release should move secrets to Windows
Credential Manager or another secure local secret store.

Do not implement automatic key rotation in V1.

------------------------------------------------------------------------

## 6. Document Indexing Workflow

### Initial indexing

``` text
User selects root folder
          │
          ▼
Scan root folder recursively
          │
          ▼
Find supported documents
          │
          ▼
Extract document text
          │
          ▼
Clean and split into chunks
          │
          ▼
Generate local embeddings
          │
          ├───────────────┐
          ▼               ▼
       ChromaDB        SQLite + FTS5
     Store vectors    Store metadata/text
          │               │
          └───────┬───────┘
                  ▼
            Index complete
```

### Manual rescan and incremental indexing

The user can manually rescan the selected root directory.

Compare discovered files with the existing index using file hashes.

  File condition   Required action
  ---------------- ----------------------------------------------------
  New file         Extract, chunk, embed, and index
  Modified file    Remove or replace old indexed data, then reprocess
  Unchanged file   Skip processing
  Deleted file     Remove it from SQLite, FTS5, and ChromaDB

Use a safe update process so a failed re-index does not leave a document
with partially updated or inconsistent records.

No continuous file-system watcher is required in V1.

### Indexing experience

-   Run indexing as a backend background task so the interface remains
    responsive.
-   Show a simple loading indicator.
-   Show when indexing has completed.
-   Display a clear error if indexing fails.
-   Detailed progress statistics are not required in V1.

------------------------------------------------------------------------

## 7. Question-Answering Workflow

``` text
User asks a question
          │
          ▼
Frontend sends question to FastAPI
          │
          ▼
Load relevant conversation context
          │
          ▼
Run semantic search in ChromaDB
          │
          ▼
Run keyword search in SQLite FTS5
          │
          ▼
Merge and rank retrieved chunks
          │
          ▼
Check whether useful context was found
          │
          ▼
Build grounded prompt with source metadata
          │
          ▼
Send prompt to Gemini API
          │
          ▼
Receive generated answer
          │
          ▼
Save conversation messages in SQLite
          │
          ▼
Display answer and source references
```

### Example response

**Question:** What is the total score of Student 1?

**Answer:** Student 1 received 78 marks in Mathematics, 82 in Operating
Systems, and 75 in DBMS. The total is 235 marks.

**Sources:** - `Mathematics.pdf` --- Page 2 - `Operating_Systems.pdf`
--- Page 4 - `DBMS.pdf` --- Page 1

The example illustrates the intended behavior. Actual answers must be
based on the content retrieved from the user's documents.

### Source reference format

Use simple source references in V1:

-   `filename.pdf — Page 2`
-   `notes.docx`
-   `chapter.md`

No embedded PDF viewer or interactive source highlighting is required
initially.

------------------------------------------------------------------------

## 8. Suggested Database Design

The exact schema can be refined during implementation. The following is
a starting point.

### `settings`

  Column    Purpose
  --------- ---------------
  `key`     Setting name
  `value`   Setting value

Examples: selected root directory, active API key ID, database
configuration.

### `api_keys`

  Column         Purpose
  -------------- ------------------------
  `id`           Unique key record ID
  `name`         User-defined key name
  `key_value`    Locally stored API key
  `created_at`   Creation timestamp

The active key can be identified through the settings table.

### `documents`

  Column         Purpose
  -------------- -------------------------------
  `id`           Unique document ID
  `filename`     Document name
  `file_path`    Original absolute path
  `file_type`    File extension/type
  `file_hash`    Hash used to detect changes
  `status`       Indexing status
  `indexed_at`   Last successful indexing time

### `chunks`

  Column          Purpose
  --------------- -------------------------------
  `id`            Unique chunk ID
  `document_id`   Related document
  `chunk_index`   Chunk order in document
  `text`          Extracted chunk text
  `page_number`   PDF page number, if available

The chunk text can be indexed by an associated FTS5 virtual table.

### `conversations`

  Column         Purpose
  -------------- ------------------------
  `id`           Unique conversation ID
  `title`        Conversation title
  `created_at`   Creation timestamp
  `updated_at`   Last updated timestamp

### `messages`

  Column              Purpose
  ------------------- ----------------------
  `id`                Unique message ID
  `conversation_id`   Related conversation
  `role`              User or assistant
  `content`           Message text
  `created_at`        Message timestamp

ChromaDB maintains its own vector collection. Its chunk IDs must
correspond to stable chunk identifiers from the application database.

------------------------------------------------------------------------

## 9. Suggested Backend API

These are proposed local FastAPI endpoints. Exact request and response
schemas can be finalized during implementation.

  --------------------------------------------------------------------------------
  Method                  Endpoint                         Purpose
  ----------------------- -------------------------------- -----------------------
  `GET`                   `/api/health`                    Check backend status

  `POST`                  `/api/folders/select`            Set the root directory

  `GET`                   `/api/folders`                   Get selected directory
                                                           information

  `POST`                  `/api/index/scan`                Start initial scan or
                                                           manual rescan

  `GET`                   `/api/index/status`              Get indexing status

  `POST`                  `/api/chat`                      Submit a question and
                                                           receive an answer

  `GET`                   `/api/conversations`             List saved
                                                           conversations

  `POST`                  `/api/conversations`             Create a conversation

  `GET`                   `/api/conversations/{id}`        Load a conversation and
                                                           its messages

  `DELETE`                `/api/conversations/{id}`        Delete a conversation

  `GET`                   `/api/settings`                  Read non-secret
                                                           settings

  `POST`                  `/api/settings/api-keys`         Add an API key

  `DELETE`                `/api/settings/api-keys/{id}`    Remove an API key

  `POST`                  `/api/settings/active-api-key`   Select the active API
                                                           key
  --------------------------------------------------------------------------------

Do not return saved API key values to the frontend. The frontend should
receive only safe metadata, such as key ID and display name.

------------------------------------------------------------------------

## 10. Suggested Project Structure

``` text
rag-information-retrieval/
│
├── desktop/
│   ├── electron/
│   │   ├── main.ts
│   │   └── preload.ts
│   │
│   ├── src/
│   │   ├── components/
│   │   │   ├── chat/
│   │   │   ├── sidebar/
│   │   │   ├── settings/
│   │   │   └── common/
│   │   │
│   │   ├── pages/
│   │   │   ├── ChatPage.tsx
│   │   │   └── SettingsPage.tsx
│   │   │
│   │   ├── services/
│   │   │   └── api.ts
│   │   │
│   │   ├── hooks/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   │
│   ├── package.json
│   └── ...
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── chat.py
│   │   │   ├── folders.py
│   │   │   ├── indexing.py
│   │   │   ├── conversations.py
│   │   │   └── settings.py
│   │   │
│   │   ├── services/
│   │   │   ├── folder_scanner.py
│   │   │   ├── document_extractor.py
│   │   │   ├── text_chunker.py
│   │   │   ├── embedding_service.py
│   │   │   ├── vector_store.py
│   │   │   ├── keyword_search.py
│   │   │   ├── retrieval_service.py
│   │   │   ├── rag_service.py
│   │   │   └── gemini_service.py
│   │   │
│   │   ├── database/
│   │   │   ├── connection.py
│   │   │   ├── models.py
│   │   │   └── repositories/
│   │   │
│   │   ├── schemas/
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── security.py
│   │   │
│   │   └── utils/
│   │
│   ├── tests/
│   ├── requirements.txt
│   └── ...
│
├── data/                 # Development-only local data
│   ├── app.db
│   └── chroma/
│
├── docs/
│
├── .gitignore
└── README.md
```

For a packaged Windows build, store user data in an appropriate per-user
application data directory rather than relying on the installation
directory. Keep generated databases, vector indexes, and logs outside
the packaged application files.

------------------------------------------------------------------------

## 11. Development Roadmap

Build and test the application in small phases. Do not implement every
feature at once.

### Phase 1 --- Project setup

-   Create the Electron application.
-   Set up React and TypeScript.
-   Configure Tailwind CSS and shadcn/ui.
-   Create the Python FastAPI backend.
-   Establish local frontend-to-backend communication.
-   Create the initial dark application layout.

**Deliverable:** Desktop shell with a working React UI and reachable
Python backend.

### Phase 2 --- Folder selection and document extraction

-   Implement root-folder selection.
-   Implement recursive scanning.
-   Detect supported file formats.
-   Extract text from PDF, TXT, DOCX, and Markdown.
-   Preserve PDF page numbers.
-   Handle unreadable and unsupported files safely.

**Deliverable:** The backend can scan a folder and extract text from
supported documents.

### Phase 3 --- Chunking and local indexing

-   Implement paragraph-based chunking.
-   Add local Sentence Transformers embeddings.
-   Set up ChromaDB.
-   Set up SQLite document and chunk storage.
-   Add SQLite FTS5 keyword indexing.
-   Store stable IDs and source metadata.

**Deliverable:** Documents can be processed and indexed for both
semantic and keyword search.

### Phase 4 --- Incremental rescanning

-   Calculate file hashes.
-   Detect new and modified documents.
-   Skip unchanged documents.
-   Detect deleted documents.
-   Update SQLite, FTS5, and ChromaDB consistently.
-   Add a manual rescan endpoint.

**Deliverable:** Rescanning updates the index without unnecessarily
processing every unchanged file.

### Phase 5 --- Retrieval and RAG

-   Implement semantic retrieval.
-   Implement keyword retrieval.
-   Merge and rank results.
-   Build the context sent to Gemini.
-   Add strict document-grounding instructions.
-   Generate answers with source references.
-   Handle no-result and API-error cases.

**Deliverable:** Users can ask questions about indexed documents and
receive grounded answers with sources.

### Phase 6 --- Chat interface and persistence

-   Build the chat interface.
-   Add message rendering and loading states.
-   Save conversations and messages in SQLite.
-   Add conversation creation and reopening.
-   Preserve context within each conversation.
-   Display source references with answers.

**Deliverable:** A usable document-question-answering desktop
application.

### Phase 7 --- Settings and API keys

-   Add and remove Gemini API keys.
-   Allow users to name keys.
-   Allow manual active-key selection.
-   Keep full key values hidden after saving.
-   Store and load the selected root folder.
-   Display basic indexing and application status.

**Deliverable:** Users can configure the application without editing
source code.

### Phase 8 --- Testing and Windows packaging

-   Test each supported document type.
-   Test multi-document questions.
-   Test exact-name and identifier retrieval.
-   Test deleted, modified, and unchanged files.
-   Test missing information and invalid API keys.
-   Test conversation persistence.
-   Handle backend startup and shutdown.
-   Package the application as a Windows installer.

**Deliverable:** A Windows-installable MVP.

------------------------------------------------------------------------

## 12. Testing Checklist

### Document processing

-   [ ] Extract text from a normal PDF.
-   [ ] Preserve correct PDF page numbers.
-   [ ] Extract text from TXT files.
-   [ ] Extract text from DOCX files.
-   [ ] Extract text from Markdown files.
-   [ ] Skip unsupported formats.
-   [ ] Handle empty or unreadable documents.
-   [ ] Handle very large documents.

### Indexing

-   [ ] Scan nested subdirectories.
-   [ ] Index new files.
-   [ ] Skip unchanged files.
-   [ ] Re-index modified files.
-   [ ] Remove deleted files during rescan.
-   [ ] Avoid duplicate document and chunk records.
-   [ ] Keep SQLite and ChromaDB records consistent.

### Retrieval and answers

-   [ ] Find information using semantic search.
-   [ ] Find exact names and identifiers using keyword search.
-   [ ] Retrieve information from multiple documents.
-   [ ] Answer a question requiring information from multiple files.
-   [ ] Include correct filenames and PDF page numbers.
-   [ ] Say when the answer is not present in retrieved documents.
-   [ ] Avoid unsupported claims.
-   [ ] Test numerical answers against manually calculated results.

### Conversations and settings

-   [ ] Create a new conversation.
-   [ ] Save messages.
-   [ ] Reopen a previous conversation.
-   [ ] Keep separate conversations independent.
-   [ ] Add and remove API keys.
-   [ ] Select a different API key manually.
-   [ ] Avoid exposing full saved API keys in the UI or API responses.

### Desktop application

-   [ ] Start the backend reliably.
-   [ ] Connect the frontend to the local backend.
-   [ ] Keep the interface responsive during indexing.
-   [ ] Display useful errors.
-   [ ] Build and test the Windows installer.
-   [ ] Confirm user data persists after closing and reopening the app.

------------------------------------------------------------------------

## 13. Future Versions

### V2 --- Enhanced document assistant

Potential additions:

-   Dedicated semantic-search interface.
-   Document and folder browsing.
-   Document summarization.
-   Better conversation organization and search.
-   More supported formats, such as PPTX, XLSX, CSV, and HTML.
-   Improved retrieval ranking and filtering.
-   More detailed indexing progress.
-   Secure API-key storage using Windows Credential Manager.
-   OCR support for scanned PDFs.

### V3 --- Advanced knowledge capabilities

Potential additions:

-   Persistent AI memory across conversations.
-   Cross-document analysis and comparisons.
-   Structured extraction of tables and numerical data.
-   Python-based calculations over extracted values.
-   Topic extraction and automatic insights.
-   Knowledge graph generation.
-   More advanced source previews and citations.
-   Optional local LLM support.

These are future possibilities, not MVP requirements.

------------------------------------------------------------------------

## 14. Important Engineering Principles

1.  **Keep the MVP small.** Build a working end-to-end flow before
    adding advanced features.
2.  **Separate responsibilities.** Document extraction, chunking,
    embeddings, retrieval, and answer generation should be independent
    backend services.
3.  **Keep the UI responsive.** Long-running indexing must not block the
    desktop interface.
4.  **Preserve source metadata.** Every retrieved chunk should retain
    its original document path and page number where available.
5.  **Make indexing repeatable.** Stable IDs and file hashes should
    prevent duplicate records and support reliable updates.
6.  **Ground answers in retrieved evidence.** The model must clearly
    report when the documents do not contain the requested information.
7.  **Keep configuration centralized.** Model identifiers, storage
    paths, and other changeable settings should not be scattered through
    the code.
8.  **Design for local operation.** Documents, embeddings, and
    conversation data should remain on the user's computer. Only the
    relevant retrieved context and prompts are sent to Gemini for answer
    generation.
9.  **Handle privacy carefully.** Explain that document excerpts
    included in a Gemini request are sent to Google's API. Do not imply
    that all processing is offline.
10. **Test retrieval separately from generation.** Verify that the
    correct chunks are retrieved before evaluating whether Gemini
    generated a good answer.

------------------------------------------------------------------------

## 15. Definition of Done for the MVP

The MVP is complete when a user can:

1.  Install and open the Windows application.
2.  Add a Gemini API key and select it.
3.  Select one root folder containing documents and subfolders.
4.  Start indexing and wait for it to finish.
5.  Ask a question about the documents.
6.  Receive an answer based on retrieved document content.
7.  See the source filenames and PDF page numbers.
8.  Ask follow-up questions within the same conversation.
9.  Create another conversation without mixing its context with the
    previous one.
10. Close and reopen the application while retaining the index and
    conversation history.
11. Manually rescan the folder and have new, modified, and deleted files
    handled correctly.

**The priority is a reliable end-to-end MVP: select folder → index
documents → ask questions → retrieve evidence → generate grounded
answers with sources.**
