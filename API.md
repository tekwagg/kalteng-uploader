# API Documentation

This document describes the API endpoints for managing Flight Documents, Posts, and Products.

## Authentication

All endpoints described below require authentication via a Bearer Token.  
You must include the `Authorization` header with the `API_SECRET` defined in your environment variables.

**Header:**
```http
Authorization: Bearer <YOUR_API_SECRET>
```

---

## Response Format

All APIs share a standard JSON response structure.

**Success (200/201):**
```json
{
  "success": true,
  "data": { ... }
}
```

**Error (400/401/500):**
```json
{
  "success": false,
  "error": "Error message description",
  "fieldErrors": { 
    "fieldName": ["Validation error details"] 
  }
}
```

---

## Endpoints

### 1. Upload Flight Document
Upload a new flight document file.

- **URL**: `/api/flight-doc`
- **Method**: `POST`
- **Content-Type**: `multipart/form-data`

**Request Body (FormData):**

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | Text | Yes | Title of the document |
| `date` | Text | Yes | ISO Date string (e.g. `2023-10-27T00:00:00Z`) |
| `file` | File | Yes | The document file to upload |

**Example:**
```bash
curl -X POST http://localhost:3000/api/flight-doc \
  -H "Authorization: Bearer <SECRET>" \
  -F "title=Monthly Report" \
  -F "date=2023-11-01T10:00:00Z" \
  -F "file=@/path/to/doc.pdf"
```

---

### 2. Update Post
Update an existing post by its slug. Can update text fields and/or replace the content file (PDF).

- **URL**: `/api/posts/update`
- **Method**: `POST`
- **Content-Type**: `multipart/form-data`

**Request Body (FormData):**

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `slug` | Text | **Yes** | The unique slug of the post to update |
| `title` | Text | No | New title |
| `summary` | Text | No | New summary |
| `isPublished` | Text | No | "true" or "false" |
| `type` | Text | No | Valid `PostType` enum value |
| `content` | Text | No | Raw JSON content string (ignored if file is provided) |
| `file` | File | No | Upload a new file (replaces PDF in content) |

**Example:**
```bash
curl -X POST http://localhost:3000/api/posts/update \
  -H "Authorization: Bearer <SECRET>" \
  -F "slug=my-post-slug" \
  -F "title=Updated Title" \
  -F "file=@/path/to/new-content.pdf"
```

---

### 3. Upsert Product
Create or update a product based on its Type.

- **URL**: `/api/products`
- **Method**: `POST`
- **Content-Type**: `application/json`

**Request Body (JSON):**

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `title` | String | Yes | Product title |
| `type` | String | Yes | Valid `ProductType` enum value (e.g. `ANALISIS_HARI_TANPA_HUJAN`) |
| `vector` | Object | No | JSON object containing vector data |
| `file` | String | No | File path or URL string |

**Example:**
```bash
curl -X POST http://localhost:3000/api/products \
  -H "Authorization: Bearer <SECRET>" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Rainfall Analysis",
    "type": "ANALISIS_CURAH_HUJAN_DASARIAN",
    "vector": { "type": "FeatureCollection", "features": [] }
  }'
```
