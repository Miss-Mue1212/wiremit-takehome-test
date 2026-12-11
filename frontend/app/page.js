"use client"; // this page uses state and runs in the browser

import { useCallback, useEffect, useState } from "react";
import CreateTransferForm from "../components/CreateTransferForm";
import TransferLookup from "../components/TransferLookup";
import TransferList from "../components/TransferList";
import { checkHealth } from "../lib/api";

export default function Home() {
  const [apiStatus, setApiStatus] = useState("checking");
  const [customerId, setCustomerId] = useState("1");
  // Bumping this number tells the list to reload (e.g. after a new transfer).
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    checkHealth()
      .then(() => setApiStatus("ok"))
      .catch(() => setApiStatus("down"));
  }, []);

  const handleCreated = useCallback((transfer) => {
    setCustomerId(String(transfer.customerId)); // show the list for that customer
    setRefreshKey((key) => key + 1);
  }, []);

  return (
    <main>
      <header className="header">
        <h1>Wiremit Transfers</h1>
        <span className={`pill pill-${apiStatus}`}>
          API: {apiStatus === "ok" ? "connected" : apiStatus === "down" ? "unreachable" : "checking…"}
        </span>
      </header>
      <p className="muted">
        Fee: 3% of the amount, minimum USD 2.00. Amounts from USD 10 to USD 1,000.
      </p>

      <div className="grid">
        <CreateTransferForm onCreated={handleCreated} />
        <TransferLookup />
      </div>

      <TransferList
        customerId={customerId}
        onCustomerIdChange={setCustomerId}
        refreshKey={refreshKey}
      />
    </main>
  );
}
