import { Info, Shield } from 'lucide-react'

/**
 * Privacy notice shown before first file import.
 * Explains what "local processing" means and what happens to file data.
 *
 * @param {{ onAccept: () => void }} props
 */
function PrivacyNotice({ onAccept }) {
  return (
    <div className="privacy-notice" role="region" aria-label="Privacy and data handling notice">
      <div className="privacy-header">
        <span className="privacy-icon"><Shield size={20} aria-hidden="true" /></span>
        <h2>Before you add documents</h2>
      </div>
      <div className="privacy-body">
        <ul className="privacy-points">
          <li>
            <Info size={15} aria-hidden="true" />
            <span>Chosen files are <strong>read entirely in this browser</strong>. No file bytes, extracted text, or query prompts leave your device unless you choose to send them to a connected DocuMind server.</span>
          </li>
          <li>
            <Info size={15} aria-hidden="true" />
            <span>Files wait in an import queue until you choose <strong>Add to local library</strong>, which saves them in this browser.</span>
          </li>
          <li>
            <Info size={15} aria-hidden="true" />
            <span>Saved documents persist across reloads. You can <strong>delete individual documents or clear your library</strong> at any time.</span>
          </li>
          <li>
            <Info size={15} aria-hidden="true" />
            <span>Written answers are optional and come from a model that runs on your graphics card. It downloads once and then works offline; your documents and questions stay on this device.</span>
          </li>
        </ul>
        <p className="privacy-note">
          This is a local-first workbench. Zero data is transmitted to cloud AI services or third-party servers.
        </p>
      </div>
      <button className="primary-button privacy-accept" onClick={onAccept}>
        I understand, let me add files
      </button>
    </div>
  )
}

export default PrivacyNotice
