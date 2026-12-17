import { useEffect, useState } from "react";
import "./App.css";

const API_URL =
  "https://fclp0middf.execute-api.ap-southeast-2.amazonaws.com";

function App() {
  const [status, setStatus] = useState("Connecting...");

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((res) => {
        if (!res.ok) throw new Error("API request failed");
        return res.json();
      })
      .then((data) => {
        setStatus(data.ok ? "Connected" : "Error");
      })
      .catch(() => setStatus("Connection failed"));
  }, []);

  return (
    <main>
      <h1>🏏 Clear Air Window</h1>
      <p>Smarter cricket practice during winter smog.</p>

      <h2>Backend Status</h2>

      <p>{status === "Connected" ? "🟢" : "🟡"} {status}</p>

      <p>Powered by AWS</p>
    </main>
  );
}

export default App;