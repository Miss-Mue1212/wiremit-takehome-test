"use client";

import { useEffect, useState } from "react";
import { cancelTransfer, listCustomerTransfers } from "../lib/api";
import Money from "./Money";
import StatusBadge from "./StatusBadge";

const STATUSES = ["", "PENDING", "PAID", "FAILED", "CANCELLED"];

export default function TransferList({ customerId, onCustomerIdChange, refreshKey }) {
  const [status, setStatus] = useState("");
  const [transfers, setTransfers] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);

  // Reload whenever the customer, the filter, or a refresh signal changes.
  useEffect(() => {
    if (!customerId) return;
    let ignore = false; // drop answers that arrive after the user changed the inputs
    setLoading(true);
    setError("");
    listCustomerTransfers(customerId, status)
      .then((data) => !ignore && setTransfers(data))
      .catch((err) => {
        if (!ignore) {
          setTransfers([]);
          setError(err.message);
        }
      })
      .finally(() => !ignore && setLoading(false));
    return () => {
      ignore = true;
    };
  }, [customerId, status, refreshKey, reloadKey]);

  async function handleCancel(id) {
    try {
      await cancelTransfer(id);
      setReloadKey((key) => key + 1);
    } catch (err) {
      setError(err.message); // e.g. 409: only PENDING transfers can be cancelled
    }
  }

  return (
    <section className="card">
      <h2>Customer transfers</h2>
      <div className="filters">
        <label>
          Customer ID
          <input
            type="number"
            min="1"
            value={customerId}
            onChange={(e) => onCustomerIdChange(e.target.value)}
          />
        </label>
        <label>
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            {STATUSES.map((s) => (
              <option key={s} value={s}>{s || "All"}</option>
            ))}
          </select>
        </label>
      </div>

      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Loading…</p>}
      {!loading && !error && transfers.length === 0 && (
        <p className="muted">No transfers found.</p>
      )}

      {transfers.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Created</th>
              <th>Recipient</th>
              <th className="num">Amount</th>
              <th className="num">Fee</th>
              <th className="num">Total</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {transfers.map((t) => (
              <tr key={t.id}>
                <td>#{t.id}</td>
                <td>{new Date(t.createdAt).toLocaleString()}</td>
                <td>{t.recipientId}</td>
                <td className="num"><Money value={t.amount} /></td>
                <td className="num"><Money value={t.fee} /></td>
                <td className="num"><Money value={t.total} /></td>
                <td><StatusBadge status={t.status} /></td>
                <td>
                  {t.status === "PENDING" && (
                    <button className="secondary" onClick={() => handleCancel(t.id)}>
                      Cancel
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
