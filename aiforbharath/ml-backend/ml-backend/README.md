# ml-backend (Hackathon Prototype) — PDF → RAG → TeachContent + QuizPlan

This repo contains a serverless ML backend deployed using **AWS SAM**.

It provides a complete pipeline:

1. **Upload PDF** → S3 + DynamoDB Document record
2. **Ingest** (Textract) → chunk → embed (Titan v2) → store chunks (+ optional OpenSearch indexing)
3. **Mission Generation (RAG)** → retrieve top chunks → translate via Claude (optional) → generate:
   - `TeachContent` JSON
   - `QuizPlan` JSON
   and store `mission.json` in S3
4. **Quiz Submit** → deterministic grading for MCQ/TF + rubric grading for open-ended using Claude

---

## Architecture

### Lambda Functions
- **UploadFunction**: `POST /upload`
- **IngestFunction**: async (invoked by UploadFunction)
- **MissionFunction**: `POST /mission/generate`
- **QuizSubmitFunction**: `POST /quiz/submit`

### AWS Services Used
- **S3**: raw PDFs + generated mission packages
- **DynamoDB**: Documents, Chunks, Missions, Sessions, QuizAttempts
- **Textract**: PDF text extraction
- **Bedrock**:
  - Titan Embeddings v2 (`amazon.titan-embed-text-v2:0`)
  - Claude 3 Haiku via **Inference Profile ARN** (required)
- **OpenSearch** (optional): vector search indexes (chunk embeddings + mission cache)

---

## Important Bedrock Notes (Final Plan)
- Bedrock requests run in **us-east-1**
- Claude is invoked via **Inference Profile ARN** (NOT direct model ID)
- Embeddings model: `amazon.titan-embed-text-v2:0`
- Translation is done via **Claude** (Sarvam removed)

---

## Prerequisites
Install:
- AWS CLI
- AWS SAM CLI
- Docker (for local SAM emulation, optional)

Verify AWS access:
```bash
aws sts get-caller-identity