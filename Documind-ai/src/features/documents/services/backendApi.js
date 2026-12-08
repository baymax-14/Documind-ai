/**
 * DocuMind AI — Backend API Client
 *
 * Connects the React workspace to the FastAPI + PostgreSQL + Qdrant server.
 * Health check, document upload and grounded QA.
 */

const DEFAULT_API_BASE = 'http://localhost:8000/api/v1'

const API_BASE_URL =
  (typeof import.meta !== 'undefined' && import.meta.env?.VITE_API_BASE_URL) || DEFAULT_API_BASE

/**
 * Checks backend liveness and database connectivity.
 * @returns {Promise<{ online: boolean, data?: any, error?: string }>}
 */
export async function checkBackendHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal: AbortSignal.timeout(2500),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const data = await res.json()
    return { online: true, data }
  } catch (err) {
    return { online: false, error: err.message }
  }
}

/**
 * Uploads a document to the backend ingestion pipeline.
 *
 * @param {File} file
 * @returns {Promise<any>}
 */
export async function uploadDocumentToBackend(file) {
  const formData = new FormData()
  formData.append('file', file)

  const res = await fetch(`${API_BASE_URL}/documents`, {
    method: 'POST',
    body: formData,
  })

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}))
    throw new Error(errData.detail || errData.error || `Upload failed with status ${res.status}`)
  }

  return await res.json()
}

/**
 * Asks a grounded question over authorized documents.
 *
 * @param {Object} params
 * @param {string} params.question
 * @param {string[]} [params.documentIds]
 * @param {string} [params.conversationId]
 * @returns {Promise<any>}
 */
export async function askBackendQuestion({ question, documentIds, conversationId }) {
  const res = await fetch(`${API_BASE_URL}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify({
      question,
      document_ids: documentIds && documentIds.length > 0 ? documentIds : null,
      conversation_id: conversationId || null,
    }),
  })

  if (!res.ok) {
    const errData = await res.json().catch(() => ({}))
    throw new Error(errData.detail || errData.error || `Chat request failed: HTTP ${res.status}`)
  }

  return await res.json()
}
