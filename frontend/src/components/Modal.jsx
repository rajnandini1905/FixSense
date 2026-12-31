import { Icons } from "./Icons";

export default function Modal({ title, subtitle, onClose, children }) {
  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal-box" onClick={(e) => e.stopPropagation()}>
        <div className="card-header" style={{ marginBottom: 18 }}>
          <div>
            <h3 style={{ fontSize: 18 }}>{title}</h3>
            {subtitle && <p className="card-subtitle">{subtitle}</p>}
          </div>
          <button className="btn btn-ghost btn-icon" onClick={onClose} aria-label="Close modal">
            <Icons.Close />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}
