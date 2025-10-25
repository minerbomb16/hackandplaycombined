import { useState } from "react";
import "./App.css";
import Main from "./page/Main";
import Login from "./page/Login";

import { BrowserRouter, Routes, Route } from "react-router-dom";
import Offers from "./page/Offers";

function App() {
  const [userId, setUserId] = useState(null);
  const [userName, setUserName] = useState(null);

  return (
    <BrowserRouter>
      <Routes>
        <Route
          path="/"
          element={
            <div className="App">
              <header className="App-header" />
              {!userId ? (
                <Login onLogin={setUserId} onLoginUser={setUserName} />
              ) : (
                <Main
                  userId={userId}
                  userName={userName}
                  onLogout={() => setUserId(null)}
                />
              )}
            </div>
          }
        />
        <Route path="/offer/:uuid" element={<Offers />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
