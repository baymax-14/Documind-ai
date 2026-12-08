export { FILE_ACCEPT } from './types/document.js'
export { searchDocuments } from './services/search.js'
export { retrieveEvidenceChunks } from './services/aiChat.js'
export {
  checkWebGPUSupport,
  initializeOnDeviceEngine,
  generateAnswerWithFallback,
  DEFAULT_MODEL_ID,
  EVALUATED_MODELS,
} from './services/onDeviceModel.js'
export { useDocumentImport } from './hooks/useDocumentImport.js'
export { useSemanticIndex } from './hooks/useSemanticIndex.js'
export { askBackendQuestion, uploadDocumentToBackend } from './services/backendApi.js'
export { default as PrivacyNotice } from './components/PrivacyNotice.jsx'
export { default as SearchResultsView } from './components/SearchResultsView.jsx'
export { default as StorageHardwareModal } from './components/StorageHardwareModal.jsx'
export { default as ProcessingStatusBadge } from './components/ProcessingStatusBadge.jsx'
export { SEED_DOCS } from './data/seedDocs.js'
export { getDocumentFile } from './services/storage.js'
export { createConnectionManager } from './services/connectionManager.js'
export { saveConversation, listConversations } from './services/conversationStore.js'
export { createTokenBudgetTracker } from './services/tokenGovernance.js'
export { createSyncManager } from './services/syncManager.js'
