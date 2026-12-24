# RAG-agentic

A shared service where each organization's users ask questions about that organization's own documents and get answers with citations.

## Language

**Organization**:
A client company whose users, documents and conversations are kept separate from every other organization's.
_Avoid_: Tenant, client, customer, workspace

**Operator**:
The person who runs the service, creates organizations and sets the choices that apply to all of them.
_Avoid_: Super admin, platform admin, owner

**User**:
A person with one login who belongs to exactly one organization, as either an admin or a member.
_Avoid_: Account

**Admin**:
A user who manages their own organization's datasets, documents, users and dataset access.
_Avoid_: Owner, manager, superuser

**Member**:
A user who can only ask questions, and only on the datasets an admin granted to them.
_Avoid_: Reader, viewer, end user

**Dataset**:
A named group of documents inside one organization, and the unit at which users are given read access.
_Avoid_: Knowledge base, collection, folder

**Access grant**:
An admin's decision that one member, every member of the organization, or one service key may ask questions on one dataset.
_Avoid_: Permission, share, ACL

**Document**:
A file that an admin added to exactly one dataset.
_Avoid_: File, source, upload

**Chunk**:
A piece of one document's content that is searched and cited on its own.
_Avoid_: Passage, segment, split

**Citation**:
A mark in an answer that points to the chunk supporting that part of the answer.
_Avoid_: Reference, source link, footnote

**Conversation**:
A saved series of questions and answers that belongs to one caller. A user's conversation is read only by that user. A service key's conversation is read by that key and by the organization's admins.
_Avoid_: Chat, session, thread

**Embedding model**:
The single model, set by the operator for the whole service, that turns chunks and questions into vectors.
_Avoid_: Embedder, vector model

**Answer model**:
The language model, picked by an admin for their organization from the operator's list, that decides what to search for and writes the answer.
_Avoid_: Chat model, LLM, generator

**Provider key**:
The secret an admin saves so the service can call the model provider on their organization's own account and bill.
_Avoid_: API key, token, credential

**Service key**:
A secret an admin creates so the organization's own systems can call the service without a user logging in.
_Avoid_: API key, API token, access token

**Caller**:
Whoever asks a question: a user, or a system holding a service key. Search covers only the datasets the caller may use.
_Avoid_: Client, requester, principal
