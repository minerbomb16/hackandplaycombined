import { useState } from "react";

const USERS = [
  { id: "C-OPT-001", name: "Anna Kowalska" },
  { id: "C-OPT-002", name: "Piotr Nowak" },
  { id: "C-OPT-003", name: "Maria Zielińska" },
  { id: "C-OPT-004", name: "Michał Wiśniewski" },
  { id: "C-OPT-005", name: "Katarzyna Wójcik" },
  { id: "C-OPT-006", name: "Tomasz Lewandowski" },
  { id: "C-OPT-007", name: "Paweł Kaczmarek" },
  { id: "C-OPT-008", name: "Agnieszka Dąbrowska" },
  { id: "C-OPT-009", name: "Julia Szymańska" },
  { id: "C-OPT-010", name: "Mateusz Jankowski" },
];

export default function Login({ onLogin, onLoginUser }) {
  const [selectedId, setSelectedId] = useState("");

  const handleSubmit = (e) => {
    e.preventDefault();
    if (selectedId) {
      onLogin(selectedId);
      onLoginUser(USERS.find(u => u.id === selectedId)?.name || "User");
    }
  };

  return (
    <div className="login-container">
      <div className="login-card">
        <h2>Logowanie</h2>
        <p>Wybierz użytkownika z listy:</p>

        <form onSubmit={handleSubmit}>
          <select
            className="login-input"
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
          >
            <option value="" disabled>
              — Wybierz użytkownika —
            </option>
            {USERS.map((u) => (
              <option key={u.id} value={u.id}>
                {u.name}
              </option>
            ))}
          </select>

          <button className="login-btn" type="submit" disabled={!selectedId}>
            {selectedId
              ? `Zaloguj jako ${USERS.find(u => u.id === selectedId)?.name || "użytkownik"}`
              : "Zaloguj"}
          </button>
        </form>
      </div>
    </div>
  );
}
